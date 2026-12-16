from pathlib import Path
from urllib.parse import urlsplit
import re
root = Path(__file__).resolve().parent
data = (root/'src/catalog.txt').read_text(encoding='utf8').strip()
urls=set()
names=set()
for line in data.splitlines():
    if any(x in line for x in ['<','>','"',"'",'`','${','\\']): raise ValueError(line)
    if line.startswith('#'): continue
    name,tags,description,keywords,path=line.split('|')
    u=urlsplit('https://'+path)
    if not re.fullmatch('[MSC]+', tags) or not u.hostname or u.username or ' ' in path or path in urls or name in names: raise ValueError(line)
    names.add(name)
    urls.add(path)
import json
guides=json.loads((root/'src/guides.json').read_text(encoding='utf8'))
assert names==set(guides)
assert len({v['slug'] for v in guides.values()})==len(names)
for g in guides.values():
    assert len(g["uses"])==2 and all(len(pair)==2 for pair in g["uses"])
    assert re.fullmatch('[a-z0-9-]+',g['slug']) and len(g['steps'])==3
    assert g['mode'] and not re.search('[<>]',g['mode'])
    if g['link']: assert urlsplit('https://'+g['link']).hostname
template=(root/'src/template.html').read_text(encoding='utf8')
out=template.replace('CATALOG',data).replace('GUIDES',json.dumps(guides,ensure_ascii=False).replace('<',r'\u003c'))
(root/'index.html').write_text(out,encoding='utf8')
print(len(urls),'unique entries')
