import io
import json
import re
from pathlib import Path

d = json.load(io.open('schema/lumen-schema.json', encoding='utf-8'))
print('=== 1. 三个「自带选中态」组件的字段 ===')
for c in d['components']:
    if c['name'] in ('Tabs', 'Checkbox', 'Switch', 'Radio', 'Segmented'):
        print(' ', c['name'], [f['name'] for f in c.get('fields', [])])

print('\n=== 2. 语料里这些字段被写了几次 ===')
srcs = {}
for p in list(Path('probe/lumen-lab/assets/screens_lumen').glob('*.lumen')):
    srcs[p.name] = io.open(p, encoding='utf-8').read()
srcs['corpus.mbt'] = io.open('probe/lumen-moon/corpus.mbt', encoding='utf-8').read()

for field in ('active', 'checked', 'on:', 'loading', 'value:'):
    hits = []
    for name, s in srcs.items():
        n = len(re.findall(r'\b' + re.escape(field.rstrip(':')) + r'\s*:', s))
        if n:
            hits.append(f'{name}={n}')
    print(f'  {field:10s} -> ' + (', '.join(hits) if hits else '0 处'))

print('\n=== 3. 这三个组件在语料里出现几次 ===')
for kind in ('Tabs', 'Checkbox', 'Switch'):
    n = sum(len(re.findall(r'\b' + kind + r'\s*\{', s)) for s in srcs.values())
    print(f'  {kind:10s} -> {n} 处')
