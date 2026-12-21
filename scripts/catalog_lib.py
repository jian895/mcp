#!/usr/bin/env python3
"""Shared catalog, guide, validation, and safe file-update helpers for ga.fyi."""

from __future__ import annotations

import ipaddress
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / 'src'
CATALOG_PATH = SRC_DIR / 'catalog.txt'
GUIDES_PATH = SRC_DIR / 'guides.json'
APP_JS_PATH = SRC_DIR / 'app.js'
INDEX_PATH = ROOT / 'index.html'
CNAME_PATH = ROOT / 'CNAME'
SOURCES_PATH = Path(__file__).resolve().parent / 'sources.json'
REJECTED_PATH = Path(__file__).resolve().parent / 'rejected_repos.json'


def load_rejected_cache(path: Path = REJECTED_PATH, ttl_days: int = 90) -> dict[str, dict[str, str]]:
    import datetime as _dt
    import json as _json

    if not path.exists():
        return {}
    try:
        raw = _json.loads(path.read_text(encoding='utf8'))
    except Exception:
        return {}
    if not isinstance(raw, dict):
        return {}

    today = _dt.date.today()
    cleaned: dict[str, dict[str, str]] = {}
    for key, val in raw.items():
        if not isinstance(key, str) or not isinstance(val, dict):
            continue
        date_str = str(val.get('date') or '').strip()
        try:
            dt = _dt.date.fromisoformat(date_str)
        except ValueError:
            continue
        if (today - dt).days <= ttl_days:
            cleaned[key.lower()] = {
                'date': date_str,
                'reason': str(val.get('reason') or ''),
            }
    return cleaned


def save_rejected_cache(cache: dict[str, dict[str, str]], path: Path = REJECTED_PATH) -> None:
    import json as _json

    ordered = {k: cache[k] for k in sorted(cache)}
    path.write_text(_json.dumps(ordered, ensure_ascii=False, indent=2) + '\n', encoding='utf8')

FORBIDDEN_CATALOG_CHARS = ['<', '>', '"', "'", '`', '${', '\\']

SECRET_PATTERNS = [
    re.compile(r'\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{20,}\b'),
    re.compile(r'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b'),
    re.compile(r'\bgithub_pat_[A-Za-z0-9_]{20,}\b'),
    re.compile(r'\bAKIA[0-9A-Z]{16}\b'),
    re.compile(r'\bAIza[0-9A-Za-z_-]{30,}\b'),
    re.compile(r'\bLTAI[0-9A-Za-z]{16,}\b'),
    re.compile(r'\bxox[baprs]-[0-9A-Za-z-]{15,}\b'),
    re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----'),
]


def load_sources() -> dict[str, Any]:
    return json.loads(SOURCES_PATH.read_text(encoding='utf8'))


def load_catalog(path: Path = CATALOG_PATH) -> list[tuple[str, list[dict[str, str]]]]:
    text = path.read_text(encoding='utf8').strip()
    sections: list[tuple[str, list[dict[str, str]]]] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith('#'):
            sections.append((line[1:].strip(), []))
        else:
            if not sections:
                raise ValueError(f'Catalog item before any #category header: {line}')
            name, tags, desc, alias, item_path = line.split('|')
            sections[-1][1].append({
                'name': name,
                'tags': tags,
                'desc': desc,
                'alias': alias,
                'path': item_path,
            })
    return sections


def write_catalog(sections: list[tuple[str, list[dict[str, str]]]], path: Path = CATALOG_PATH) -> None:
    lines: list[str] = []
    for cat, entries in sections:
        lines.append(f'#{cat}')
        for item in entries:
            lines.append(
                '|'.join([
                    item['name'],
                    item['tags'],
                    item['desc'],
                    item['alias'],
                    item['path'],
                ])
            )
    path.write_text('\n'.join(lines) + '\n', encoding='utf8')


def load_guides(path: Path = GUIDES_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding='utf8'))


def write_guides(guides: dict[str, Any], path: Path = GUIDES_PATH) -> None:
    path.write_text(json.dumps(guides, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def strip_protocol(url: str) -> str:
    s = url.strip()
    if s.startswith('https://'):
        return s[8:]
    if s.startswith('http://'):
        return s[7:]
    return s


def normalize_url_key(url_or_path: str) -> str:
    raw = strip_protocol(url_or_path).strip()
    if not raw:
        return ''
    parts = urlsplit('https://' + raw)
    host = (parts.hostname or '').lower()
    if host.startswith('www.'):
        host = host[4:]
    path = parts.path or ''
    if host == 'github.com':
        segs = [s for s in path.split('/') if s]
        if len(segs) >= 2:
            owner = segs[0].lower()
            repo = segs[1].lower()
            if repo.endswith('.git'):
                repo = repo[:-4]
            return f'github.com/{owner}/{repo}'
    clean_path = path.rstrip('/')
    query = f'?{parts.query}' if parts.query else ''
    return f'{host}{clean_path}{query}'.lower()


def collect_existing_url_keys(
    sections: list[tuple[str, list[dict[str, str]]]],
    guides: dict[str, Any],
) -> set[str]:
    keys: set[str] = set()
    for _, entries in sections:
        for item in entries:
            k = normalize_url_key(item['path'])
            if k:
                keys.add(k)
            keys.add(item['path'].lower())
    for g in guides.values():
        link = g.get('link') or ''
        if link:
            k = normalize_url_key(link)
            if k:
                keys.add(k)
    return keys


def is_safe_public_url(url: str) -> bool:
    parts = urlsplit(url.strip())
    if parts.scheme not in ('http', 'https') or not parts.hostname:
        return False
    host = parts.hostname.lower().strip('.')
    if host in ('localhost', '127.0.0.1', '::1') or host.endswith('.local') or '.' not in host:
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    except ValueError:
        pass
    return True


def contains_suspected_secret(text: str) -> bool:
    if not text:
        return False
    for pat in SECRET_PATTERNS:
        if pat.search(text):
            return True
    return False


def _strip_dangerous_tags(text: str) -> str:
    s = re.sub(r'</\s*(?:script|style)[^>]*>', '', str(text), flags=re.I)
    return s.replace('<', '').replace('>', '').strip()


def sanitize_catalog_text(text: str) -> str:
    s = str(text or '').replace('\r', ' ').replace('\n', ' ').replace('|', '/').replace('\\', ' ')
    s = s.replace('${', '').replace('"', '').replace("'", '').replace('`', '')
    s = _strip_dangerous_tags(s)
    return re.sub(r'\s+', ' ', s).strip()


def sanitize_catalog_path(url_or_path: str) -> str:
    s = strip_protocol(url_or_path).strip().split('#')[0]
    s = re.sub(r'\s+', '', s)
    for bad in FORBIDDEN_CATALOG_CHARS:
        s = s.replace(bad, '')
    if s.startswith('github.com/'):
        s = s.rstrip('/')
        if s.endswith('.git'):
            s = s[:-4]
    return s


def canonical_tags(raw_tags: Any) -> str:
    if isinstance(raw_tags, list):
        raw = ''.join(str(x).upper() for x in raw_tags)
    else:
        raw = str(raw_tags or '').upper()
    out = ''
    for ch in ('M', 'S', 'C'):
        if ch in raw:
            out += ch
    return out


def validate_and_normalize_entry(
    raw: dict[str, Any],
    existing_names: set[str],
    existing_slugs: set[str],
    existing_keys: set[str],
    config: dict[str, Any],
) -> tuple[dict[str, Any] | None, str | None]:
    if not isinstance(raw, dict):
        return None, 'Entry is not a JSON object'
    if raw.get('eligible') is not True:
        return None, str(raw.get('reason') or 'Marked ineligible by extractor')

    category = sanitize_catalog_text(str(raw.get('category') or ''))
    if category not in config['categories']:
        return None, f'Invalid category: {category}'

    tags = canonical_tags(raw.get('tags'))
    if not tags or not re.fullmatch(r'[MSC]+', tags):
        return None, f'Invalid tags: {raw.get("tags")}'

    name = sanitize_catalog_text(str(raw.get('name') or ''))
    if not name or len(name) > 40:
        return None, f'Invalid name length: {name!r}'
    if name in existing_names:
        return None, f'Duplicate service name: {name}'

    raw_slug = str(raw.get('slug') or '').lower().strip()
    slug = re.sub(r'[^a-z0-9-]+', '-', raw_slug).strip('-')
    if not slug or not re.fullmatch(r'[a-z0-9-]+', slug):
        return None, f'Invalid slug: {raw_slug!r}'
    if slug in existing_slugs:
        return None, f'Duplicate slug: {slug}'

    path = sanitize_catalog_path(str(raw.get('path') or raw.get('url') or ''))
    u = urlsplit('https://' + path)
    if not path or not u.hostname or u.username or '.' not in u.hostname or ' ' in path:
        return None, f'Invalid path: {path!r}'
    if not is_safe_public_url('https://' + path):
        return None, f'Unsafe or non-public URL path: {path!r}'
    norm_key = normalize_url_key(path)
    if norm_key in existing_keys or path.lower() in existing_keys:
        return None, f'Duplicate URL key: {norm_key}'

    desc = sanitize_catalog_text(str(raw.get('desc') or ''))
    if len(desc) < 6:
        return None, f'Description too short: {desc!r}'
    if len(desc) > 100:
        desc = desc[:97].rstrip(' ，。、') + '…'

    alias = sanitize_catalog_text(str(raw.get('alias') or slug.replace('-', ' ')))
    if not alias:
        alias = slug.replace('-', ' ')

    mode = _strip_dangerous_tags(raw.get('mode') or '待核实')
    req = _strip_dangerous_tags(raw.get('req') or '以官方说明为准')
    prompt = _strip_dangerous_tags(raw.get('prompt') or f'用 {name} 完成一次只读查询并总结结果。')
    question = _strip_dangerous_tags(raw.get('question') or '如何确认连接和授权已经生效？')
    answer = _strip_dangerous_tags(raw.get('answer') or '完成凭证或账号配置后，建议先执行一次低风险的只读工具调用进行验证。')

    raw_uses = raw.get('uses')
    if not isinstance(raw_uses, list) or len(raw_uses) != 2:
        return None, 'uses must contain exactly 2 items'
    uses: list[list[str]] = []
    for pair in raw_uses:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            return None, 'Each uses item must be a 2-string pair'
        t, b = _strip_dangerous_tags(pair[0]), _strip_dangerous_tags(pair[1])
        if not t or not b:
            return None, 'Empty string in uses'
        uses.append([t, b])

    raw_steps = raw.get('steps')
    if not isinstance(raw_steps, list) or len(raw_steps) != 3:
        return None, 'steps must contain exactly 3 strings'
    steps = [_strip_dangerous_tags(s) for s in raw_steps]
    if any(not s for s in steps):
        return None, 'Empty string in steps'

    link = sanitize_catalog_path(str(raw.get('link') or ''))
    if link:
        lu = urlsplit('https://' + link)
        if not lu.hostname or not is_safe_public_url('https://' + link):
            link = ''

    code = str(raw.get('code') or '').strip()
    code = re.sub(r'</\s*(?:script|style)[^>]*>', '', code, flags=re.I)
    code = code.replace('<', '').replace('>', '').strip()
    if contains_suspected_secret(code):
        return None, 'Suspected secret detected in code snippet'
    if code.startswith('@'):
        at_parts = code[1:].split()
        if not at_parts or not re.match(r'^https?://', at_parts[0]):
            code = ''
    elif code.startswith('!'):
        if 'M' not in tags or '~' in code or '#' in code or '\n' in code:
            lines = [ln.strip() for ln in code[1:].splitlines() if ln.strip()]
            code = '~'.join(lines)
        elif "'" in code or '"' in code:
            code = code.replace("'", '').replace('"', '').strip()
            if not code.startswith('!') or len(code) <= 1:
                code = ''
    elif '\n' in code:
        lines = [ln.strip() for ln in code.splitlines() if ln.strip()]
        code = '~'.join(lines)

    for text_field in (mode, req, prompt, question, answer, *steps, *(x for p in uses for x in p)):
        if contains_suspected_secret(text_field):
            return None, 'Suspected secret detected in text field'

    guide_entry: dict[str, Any] = {
        'slug': slug,
        'mode': mode,
        'req': req,
        'steps': steps,
        'prompt': prompt,
        'code': code,
        'link': link,
        'question': question,
        'answer': answer,
        'uses': uses,
    }

    if 'M' in tags:
        raw_fee = raw.get('fee')
        valid_fees = set(config['fee_options'])
        if isinstance(raw_fee, list) and len(raw_fee) == 3:
            f_tag = _strip_dangerous_tags(raw_fee[0])
            if f_tag not in valid_fees:
                f_tag = '待确认'
            f_note = _strip_dangerous_tags(raw_fee[1]) or '具体计费规则请以官方控制台或文档为准。'
            f_url = str(raw_fee[2] or '').strip()
            if f_url and (not re.match(r'^https?://', f_url) or not is_safe_public_url(f_url) or '<' in f_url or '>' in f_url):
                f_url = ''
            guide_entry['fee'] = [f_tag, f_note, f_url]
        else:
            guide_entry['fee'] = [
                '待确认',
                '官方仓库未注明明确计费规则，请以平台控制台或官方定价页为准。',
                '',
            ]

    raw_brand = raw.get('brand') or {}
    color = str(raw_brand.get('color') or '#1d5cff').strip()
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
        color = '#1d5cff'
    label = sanitize_catalog_text(str(raw_brand.get('label') or name[0]))
    if not label or len(label) > 2:
        label = name[0]
    brand: dict[str, Any] = {'color': color.lower(), 'label': label}
    if len(label) == 2:
        brand['twoChar'] = True

    env_vars: dict[str, str] = {}
    raw_env = raw.get('env_vars')
    if isinstance(raw_env, dict) and code.startswith('!'):
        for k, v in raw_env.items():
            ks = str(k).strip()
            vs = _strip_dangerous_tags(str(v or 'YOUR_VALUE')).replace('\n', ' ').strip()
            if re.fullmatch(r'[A-Z][A-Z0-9_]{1,50}', ks) and vs and not contains_suspected_secret(vs):
                env_vars[ks] = vs

    return {
        'category': category,
        'catalog': {
            'name': name,
            'tags': tags,
            'desc': desc,
            'alias': alias,
            'path': path,
        },
        'guide': guide_entry,
        'brand': brand,
        'env_vars': env_vars,
    }, None


def _js_quote(s: str) -> str:
    escaped = (
        str(s)
        .replace('\\', '\\\\')
        .replace("'", "\\'")
        .replace('\n', ' ')
        .replace('\r', ' ')
        .replace('</', '<\\/')
    )
    return f"'{escaped}'"


def insert_brand_into_app_js(
    app_text: str,
    name: str,
    brand: dict[str, Any],
    slug: str | None = None,
    env_vars: dict[str, str] | None = None,
) -> str:
    brand_block_re = re.compile(r'(  const BRANDS = \{\n)(.*?)(\n  \};)', re.S)
    m = brand_block_re.search(app_text)
    if not m:
        raise ValueError('Could not locate BRANDS object in src/app.js')
    body = m.group(2)
    if f"{_js_quote(name)}:" not in body and f"'{name}':" not in body:
        parts = [f"color: {_js_quote(brand['color'])}", f"label: {_js_quote(brand['label'])}"]
        if brand.get('twoChar'):
            parts.append('twoChar: true')
        new_line = f"    {_js_quote(name)}: {{ {', '.join(parts)} }}"
        body = body.rstrip() + ',\n' + new_line
        app_text = app_text[: m.start(2)] + body + app_text[m.end(2) :]

    if slug and env_vars:
        env_re = re.compile(r'(  const ENV_TEMPLATES = \{\n)(.*?)(\n  \};)', re.S)
        em = env_re.search(app_text)
        if em:
            ebody = em.group(2)
            key_repr = slug if re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]*', slug) else _js_quote(slug)
            if not re.search(rf'(?:[\'"])?{re.escape(slug)}(?:[\'"])?\s*:', ebody):
                kv_items = ', '.join(f'{k}: {_js_quote(v)}' for k, v in env_vars.items())
                new_env = f'    {key_repr}: {{ {kv_items} }}'
                ebody = ebody.rstrip() + ',\n' + new_env
                app_text = app_text[: em.start(2)] + ebody + app_text[em.end(2) :]

    return app_text


def update_date_stamps_in_app_js(app_text: str, date_str: str) -> str:
    return re.sub(r'\d{4}-\d{2}-\d{2} 整理', f'{date_str} 整理', app_text)


def add_entry_to_repo_files(entry: dict[str, Any], date_str: str) -> None:
    sections = load_catalog()
    guides = load_guides()

    cat_name = entry['category']
    cat_item = entry['catalog']
    added = False
    for sec_cat, items in sections:
        if sec_cat == cat_name:
            items.append(cat_item)
            added = True
            break
    if not added:
        raise ValueError(f'Category {cat_name!r} not found in catalog.txt')

    entry['guide']['added'] = date_str
    guides[cat_item['name']] = entry['guide']
    write_catalog(sections)
    write_guides(guides)

    app_text = APP_JS_PATH.read_text(encoding='utf8')
    app_text = insert_brand_into_app_js(
        app_text,
        cat_item['name'],
        entry['brand'],
        slug=entry['guide']['slug'],
        env_vars=entry.get('env_vars') or None,
    )
    app_text = update_date_stamps_in_app_js(app_text, date_str)
    APP_JS_PATH.write_text(app_text, encoding='utf8')
