import json, io, collections
d = json.load(io.open(r'D:\forMoonbit365\LumenUI\.csiv\audit_m2v.json', encoding='utf-8'))
rows = d.get('rows') or d.get('audit') or []
if not rows:
    # 找第一个 list 值
    for k, v in d.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            rows = v
            break
c = collections.Counter(r.get('status') for r in rows)
print('version', d.get('version'), '| rows', len(rows), '|', dict(c))
blind = [r for r in rows if r.get('status') == 'BLIND']
print('BLIND', len(blind))
for r in blind:
    print('  ', r.get('kind') + '.' + r.get('field'))
