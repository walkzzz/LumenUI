import json, io

p = '.csiv/issues.jsonl'
rows = []
for line in open(p, encoding='utf-8'):
    if line.strip():
        rows.append(json.loads(line))

fixed = 0
for r in rows:
    if r.get('stage') == 'M2-F' and r.get('found_phase') is None:
        r['found_phase'] = 'pre-release'
        fixed += 1

with open(p, 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')

# issues.json 是派生汇总，若存在同结构也同步
try:
    doc = json.load(open('.csiv/issues.json', encoding='utf-8'))
    print('issues.json keys:', list(doc)[:6] if isinstance(doc, dict) else type(doc))
except Exception as e:
    print('issues.json skip:', e)

print('fixed rows:', fixed, 'total:', len(rows))
