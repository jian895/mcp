#!/usr/bin/env python3
"""Verify build.py, index.html standalone integrity, inline JS syntax, and catalog parity."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog_lib as lib


def main() -> int:
    parser = argparse.ArgumentParser(description='Build and verify ga.fyi static site integrity')
    parser.add_argument(
        '--check-clean',
        action='store_true',
        help='Verify rebuilding index.html leaves git working tree unchanged for index.html',
    )
    args = parser.parse_args()

    # 1. Run build.py
    build_res = subprocess.run([sys.executable, str(lib.ROOT / 'build.py')], cwd=lib.ROOT, text=True, capture_output=True)
    if build_res.returncode != 0:
        print(f'BUILD_FAILED:\n{build_res.stdout}\n{build_res.stderr}', file=sys.stderr)
        return 1

    if args.check_clean:
        diff_res = subprocess.run(['git', 'diff', '--exit-code', 'index.html'], cwd=lib.ROOT, text=True, capture_output=True)
        if diff_res.returncode != 0:
            print('INDEX_OUT_OF_DATE: index.html does not match src/. Run python3 build.py and commit index.html.', file=sys.stderr)
            return 1

    html = lib.INDEX_PATH.read_text(encoding='utf8')

    # 2. Check no leftover tokens & no external script/stylesheet/font assets
    for tok in ('__INLINE_CSS__', '__INLINE_JS__', '__CATALOG_DATA__', '__GUIDES_DATA__'):
        if tok in html:
            print(f'ERROR: Leftover build token {tok} in index.html', file=sys.stderr)
            return 1

    if re.search(r'<script[^>]+src=', html, re.I):
        print('ERROR: External <script src=...> found in index.html', file=sys.stderr)
        return 1
    if re.search(r'<link[^>]+rel=["\']stylesheet["\']', html, re.I):
        print('ERROR: External stylesheet <link> found in index.html', file=sys.stderr)
        return 1
    if 'fonts.googleapis.com' in html.lower() or 'fonts.gstatic.com' in html.lower():
        print('ERROR: External web fonts found in index.html', file=sys.stderr)
        return 1

    head_no_style = re.sub(r'<style>.*?</style>', '', html.split('</head>')[0], flags=re.S | re.I)
    for tag in re.findall(r'<(?:script|link)[^>]+>', head_no_style, re.I):
        if any(cdn in tag.lower() for cdn in ('jsdelivr', 'unpkg', 'cdnjs')):
            print(f'ERROR: External CDN tag found in <head>: {tag}', file=sys.stderr)
            return 1

    # 3. Brand / structure checks
    for required in ('ga.fyi', 'data:image/svg+xml', 'CATEGORY_SYMBOLS'):
        if required not in html:
            print(f'ERROR: Required marker {required!r} missing from index.html', file=sys.stderr)
            return 1

    if not lib.CNAME_PATH.exists() or lib.CNAME_PATH.read_text(encoding='utf8').strip() != 'ga.fyi':
        print('ERROR: CNAME file missing or not equal to ga.fyi', file=sys.stderr)
        return 1

    # 4. Syntax check extracted inline JS
    m = re.search(r'<script>(.*)</script>\s*</body>', html, re.S)
    if not m:
        print('ERROR: Could not extract inline <script> from index.html', file=sys.stderr)
        return 1
    with tempfile.NamedTemporaryFile('w', suffix='.js', encoding='utf8', delete=True) as tmp:
        tmp.write(m.group(1))
        tmp.flush()
        node_res = subprocess.run(['node', '--check', tmp.name], capture_output=True, text=True)
        if node_res.returncode != 0:
            print(f'ERROR: JS syntax check failed:\n{node_res.stderr}', file=sys.stderr)
            return 1

    # 5. Catalog / guides / BRANDS / fee parity checks
    sections = lib.load_catalog()
    guides = lib.load_guides()
    config = lib.load_sources()
    valid_fees = set(config['fee_options'])

    all_entries = [item for _, entries in sections for item in entries]
    names = {item['name'] for item in all_entries}
    if names != set(guides.keys()):
        print('ERROR: catalog.txt and guides.json service names mismatch', file=sys.stderr)
        return 1

    app_text = lib.APP_JS_PATH.read_text(encoding='utf8')
    brand_match = re.search(r'  const BRANDS = \{\n(.*?)\n  \};', app_text, re.S)
    if not brand_match:
        print('ERROR: BRANDS block not found in src/app.js', file=sys.stderr)
        return 1
    brands_block = brand_match.group(1)

    m_cnt = s_cnt = c_cnt = fee_cnt = 0
    for item in all_entries:
        name = item['name']
        tags = item['tags']
        g = guides[name]
        if 'M' in tags:
            m_cnt += 1
            fee = g.get('fee')
            if not isinstance(fee, list) or len(fee) != 3 or fee[0] not in valid_fees:
                print(f'ERROR: MCP entry {name!r} has invalid or missing fee: {fee!r}', file=sys.stderr)
                return 1
            fee_cnt += 1
        else:
            if 'fee' in g:
                print(f'ERROR: Non-MCP entry {name!r} unexpectedly has fee', file=sys.stderr)
                return 1
        added = g.get('added')
        if not isinstance(added, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', added):
            print(f'ERROR: Entry {name!r} has invalid or missing added date: {added!r}', file=sys.stderr)
            return 1
        if 'S' in tags:
            s_cnt += 1
        if 'C' in tags:
            c_cnt += 1

        escaped_name = name.replace('\\', '\\\\').replace("'", "\\'")
        if f"'{name}':" not in brands_block and f"'{escaped_name}':" not in brands_block:
            print(f'ERROR: Missing BRANDS entry in src/app.js for {name!r}', file=sys.stderr)
            return 1

        if lib.contains_suspected_secret(json_dumps_safe(g)):
            print(f'ERROR: Suspected secret detected in guides.json for {name!r}', file=sys.stderr)
            return 1

    print(
        f'VERIFY_OK: total={len(all_entries)}, M={m_cnt}, S={s_cnt}, C={c_cnt}, '
        f'fee={fee_cnt}, html_bytes={len(html)}'
    )
    return 0


def json_dumps_safe(obj: object) -> str:
    import json
    return json.dumps(obj, ensure_ascii=False)


if __name__ == '__main__':
    raise SystemExit(main())
