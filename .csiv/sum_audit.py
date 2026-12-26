import json, io, sys, collections

path = sys.argv[1] if len(sys.argv) > 1 else r'D:\forMoonbit365\LumenUI\.csiv\audit_m2r.json'
d = json.load(io.open(path, encoding='utf-8'))
rows = d.get('rows') or d.get('audit') or []
if not rows:
    for k, v in d.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            rows = v
            break
c = collections.Counter(r.get('status') for r in rows)
print('file', path)
print('version', d.get('version'), '| rows', len(rows), '|', dict(c))
for st in ('BLIND', 'SKIP'):
    hit = [r for r in rows if r.get('status') == st]
    print(f'{st} {len(hit)}')
    for r in hit:
        print('  ', str(r.get('kind')) + '.' + str(r.get('field')))
