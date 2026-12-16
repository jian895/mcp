#!/usr/bin/env python3
"""Check link health, redirects, and GitHub repo freshness for all ga.fyi catalog entries."""

from __future__ import annotations

import argparse
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog_lib as lib

USER_AGENT = (
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
)

WAF_OR_AUTH_CODES = {401, 403, 418, 429, 451, 520, 521, 522, 523, 524, 525, 526}


class _NoVerifyRedirectFallback:
    pass


def _root_domain(host: str) -> str:
    h = host.lower().strip('.')
    if h.startswith('www.'):
        h = h[4:]
    parts = h.split('.')
    if len(parts) >= 3 and parts[-1] == 'cn' and parts[-2] in ('com', 'net', 'org', 'gov', 'edu'):
        return '.'.join(parts[-3:])
    if len(parts) >= 2:
        return '.'.join(parts[-2:])
    return h


def _check_github_repo(owner: str, repo: str, url: str, timeout: int, token: str) -> dict[str, Any]:
    api_url = f'https://api.github.com/repos/{owner}/{repo}'
    headers = {
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'ga-fyi-catalog-bot/1.0',
        'X-GitHub-Api-Version': '2022-11-28',
    }
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(api_url, headers=headers, method='GET')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode('utf8'))
            full_name = str(data.get('full_name') or f'{owner}/{repo}')
            stars = int(data.get('stargazers_count') or 0)
            pushed_at = str(data.get('pushed_at') or '')
            if data.get('archived'):
                return {
                    'status': 'ARCHIVED',
                    'http_status': 200,
                    'detail': f'仓库已归档 ({full_name})',
                    'stars': stars,
                    'pushed_at': pushed_at,
                }
            if full_name.lower() != f'{owner}/{repo}'.lower():
                return {
                    'status': 'REDIRECT_CHANGED',
                    'http_status': 200,
                    'detail': f'仓库已迁移至 github.com/{full_name}',
                    'stars': stars,
                    'pushed_at': pushed_at,
                }
            return {
                'status': 'OK',
                'http_status': 200,
                'detail': f'OK (★{stars})',
                'stars': stars,
                'pushed_at': pushed_at,
            }
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {'status': 'BROKEN', 'http_status': 404, 'detail': 'GitHub 仓库不存在 (404)'}
        if exc.code in (403, 429):
            return _check_http_url(url, timeout)
        return {'status': 'BROKEN', 'http_status': exc.code, 'detail': f'GitHub API HTTP {exc.code}'}
    except Exception as exc:
        return _check_http_url(url, timeout)


def _check_http_url(url: str, timeout: int) -> dict[str, Any]:
    ctx = ssl.create_default_context()
    orig_host = (urlsplit(url).hostname or '').lower()

    def do_req(method: str, extra_headers: dict[str, str] | None = None) -> tuple[int, str, str]:
        headers = {
            'User-Agent': USER_AGENT,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(url, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            if method == 'GET':
                resp.read(4096)
            return resp.getcode(), resp.geturl(), 'OK'

    code = 0
    final_url = url
    err_detail = ''
    for method, extra in (('HEAD', None), ('GET', {'Range': 'bytes=0-8191'})):
        try:
            code, final_url, err_detail = do_req(method, extra)
            break
        except urllib.error.HTTPError as exc:
            code = exc.code
            final_url = exc.geturl() or url
            err_detail = f'HTTP {exc.code}'
            if method == 'HEAD' and exc.code in (307, 308, 400, 403, 405, 501):
                continue
            break
        except Exception as exc:
            err_detail = f'{type(exc).__name__}: {exc}'
            if method == 'HEAD':
                continue
            code = 0
            break

    if 200 <= code < 300:
        final_host = (urlsplit(final_url).hostname or '').lower()
        if any(tok in final_host for tok in ('login.', 'sso.', 'passport.', 'auth.')) and final_host != orig_host:
            return {
                'status': 'WAF_OR_AUTH',
                'http_status': code,
                'detail': f'跳转至登录/鉴权页面 ({final_host})',
            }
        if orig_host and final_host and _root_domain(orig_host) != _root_domain(final_host):
            return {
                'status': 'REDIRECT_CHANGED',
                'http_status': code,
                'detail': f'跨域跳转 -> {final_url}',
            }
        return {'status': 'OK', 'http_status': code, 'detail': f'HTTP {code}'}

    if code in WAF_OR_AUTH_CODES or code in (307, 308):
        return {
            'status': 'WAF_OR_AUTH',
            'http_status': code,
            'detail': f'受限/反爬/JS挑战响应 (HTTP {code})',
        }

    return {
        'status': 'BROKEN',
        'http_status': code,
        'detail': err_detail or '请求失败',
    }


def check_target(url: str, timeout: int, token: str) -> dict[str, Any]:
    u = urlsplit(url)
    if (u.hostname or '').lower() == 'github.com':
        segs = [s for s in (u.path or '').split('/') if s]
        if len(segs) >= 2:
            repo = segs[1][:-4] if segs[1].endswith('.git') else segs[1]
            return _check_github_repo(segs[0], repo, url, timeout, token)
    return _check_http_url(url, timeout)


def collect_targets(github_only: bool = False) -> list[dict[str, str]]:
    sections = lib.load_catalog()
    guides = lib.load_guides()
    targets: list[dict[str, str]] = []
    for _, items in sections:
        for item in items:
            name = item['name']
            src_url = 'https://' + item['path']
            targets.append({'service': name, 'field': 'source', 'url': src_url})
            g = guides.get(name, {})
            if g.get('link'):
                targets.append({'service': name, 'field': 'link', 'url': 'https://' + g['link']})
            fee = g.get('fee')
            if isinstance(fee, list) and len(fee) == 3 and fee[2]:
                targets.append({'service': name, 'field': 'fee_url', 'url': fee[2]})
    if github_only:
        targets = [t for t in targets if (urlsplit(t['url']).hostname or '').lower() == 'github.com']
    return targets


def format_markdown(results: list[dict[str, Any]]) -> str:
    counts = {'OK': 0, 'BROKEN': 0, 'ARCHIVED': 0, 'REDIRECT_CHANGED': 0, 'WAF_OR_AUTH': 0}
    for r in results:
        counts[r['status']] = counts.get(r['status'], 0) + 1

    actionable = [r for r in results if r['status'] in ('BROKEN', 'ARCHIVED', 'REDIRECT_CHANGED')]
    waf_items = [r for r in results if r['status'] == 'WAF_OR_AUTH']

    lines = [
        '### 链接与仓库健康巡检结果',
        '',
        f'- 检测链接总数：**{len(results)}**',
        f'- 正常 (`OK`)：**{counts["OK"]}**',
        f'- 异常/死链 (`BROKEN`)：**{counts["BROKEN"]}**',
        f'- 已归档 (`ARCHIVED`)：**{counts["ARCHIVED"]}**',
        f'- 重定向或仓库迁移 (`REDIRECT_CHANGED`)：**{counts["REDIRECT_CHANGED"]}**',
        f'- 反爬/需登录受限 (`WAF_OR_AUTH`)：**{counts["WAF_OR_AUTH"]}**',
        '',
    ]

    if actionable:
        lines.extend([
            '#### 需要关注或人工核验的链接',
            '',
            '| 服务 | 字段 | 状态 | 详情 | 链接 |',
            '| --- | --- | --- | --- | --- |',
        ])
        for r in actionable:
            detail = r['detail'].replace('|', '/')
            lines.append(f"| {r['service']} | `{r['field']}` | `{r['status']}` | {detail} | {r['url']} |")
        lines.append('')
    else:
        lines.append('> 未发现确认失效或已归档的链接。\n')

    if waf_items:
        lines.extend([
            f'<details><summary>展开受 WAF / 登录策略限制的 {len(waf_items)} 条非死链详情</summary>',
            '',
            '| 服务 | 字段 | 说明 | 链接 |',
            '| --- | --- | --- | --- |',
        ])
        for r in waf_items:
            detail = r['detail'].replace('|', '/')
            lines.append(f"| {r['service']} | `{r['field']}` | {detail} | {r['url']} |")
        lines.extend(['', '</details>', ''])

    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description='Audit health and freshness of ga.fyi links')
    parser.add_argument('--json-out', type=Path, help='Write JSON report to path')
    parser.add_argument('--md-out', type=Path, help='Write Markdown summary to path')
    parser.add_argument('--limit', type=int, default=0, help='Check at most N targets (0 = all)')
    parser.add_argument('--github-only', action='store_true', help='Only check github.com repository URLs')
    parser.add_argument('--timeout', type=int, default=15, help='HTTP timeout seconds')
    parser.add_argument('--workers', type=int, default=6, help='Concurrent check workers')
    args = parser.parse_args()

    token = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or ''
    targets = collect_targets(github_only=args.github_only)
    if args.limit > 0:
        targets = targets[: args.limit]

    unique_urls = sorted({t['url'] for t in targets})
    url_results: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = {pool.submit(check_target, u, args.timeout, token): u for u in unique_urls}
        for fut in as_completed(futs):
            u = futs[fut]
            try:
                url_results[u] = fut.result()
            except Exception as exc:
                url_results[u] = {'status': 'BROKEN', 'http_status': 0, 'detail': f'{type(exc).__name__}: {exc}'}

    merged: list[dict[str, Any]] = []
    for t in targets:
        res = dict(url_results[t['url']])
        res.update(t)
        merged.append(res)

    md = format_markdown(merged)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(md + '\n', encoding='utf8')

    print(md)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
