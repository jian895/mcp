from pathlib import Path
from urllib.parse import urlsplit
import json
import re

root = Path(__file__).resolve().parent
data = (root / 'src/catalog.txt').read_text(encoding='utf8').strip()
urls = set()
names = set()
for line in data.splitlines():
    if any(x in line for x in ['<', '>', '"', "'", '`', '${', '\\']):
        raise ValueError(line)
    if line.startswith('#'):
        continue
    name, tags, description, keywords, path = line.split('|')
    u = urlsplit('https://' + path)
    if (
        not re.fullmatch('[MSC]+', tags)
        or not u.hostname
        or u.username
        or ' ' in path
        or path in urls
        or name in names
    ):
        raise ValueError(line)
    names.add(name)
    urls.add(path)

guides = json.loads((root / 'src/guides.json').read_text(encoding='utf8'))
assert names == set(guides)
assert len({v['slug'] for v in guides.values()}) == len(names)
for g in guides.values():
    assert len(g['uses']) == 2 and all(len(pair) == 2 for pair in g['uses'])
    assert re.fullmatch('[a-z0-9-]+', g['slug']) and len(g['steps']) == 3
    assert g['mode'] and not re.search('[<>]', g['mode'])
    if g['link']:
        assert urlsplit('https://' + g['link']).hostname

template = (root / 'src/template.html').read_text(encoding='utf8')
css = (root / 'src/styles.css').read_text(encoding='utf8').strip()
js = (root / 'src/app.js').read_text(encoding='utf8').strip()

assert js.count('__CATALOG_DATA__') == 1
assert js.count('__GUIDES_DATA__') == 1
assert template.count('/*__INLINE_CSS__*/') == 1
assert template.count('/*__INLINE_JS__*/') == 1
assert '</script' not in js.lower()
assert '</style' not in css.lower()

guides_json = json.dumps(guides, ensure_ascii=False).replace('<', r'\u003c')
js_out = js.replace('__CATALOG_DATA__', data, 1).replace('__GUIDES_DATA__', guides_json, 1)
out = template.replace('/*__INLINE_CSS__*/', css, 1).replace('/*__INLINE_JS__*/', js_out, 1)

out_path = root / 'index.html'
out_path.write_text(out, encoding='utf8')
size_kb = out_path.stat().st_size / 1024
print(f'{len(urls)} unique entries ({size_kb:.1f} KB)')

