#!/usr/bin/env python3
"""Discover official MCP/Skill/CLI repos, parse issue submissions, extract entries with LLM, and update catalog."""

from __future__ import annotations

import argparse
import base64
import datetime
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog_lib as lib

USER_AGENT = 'ga-fyi-catalog-bot/1.0 (+https://ga.fyi)'
BROWSER_UA = (
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
)


class _VisibleTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self.title_parts: list[str] = []
        self._in_title = False
        self.chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in ('script', 'style', 'noscript', 'svg'):
            self._skip_depth += 1
        elif t == 'title':
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ('script', 'style', 'noscript', 'svg') and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t == 'title':
            self._in_title = False

    def handle_data(self, data: str) -> None:
        text = re.sub(r'\s+', ' ', data).strip()
        if not text:
            return
        if self._in_title:
            self.title_parts.append(text)
        elif self._skip_depth == 0:
            self.chunks.append(text)


def _github_get(path_or_url: str, token: str, timeout: int = 20) -> Any:
    url = path_or_url if path_or_url.startswith('https://') else f'https://api.github.com{path_or_url}'
    headers = {
        'Accept': 'application/vnd.github+json',
        'User-Agent': USER_AGENT,
        'X-GitHub-Api-Version': '2022-11-28',
    }
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(url, headers=headers, method='GET')
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf8'))


def _clean_readme(text: str, limit: int = 9000) -> str:
    s = re.sub(r'<!--.*?-->', ' ', text, flags=re.S)
    s = re.sub(r'!\[[^\]]*\]\([^)]+\)', ' ', s)
    s = re.sub(r'<img\b[^>]*>', ' ', s, flags=re.I)
    s = re.sub(r'\n{3,}', '\n\n', s).strip()
    return s[:limit]


def _fetch_github_repo_and_readme(owner: str, repo: str, token: str) -> tuple[dict[str, Any] | None, str]:
    try:
        meta = _github_get(f'/repos/{owner}/{repo}', token)
    except Exception:
        return None, ''
    readme_text = ''
    try:
        rm = _github_get(f'/repos/{owner}/{repo}/readme', token)
        content = rm.get('content') or ''
        if content and rm.get('encoding') == 'base64':
            readme_text = base64.b64decode(content).decode('utf8', errors='replace')
    except Exception:
        readme_text = ''
    return meta, _clean_readme(readme_text)


def _fetch_web_text(url: str, timeout: int = 15) -> str:
    if not lib.is_safe_public_url(url):
        return ''
    req = urllib.request.Request(
        url,
        headers={
            'User-Agent': BROWSER_UA,
            'Accept': 'text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        },
        method='GET',
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = (resp.headers.get('Content-Type') or '').lower()
            raw = resp.read(250_000).decode('utf8', errors='replace')
            if 'text/plain' in ctype or 'markdown' in ctype:
                return _clean_readme(raw)
            parser = _VisibleTextExtractor()
            parser.feed(raw)
            title = ' '.join(parser.title_parts).strip()
            body = '\n'.join(parser.chunks)
            combined = f'Title: {title}\n\n{body}' if title else body
            return combined[:9000]
    except Exception:
        return ''


def _build_org_query_batches(orgs: list[str], max_prefix_len: int = 185) -> list[str]:
    suffix = ' (mcp OR skill) fork:false archived:false'
    batches: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for org in orgs:
        term = f'org:{org}'
        add_len = len(term) + (1 if cur else 0)
        if cur and cur_len + add_len > max_prefix_len:
            batches.append(' '.join(cur) + suffix)
            cur = [term]
            cur_len = len(term)
        else:
            cur.append(term)
            cur_len += add_len
    if cur:
        batches.append(' '.join(cur) + suffix)
    return batches


def _fetch_json_url(url: str, timeout: int = 15) -> Any:
    if not lib.is_safe_public_url(url):
        raise ValueError(f'Unsafe URL: {url}')
    req = urllib.request.Request(
        url,
        headers={
            'User-Agent': USER_AGENT,
            'Accept': 'application/json',
        },
        method='GET',
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read(2_000_000).decode('utf8'))


def _parse_github_owner_repo(url: str) -> tuple[str, str] | None:
    m = re.match(r'^https?://(?:www\.)?github\.com/([^/\s]+)/([^/\s?#]+)', (url or '').strip(), re.I)
    if not m:
        return None
    owner = m.group(1).strip()
    repo = re.sub(r'\.git$', '', m.group(2).strip(), flags=re.I)
    if not owner or not repo:
        return None
    return owner, repo


def _should_skip_repo(
    full_name: str,
    name: str,
    urls_to_check: list[str],
    existing_keys: set[str],
    ignore_repos: set[str],
    rejected_cache: dict[str, dict[str, str]],
    ignore_res: list[re.Pattern[str]],
) -> bool:
    key = (full_name or '').strip().lower()
    if key and (key in ignore_repos or key in rejected_cache):
        return True
    for u in urls_to_check:
        if u and lib.normalize_url_key(u) in existing_keys:
            return True
    if name and any(rx.search(name) for rx in ignore_res):
        return True
    return False


def _repo_to_candidate(repo: dict[str, Any], source: str) -> dict[str, Any]:
    full_name = str(repo.get('full_name') or '')
    owner, repo_name = full_name.split('/', 1)
    desc = str(repo.get('description') or '')
    topics = [str(t).lower() for t in (repo.get('topics') or [])]
    name_signal = 1 if any(tok in repo_name.lower() or tok in topics for tok in ('mcp', 'skill')) else 0
    return {
        'full_name': full_name,
        'owner': owner,
        'repo': repo_name,
        'url': str(repo.get('html_url') or ''),
        'stars': int(repo.get('stargazers_count') or 0),
        'pushed_at': str(repo.get('pushed_at') or ''),
        'description': desc,
        'topics': topics,
        'homepage': str(repo.get('homepage') or ''),
        'sources': [source],
        'remotes': [],
        'name_signal': name_signal,
    }


def _discover_org_candidates(
    config: dict[str, Any],
    existing_keys: set[str],
    ignore_repos: set[str],
    rejected_cache: dict[str, dict[str, str]],
    ignore_res: list[re.Pattern[str]],
    token: str,
) -> tuple[list[dict[str, Any]], list[str]]:
    min_stars = int(config.get('min_stars', 5))
    batches = _build_org_query_batches(config.get('official_orgs', []))
    seen: set[str] = set()
    candidates: list[dict[str, Any]] = []
    warnings: list[str] = []

    for idx, query in enumerate(batches):
        if idx > 0:
            time.sleep(1.5 if token else 2.5)
        encoded = urllib.parse.urlencode({'q': query, 'sort': 'updated', 'order': 'desc', 'per_page': 25})
        try:
            data = _github_get(f'/search/repositories?{encoded}', token)
        except urllib.error.HTTPError as exc:
            warnings.append(f'GitHub Orgs batch {idx + 1} HTTP {exc.code}')
            if exc.code in (403, 429):
                break
            continue
        except Exception as exc:
            warnings.append(f'GitHub Orgs batch {idx + 1} error: {exc}')
            continue

        for repo in data.get('items', []):
            full_name = str(repo.get('full_name') or '')
            name = str(repo.get('name') or '')
            html_url = str(repo.get('html_url') or '')
            homepage = str(repo.get('homepage') or '')
            if not full_name or '/' not in full_name or full_name.lower() in seen:
                continue
            seen.add(full_name.lower())
            if repo.get('fork') or repo.get('archived'):
                continue
            stars = int(repo.get('stargazers_count') or 0)
            if stars < min_stars:
                continue
            if _should_skip_repo(full_name, name, [html_url], existing_keys, ignore_repos, rejected_cache, ignore_res):
                continue

            desc = str(repo.get('description') or '')
            topics = [str(t).lower() for t in (repo.get('topics') or [])]
            signal_text = ' '.join([name.lower(), desc.lower(), ' '.join(topics)])
            if not any(tok in signal_text for tok in ('mcp', 'skill', 'model-context-protocol', 'agent')):
                continue
            c = _repo_to_candidate(repo, 'official_org')
            c['homepage'] = homepage
            candidates.append(c)

    return candidates, warnings


def discover_radar_candidates(
    config: dict[str, Any],
    existing_keys: set[str],
    ignore_repos: set[str],
    rejected_cache: dict[str, dict[str, str]],
    ignore_res: list[re.Pattern[str]],
    token: str,
) -> tuple[list[dict[str, Any]], list[str]]:
    radar_queries = [str(q).strip() for q in config.get('radar_queries', []) if str(q).strip()]
    min_stars = int(config.get('min_stars', 5))
    seen: set[str] = set()
    candidates: list[dict[str, Any]] = []
    warnings: list[str] = []

    for idx, query in enumerate(radar_queries):
        time.sleep(1.5 if token else 2.5)
        encoded = urllib.parse.urlencode({'q': query, 'sort': 'updated', 'order': 'desc', 'per_page': 25})
        try:
            data = _github_get(f'/search/repositories?{encoded}', token)
        except urllib.error.HTTPError as exc:
            warnings.append(f'GitHub Radar query {idx + 1} HTTP {exc.code}')
            if exc.code in (403, 429):
                break
            continue
        except Exception as exc:
            warnings.append(f'GitHub Radar query {idx + 1} error: {exc}')
            continue

        for repo in data.get('items', []):
            full_name = str(repo.get('full_name') or '')
            name = str(repo.get('name') or '')
            html_url = str(repo.get('html_url') or '')
            if not full_name or '/' not in full_name or full_name.lower() in seen:
                continue
            seen.add(full_name.lower())
            if repo.get('fork') or repo.get('archived'):
                continue
            stars = int(repo.get('stargazers_count') or 0)
            if stars < min_stars:
                continue
            if _should_skip_repo(full_name, name, [html_url], existing_keys, ignore_repos, rejected_cache, ignore_res):
                continue

            desc = str(repo.get('description') or '')
            topics = [str(t).lower() for t in (repo.get('topics') or [])]
            signal_text = ' '.join([name.lower(), desc.lower(), ' '.join(topics)])
            if not any(tok in signal_text for tok in ('mcp', 'skill', 'model-context-protocol', 'agent')):
                continue
            candidates.append(_repo_to_candidate(repo, 'github_radar'))

    return candidates, warnings


def _is_official_registry_vendor(server_name: str, github_owner: str, official_orgs_lower: set[str]) -> bool:
    if github_owner and github_owner.lower() in official_orgs_lower:
        return True
    ns = (server_name or '').split('/', 1)[0].strip().lower()
    if not ns or '.' not in ns:
        return False
    if ns.startswith('io.github.'):
        gh_ns = ns[len('io.github.'):]
        return gh_ns in official_orgs_lower
    if ns.startswith(('io.gitlab.', 'localhost.', 'local.')):
        return False
    return ns.startswith(('com.', 'ai.', 'io.', 'dev.', 'org.', 'cloud.', 'app.'))


def discover_registry_candidates(
    config: dict[str, Any],
    existing_keys: set[str],
    ignore_repos: set[str],
    rejected_cache: dict[str, dict[str, str]],
    ignore_res: list[re.Pattern[str]],
    token: str,
) -> tuple[list[dict[str, Any]], list[str]]:
    reg_cfg = config.get('mcp_registry') or {}
    base_url = str(reg_cfg.get('url') or '').strip()
    if not base_url:
        return [], []

    lookback_days = int(reg_cfg.get('lookback_days', 14))
    max_pages = int(reg_cfg.get('max_pages', 2))
    limit_per_page = int(reg_cfg.get('limit_per_page', 100))
    min_stars = int(config.get('min_stars', 5))
    official_orgs_lower = {str(o).strip().lower() for o in config.get('official_orgs', []) if str(o).strip()}
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=lookback_days)

    warnings: list[str] = []
    pre_candidates: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    cursor = ''

    for page in range(max_pages):
        if page > 0:
            time.sleep(0.4)
        params = {'limit': str(limit_per_page)}
        if cursor:
            params['cursor'] = cursor
        page_url = f"{base_url}?{urllib.parse.urlencode(params)}"
        try:
            payload = _fetch_json_url(page_url, timeout=15)
        except Exception as exc:
            warnings.append(f'MCP Registry page {page + 1} unavailable: {exc}')
            break

        items = payload.get('servers') or []
        for entry in items:
            server = entry.get('server') or {}
            meta = (entry.get('_meta') or {}).get('io.modelcontextprotocol.registry/official') or {}
            if meta.get('status') != 'active' or meta.get('isLatest') is False:
                continue

            updated_at = str(meta.get('updatedAt') or '').strip()
            if updated_at:
                try:
                    dt = datetime.datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
                    if dt < cutoff:
                        continue
                except ValueError:
                    pass

            server_name = str(server.get('name') or '').strip()
            title = str(server.get('title') or '').strip()
            desc = str(server.get('description') or '').strip()
            website_url = str(server.get('websiteUrl') or '').strip()
            repo_url = str((server.get('repository') or {}).get('url') or '').strip()
            remotes = [
                {'type': str(r.get('type') or ''), 'url': str(r.get('url') or '')}
                for r in (server.get('remotes') or [])
                if isinstance(r, dict) and r.get('url')
            ]

            gh_pair = _parse_github_owner_repo(repo_url)
            gh_owner = gh_pair[0] if gh_pair else ''
            gh_repo = gh_pair[1] if gh_pair else ''
            if not _is_official_registry_vendor(server_name, gh_owner, official_orgs_lower):
                continue

            full_name = f'{gh_owner}/{gh_repo}' if gh_pair else server_name
            primary_url = f'https://github.com/{full_name}' if gh_pair else (website_url or (remotes[0]['url'] if remotes else ''))
            if not primary_url or not lib.is_safe_public_url(primary_url):
                continue

            check_urls = [primary_url, website_url, repo_url] + [r['url'] for r in remotes]
            if _should_skip_repo(full_name, gh_repo or server_name, check_urls, existing_keys, ignore_repos, rejected_cache, ignore_res):
                continue

            dedup_key = full_name.lower()
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)

            pre_candidates.append({
                'full_name': full_name,
                'owner': gh_owner,
                'repo': gh_repo or (title or server_name),
                'url': primary_url,
                'stars': 0,
                'pushed_at': updated_at,
                'description': desc or title,
                'topics': ['mcp', 'mcp-registry'],
                'homepage': website_url,
                'sources': ['mcp_registry'],
                'remotes': remotes,
                'name_signal': 1,
                '_is_github': bool(gh_pair),
                '_server_name': server_name,
            })

        cursor = str((payload.get('metadata') or {}).get('nextCursor') or '').strip()
        if not cursor:
            break

    enriched: list[dict[str, Any]] = []
    for item in pre_candidates[:15]:
        if item.pop('_is_github', False):
            try:
                meta = _github_get(f"/repos/{item['owner']}/{item['repo']}", token)
            except Exception as exc:
                warnings.append(f"Registry GitHub lookup failed for {item['full_name']}: {exc}")
                continue
            if meta.get('fork') or meta.get('archived'):
                continue
            stars = int(meta.get('stargazers_count') or 0)
            if stars < min_stars:
                continue
            item['stars'] = stars
            item['pushed_at'] = str(meta.get('pushed_at') or item['pushed_at'])
            item['description'] = str(meta.get('description') or item['description'])
            item['topics'] = [str(t).lower() for t in (meta.get('topics') or item['topics'])]
            if not item['homepage']:
                item['homepage'] = str(meta.get('homepage') or '')
            enriched.append(item)
        elif item['remotes']:
            enriched.append(item)

    return enriched, warnings


def discover_candidates(
    config: dict[str, Any],
    existing_keys: set[str],
    token: str,
    max_candidates: int,
    rejected_cache: dict[str, dict[str, str]] | None = None,
) -> tuple[list[dict[str, Any]], list[str], dict[str, int]]:
    ignore_res = [re.compile(p, re.I) for p in config.get('ignore_repo_patterns', [])]
    ignore_repos = {str(r).strip().lower() for r in config.get('ignore_repos', []) if str(r).strip()}
    if rejected_cache is None:
        ttl_days = int(config.get('rejected_ttl_days', 90))
        rejected_cache = lib.load_rejected_cache(lib.REJECTED_PATH, ttl_days=ttl_days)

    org_cands, org_warns = _discover_org_candidates(config, existing_keys, ignore_repos, rejected_cache, ignore_res, token)
    radar_cands, radar_warns = discover_radar_candidates(config, existing_keys, ignore_repos, rejected_cache, ignore_res, token)
    reg_cands, reg_warns = discover_registry_candidates(config, existing_keys, ignore_repos, rejected_cache, ignore_res, token)

    warnings = org_warns + radar_warns + reg_warns
    merged_map: dict[str, dict[str, Any]] = {}

    for item in org_cands + reg_cands + radar_cands:
        key = (item.get('full_name') or lib.normalize_url_key(item.get('url', ''))).lower()
        if not key:
            continue
        if key not in merged_map:
            merged_map[key] = item
        else:
            existing_item = merged_map[key]
            for src in item.get('sources', []):
                if src not in existing_item['sources']:
                    existing_item['sources'].append(src)
            if item.get('remotes') and not existing_item.get('remotes'):
                existing_item['remotes'] = item['remotes']
            if item.get('homepage') and not existing_item.get('homepage'):
                existing_item['homepage'] = item['homepage']

    candidates = list(merged_map.values())
    for c in candidates:
        srcs = set(c.get('sources') or [])
        c['_score'] = (
            1 if 'official_org' in srcs else 0,
            1 if 'mcp_registry' in srcs else 0,
            c.get('name_signal', 0),
            c.get('stars', 0),
            c.get('pushed_at', ''),
        )

    candidates.sort(key=lambda c: c['_score'], reverse=True)
    selected = candidates[:max_candidates]
    for c in selected:
        if c.get('owner') and c.get('repo') and 'github.com/' in c.get('url', '').lower():
            _, readme = _fetch_github_repo_and_readme(c['owner'], c['repo'], token)
            c['doc_text'] = readme
        else:
            c['doc_text'] = _fetch_web_text(c.get('homepage') or c.get('url') or '')

    stats = {
        'official_org': len(org_cands),
        'github_radar': len(radar_cands),
        'mcp_registry': len(reg_cands),
        'merged_total': len(candidates),
        'rejected_cached': len(rejected_cache),
    }
    return selected, warnings, stats


def parse_issue_form(body: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current = ''
    for line in (body or '').splitlines():
        m = re.match(r'^###\s+(.+?)\s*$', line)
        if m:
            current = m.group(1).strip()
            sections[current] = []
        elif current:
            sections[current].append(line)

    parsed: dict[str, str] = {}
    for k, lines in sections.items():
        val = '\n'.join(lines).strip()
        if val == '_No response_':
            val = ''
        parsed[k] = val
    return parsed


def _parse_json_object(text: str) -> dict[str, Any]:
    s = re.sub(r'<think>.*?</think>', '', text, flags=re.S).strip()
    fence = re.search(r'```(?:json)?\s*(\{.*\})\s*```', s, re.S)
    if fence:
        s = fence.group(1).strip()
    else:
        start = s.find('{')
        end = s.rfind('}')
        if start != -1 and end > start:
            s = s[start : end + 1]
    return json.loads(s)


def _call_chat_completions(
    endpoint: str,
    api_key: str,
    model: str,
    messages: list[dict[str, str]],
) -> tuple[dict[str, Any] | None, str]:
    is_opencode = 'opencode.ai' in endpoint.lower()
    base_payload: dict[str, Any] = {
        'model': model,
        'messages': messages,
        'temperature': 0.2,
        'response_format': {'type': 'json_object'},
    }
    if is_opencode:
        base_payload['reasoning_effort'] = 'low'

    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {api_key}',
        'User-Agent': USER_AGENT,
    }
    if is_opencode:
        headers['x-opencode-session'] = f'ses_{uuid.uuid4().hex[:16]}'
        headers['x-opencode-client'] = 'ga-fyi-bot'

    endpoints = [endpoint]
    if endpoint.rstrip('/') == 'https://opencode.ai/inference/go/openai/v1/chat/completions':
        endpoints.append('https://opencode.ai/zen/go/v1/chat/completions')

    last_err = 'Unknown LLM request failure'
    for ep_idx, ep in enumerate(endpoints):
        cur_payload = dict(base_payload)
        for _ in range(3):
            body = json.dumps(cur_payload).encode('utf8')
            req = urllib.request.Request(ep, data=body, headers=headers, method='POST')
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    status_code = resp.getcode()
                    raw_text = resp.read().decode('utf8', errors='replace')
                    try:
                        data = json.loads(raw_text)
                    except json.JSONDecodeError:
                        return None, f'Non-JSON HTTP {status_code} ({len(raw_text)}B): {raw_text[:160]!r}'
                    content = ((data.get('choices') or [{}])[0].get('message') or {}).get('content') or ''
                    if not content.strip():
                        return None, f'Empty model content (HTTP {status_code}): {raw_text[:160]!r}'
                    try:
                        return _parse_json_object(content), ''
                    except Exception as pexc:
                        return None, f'Invalid JSON in model reply ({type(pexc).__name__}): {content[:160]!r}'
            except urllib.error.HTTPError as exc:
                err_text = exc.read().decode('utf8', errors='replace')[:300]
                last_err = f'HTTP {exc.code}: {err_text}'
                if exc.code == 404 and ep_idx + 1 < len(endpoints):
                    break
                if exc.code == 400:
                    if 'response_format' in cur_payload:
                        cur_payload.pop('response_format', None)
                        continue
                    if 'reasoning_effort' in cur_payload:
                        cur_payload.pop('reasoning_effort', None)
                        continue
                return None, last_err
            except Exception as exc:
                return None, f'{type(exc).__name__}: {exc}'
    return None, last_err


def extract_entry_with_llm(
    context_text: str,
    source_url: str,
    config: dict[str, Any],
    existing_names: list[str],
    user_hints: dict[str, str] | None = None,
) -> tuple[dict[str, Any] | None, str, str]:
    llm_key = os.environ.get('LLM_API_KEY', '').strip()
    llm_base = os.environ.get('LLM_BASE_URL', '').strip() or 'https://api.openai.com/v1'
    llm_model = os.environ.get('LLM_MODEL', '').strip() or 'gpt-4o-mini'

    if not llm_key:
        return None, '未配置 LLM_API_KEY（纯巡检清单模式）', 'UNCONFIGURED_LLM_API_KEY'

    endpoint = llm_base.rstrip('/')
    if not endpoint.endswith('/chat/completions'):
        endpoint += '/chat/completions'
    backend_name = f'OpenAI-Compatible ({llm_model})'
    api_key = llm_key
    model = llm_model

    hints_block = json.dumps(user_hints or {}, ensure_ascii=False)
    system_prompt = (
        '你是 ga.fyi（全球与国内官方 MCP 与 Skill 精准导航）的技术编辑。'
        '请根据我提供的【官方原始资料】，判断该项目是否适合收录，并严格输出一个 JSON 对象。\n'
        '严格规则：\n'
        '1. 收录全球及国内一线厂商或开源组织维护的第一方官方 MCP Server、Agent Skill 或官方 CLI 工具（所有面向用户的中文展示文案必须用简体中文编写）。个人非官方封装、合集列表(awesome-*)、纯教程/Demo/模板一律设 eligible=false。\n'
        '2. 所有内容必须基于提供的官方资料与说明，严禁编造不存在的远程 URL、CLI 命令或计费额度；未在资料中写明的接入命令用空字符串 "" 且 mode="待核实"，未写明收费标准用 "待确认"。\n'
        '3. 占位符只能使用 YOUR_API_KEY / YOUR_ACCESS_TOKEN / /path/to/output 等，绝不能填入任何真实密钥。\n'
        f'4. category 必须是以下 10 项之一：{json.dumps(config["categories"], ensure_ascii=False)}。\n'
        '5. tags 必须是 M / S / C 的组合（例如 "M", "MS", "MSC", "S"）。仅当 tags 包含 M 时才返回 fee 字段；非 MCP 服务不要返回 fee 字段。\n'
        f'6. fee 若存在，必须是长度 3 的数组：[分类, 一句话说明, 官方计费链接或""]，其中分类必须是：{json.dumps(config["fee_options"], ensure_ascii=False)}。\n'
        '7. code 字段规范：若为远程 MCP HTTP/SSE 地址填 "@https://... (可选 Bearer 占位符)"；仅当 tags 包含 M 且为单行本地 stdio MCP 启动命令时才用 "!" 开头（例如 "!npx -y @pkg/server"，绝不能含 "~"、"#"、换行或引号）；纯 Skill(S) / CLI(C) 安装命令、多行命令或带 "~"/"#" 注释的命令绝不能用 "!" 开头（直接写 shell 命令并用 "~" 分隔多行）；纯控制台/客户端配置填 ""。\n'
        '8. uses 必须是长度为 2 的二维数组，每项为 [4-8字短标题, 18-36字实用场景说明]；steps 必须是长度为 3 的字符串数组。\n'
        '9. path 是去掉 https:// 后的官方主页或仓库路径；link 是可选补充文档路径（不带 https://，没有则 ""）。\n'
        '10. brand 必须是 {"color": "#十六进制6位色", "label": "1到2个字符标识"}。\n'
        '输出 JSON schema：\n'
        '{"eligible": boolean, "reason": string, "category": string, "name": string, "tags": string, '
        '"desc": string, "alias": string, "path": string, "slug": string, "mode": string, "req": string, '
        '"steps": [string, string, string], "prompt": string, "code": string, "link": string, '
        '"question": string, "answer": string, "uses": [[string, string], [string, string]], '
        '"fee": [string, string, string] | null, "brand": {"color": string, "label": string}, '
        '"env_vars": {"ENV_KEY": "YOUR_PLACEHOLDER"} | null}'
    )

    user_prompt = (
        f'官方来源 URL: {source_url}\n'
        f'人工补充提示 (若有): {hints_block}\n'
        f'已存在服务列表 (避免名称或重复产品冲突): {", ".join(existing_names)}\n\n'
        f'--- 官方资料正文开始 ---\n{context_text[:9000]}\n--- 官方资料正文结束 ---'
    )

    parsed, err = _call_chat_completions(
        endpoint,
        api_key,
        model,
        [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_prompt}],
    )
    if err:
        return None, backend_name, err
    return parsed, backend_name, ''


def _make_issue_submit_url(repo_slug: str, name: str, url: str) -> str:
    params = urllib.parse.urlencode({
        'template': 'submit-service.yml',
        'name': name,
        'url': url,
    })
    return f'https://github.com/{repo_slug}/issues/new?{params}'


def run_discover(args: argparse.Namespace, config: dict[str, Any], token: str) -> int:
    sections = lib.load_catalog()
    guides = lib.load_guides()
    existing_names = {item['name'] for _, items in sections for item in items}
    existing_slugs = {g['slug'] for g in guides.values()}
    existing_keys = lib.collect_existing_url_keys(sections, guides)
    today_str = datetime.date.today().isoformat()
    rejected_ttl = int(config.get('rejected_ttl_days', 90))
    rejected_cache = lib.load_rejected_cache(lib.REJECTED_PATH, ttl_days=rejected_ttl)
    rejected_dirty = False

    candidates, warnings, stats = discover_candidates(
        config, existing_keys, token, args.max_candidates, rejected_cache=rejected_cache
    )
    repo_slug = os.environ.get('GITHUB_REPOSITORY', 'jian895/mcp')
    reg_enabled = '已启用' if (config.get('mcp_registry') or {}).get('url') else '未启用'

    report_lines = [
        '### 官方新仓库发现与 AI 自动入库报告',
        '',
        f'- 监控官方组织数：**{len(config.get("official_orgs", []))}** · GitHub 雷达查询：**{len(config.get("radar_queries", []))}** · MCP Registry：**{reg_enabled}**',
        f'- 三源命中（去重前）：官方组织 **{stats["official_org"]}** / GitHub 雷达 **{stats["github_radar"]}** / MCP Registry **{stats["mcp_registry"]}** → 合并未收录 **{stats["merged_total"]}**（已过滤拒绝缓存 {stats["rejected_cached"]} 项）',
        f'- 本次抽取评估上限：**{len(candidates)}** 项',
    ]
    if warnings:
        report_lines.append(f'- API 告警：`{"; ".join(warnings)}`')
    report_lines.append('')

    accepted_entries: list[dict[str, Any]] = []
    skipped_notes: list[str] = []
    llm_backend = '未调用'
    llm_error = ''

    for cand in candidates:
        doc_text = cand.get('doc_text') or cand.get('description') or ''
        remotes_block = json.dumps(cand.get('remotes') or [], ensure_ascii=False)
        ctx = (
            f"Repo: {cand['full_name']}\n"
            f"DiscoverySources: {', '.join(cand.get('sources') or [])}\n"
            f"Stars: {cand['stars']}\n"
            f"Description: {cand['description']}\n"
            f"Topics: {', '.join(cand['topics'])}\n"
            f"Homepage: {cand['homepage']}\n"
            f"RegistryRemotes: {remotes_block}\n\n"
            f"{doc_text}"
        )
        raw_entry, backend, err = extract_entry_with_llm(
            ctx,
            cand['url'],
            config,
            sorted(existing_names),
        )
        llm_backend = backend
        if err:
            llm_error = err
            if err == 'UNCONFIGURED_LLM_API_KEY':
                skipped_notes.append(f"- `{cand['full_name']}` (★{cand['stars']}) — 等待接入 AI 或人工一键投稿（未配置 `LLM_API_KEY`）")
            else:
                skipped_notes.append(f"- `{cand['full_name']}` (★{cand['stars']}) — AI 提取失败 (`{err}`)")
            continue
        if raw_entry is None:
            continue
        if raw_entry.get('eligible') is True and not raw_entry.get('path'):
            raw_entry['path'] = cand['url']

        normalized, val_err = lib.validate_and_normalize_entry(
            raw_entry, existing_names, existing_slugs, existing_keys, config
        )
        if val_err or normalized is None:
            skipped_notes.append(f"- `{cand['full_name']}` (★{cand['stars']}) — 未收录：{val_err}")
            if raw_entry.get('eligible') is False:
                reason = str(raw_entry.get('reason') or val_err or 'ineligible')[:120]
                rejected_cache[cand['full_name'].lower()] = {'date': today_str, 'reason': reason}
                rejected_dirty = True
            continue

        accepted_entries.append({'entry': normalized, 'source': cand})
        existing_names.add(normalized['catalog']['name'])
        existing_slugs.add(normalized['guide']['slug'])
        existing_keys.add(lib.normalize_url_key(normalized['catalog']['path']))

    report_lines.append(f'- AI 提取引擎：`{llm_backend}`')
    report_lines.append(f'- 成功校验并入库：**{len(accepted_entries)}** 项')
    report_lines.append('')

    if accepted_entries:
        snapshot = {
            lib.CATALOG_PATH: lib.CATALOG_PATH.read_text(encoding='utf8'),
            lib.GUIDES_PATH: lib.GUIDES_PATH.read_text(encoding='utf8'),
            lib.APP_JS_PATH: lib.APP_JS_PATH.read_text(encoding='utf8'),
            lib.INDEX_PATH: lib.INDEX_PATH.read_text(encoding='utf8'),
        }
        try:
            if not args.dry_run:
                for item in accepted_entries:
                    lib.add_entry_to_repo_files(item['entry'], today_str)
                v_res = subprocess.run(
                    [sys.executable, str(Path(__file__).resolve().parent / 'verify_build.py')],
                    cwd=lib.ROOT,
                    text=True,
                    capture_output=True,
                )
                if v_res.returncode != 0:
                    raise RuntimeError(f'verify_build.py failed:\n{v_res.stdout}\n{v_res.stderr}')
        except Exception:
            for p, old_text in snapshot.items():
                p.write_text(old_text, encoding='utf8')
            raise

        report_lines.append('#### 新增收录服务')
        pr_lines = [
            '## 自动发现与收录汇总',
            '',
            f'- 提取引擎：`{llm_backend}`',
            f'- 本次新增：**{len(accepted_entries)}** 项官方服务',
            f'- 构建门禁：`{"DRY RUN" if args.dry_run else "verify_build.py PASS"}`',
            '',
            '| 服务名称 | 分类 | 类型 | 模式 | 费用标注 | 官方来源 |',
            '| --- | --- | --- | --- | --- | --- |',
        ]
        for item in accepted_entries:
            e = item['entry']
            cat_item = e['catalog']
            g = e['guide']
            fee_tag = g['fee'][0] if 'fee' in g else '—'
            src_url = item['source']['url']
            line = f"| **{cat_item['name']}** (`{g['slug']}`) | {e['category']} | `{cat_item['tags']}` | {g['mode']} | {fee_tag} | {src_url} |"
            report_lines.append(line)
            pr_lines.append(line)
        report_lines.append('')
        pr_lines.extend([
            '',
            '> 请确认以上服务均为官方正牌项目且配置参数准确后再合并；合并后 GitHub Pages 将自动部署至 `https://ga.fyi/`。',
        ])
        if args.pr_body:
            args.pr_body.parent.mkdir(parents=True, exist_ok=True)
            args.pr_body.write_text('\n'.join(pr_lines) + '\n', encoding='utf8')

    if rejected_dirty and not args.dry_run:
        lib.save_rejected_cache(rejected_cache, lib.REJECTED_PATH)

    if candidates:
        report_lines.extend(['#### 本次候选仓库明细', ''])
        for c in candidates:
            submit_url = _make_issue_submit_url(repo_slug, c['repo'], c['url'])
            desc = (c['description'] or '暂无描述').replace('|', '/')
            report_lines.append(
                f"- [{c['full_name']}]({c['url']}) (★{c['stars']}) — {desc} · [一键投稿]({submit_url})"
            )
        report_lines.append('')

    if skipped_notes:
        report_lines.extend(['#### 跳过或未入库原因', ''] + skipped_notes + [''])

    if llm_error and not accepted_entries:
        report_lines.append(
            '> 提示：若需自动 AI 结构化编写详情并开 PR，请在仓库 Settings → Secrets and variables → Actions 中添加 `LLM_API_KEY`'
            '（兼容 DeepSeek / 通义千问 / OpenAI / Gemini OpenAI 兼容接口，可选配置 `LLM_BASE_URL` 与 `LLM_MODEL`）。\n'
        )

    report_md = '\n'.join(report_lines)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report_md + '\n', encoding='utf8')
    print(report_md)
    return 0


def run_issue(args: argparse.Namespace, config: dict[str, Any], token: str) -> int:
    issue_num = args.issue_number or os.environ.get('ISSUE_NUMBER', '')
    issue_body = args.issue_body if args.issue_body is not None else os.environ.get('ISSUE_BODY', '')
    fields = parse_issue_form(issue_body)

    url = (fields.get('官方链接') or '').strip()
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url if url else ''

    def write_status(msg: str) -> None:
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(msg + '\n', encoding='utf8')
        print(msg)

    if not url or not lib.is_safe_public_url(url):
        write_status(f'Issue #{issue_num} 未提供有效公网官方链接，已跳过自动处理。')
        return 0

    sections = lib.load_catalog()
    guides = lib.load_guides()
    existing_names = {item['name'] for _, items in sections for item in items}
    existing_slugs = {g['slug'] for g in guides.values()}
    existing_keys = lib.collect_existing_url_keys(sections, guides)

    if lib.normalize_url_key(url) in existing_keys:
        write_status(f'提交的官方链接 (`{url}`) 已存在于 ga.fyi 目录中，无需重复收录。')
        return 0

    parsed_u = urllib.parse.urlsplit(url)
    doc_text = ''
    if (parsed_u.hostname or '').lower() == 'github.com':
        segs = [s for s in parsed_u.path.split('/') if s]
        if len(segs) >= 2:
            repo_name = segs[1][:-4] if segs[1].endswith('.git') else segs[1]
            meta, doc_text = _fetch_github_repo_and_readme(segs[0], repo_name, token)
            if meta:
                doc_text = (
                    f"Repo: {meta.get('full_name')}\nStars: {meta.get('stargazers_count')}\n"
                    f"Description: {meta.get('description')}\n\n{doc_text}"
                )
    if not doc_text:
        doc_text = _fetch_web_text(url)

    if not doc_text:
        doc_text = f"无法直接抓取页面正文，仅参考提交信息：{json.dumps(fields, ensure_ascii=False)}"

    raw_entry, backend, err = extract_entry_with_llm(
        doc_text,
        url,
        config,
        sorted(existing_names),
        user_hints=fields,
    )
    if err or raw_entry is None:
        if err == 'UNCONFIGURED_LLM_API_KEY':
            write_status('尚未在仓库 Secrets 配置 `LLM_API_KEY`，暂无法自动撰写结构化详情；请在仓库 Settings → Secrets and variables → Actions 添加后重新触发，或由维护者手工合并。')
        else:
            write_status(f'AI 自动提取未完成（引擎 `{backend}`）：`{err}`。请维护者人工复核或检查 `LLM_API_KEY` 配置。')
        return 0
    if raw_entry.get('eligible') is True and not raw_entry.get('path'):
        raw_entry['path'] = url

    normalized, val_err = lib.validate_and_normalize_entry(
        raw_entry, existing_names, existing_slugs, existing_keys, config
    )
    if val_err or normalized is None:
        write_status(f'自动校验未通过，未生成 PR：{val_err}')
        return 0

    today_str = datetime.date.today().isoformat()
    snapshot = {
        lib.CATALOG_PATH: lib.CATALOG_PATH.read_text(encoding='utf8'),
        lib.GUIDES_PATH: lib.GUIDES_PATH.read_text(encoding='utf8'),
        lib.APP_JS_PATH: lib.APP_JS_PATH.read_text(encoding='utf8'),
        lib.INDEX_PATH: lib.INDEX_PATH.read_text(encoding='utf8'),
    }
    if not args.dry_run:
        try:
            lib.add_entry_to_repo_files(normalized, today_str)
            v_res = subprocess.run(
                [sys.executable, str(Path(__file__).resolve().parent / 'verify_build.py')],
                cwd=lib.ROOT,
                text=True,
                capture_output=True,
            )
            if v_res.returncode != 0:
                raise RuntimeError(f'verify_build.py failed:\n{v_res.stdout}\n{v_res.stderr}')
        except Exception as exc:
            for p, old_text in snapshot.items():
                p.write_text(old_text, encoding='utf8')
            write_status(f'本地构建校验失败，已回滚修改：`{exc}`')
            return 1

    cat_item = normalized['catalog']
    g = normalized['guide']
    pr_md = (
        f"## 来自投稿 Issue #{issue_num} 的自动生成收录\n\n"
        f"Closes #{issue_num}\n\n"
        f"- 服务名称：**{cat_item['name']}** (`{g['slug']}`)\n"
        f"- 所属分类：{normalized['category']}\n"
        f"- 工具类型：`{cat_item['tags']}` · 接入方式：{g['mode']}\n"
        f"- 官方地址：{url}\n"
        f"- 提取引擎：`{backend}`\n"
    )
    if args.pr_body:
        args.pr_body.parent.mkdir(parents=True, exist_ok=True)
        args.pr_body.write_text(pr_md, encoding='utf8')
    write_status(f'已生成 `{cat_item["name"]}` (`{normalized["category"]}` / `{cat_item["tags"]}`) 并通过构建校验。')
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description='Discover official MCP/Skill/CLI repos and ingest into catalog')
    parser.add_argument('--mode', choices=('discover', 'issue'), required=True)
    parser.add_argument('--max-candidates', type=int, default=0)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--issue-number', default='')
    parser.add_argument('--issue-title', default='')
    parser.add_argument('--issue-body', default=None)
    parser.add_argument('--pr-body', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()

    config = lib.load_sources()
    if args.max_candidates <= 0:
        args.max_candidates = int(config.get('max_candidates_per_run', 5))
    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or ''

    if args.mode == 'discover':
        return run_discover(args, config, token)
    return run_issue(args, config, token)


if __name__ == '__main__':
    raise SystemExit(main())
