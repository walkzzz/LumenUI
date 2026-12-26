import json

p = 'schema/lumen-schema.json'
doc = json.load(open(p, encoding='utf-8'))

names = [f['name'] for f in doc['common']]
assert 'selected' not in names, '已经加过了'
# 紧跟 visible 之后，语义上成对
i = names.index('visible')
doc['common'].insert(i + 1, {"name": "selected", "kind": "KBool"})

json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
open(p, 'a', encoding='utf-8').write('\n')
print('common', len(doc['common']), [f['name'] for f in doc['common']])
print('fieldsTotal', sum(len(doc['common']) + len(c['fields']) for c in doc['components']))
