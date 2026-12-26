import json

p = 'schema/api-contract.json'
a = json.load(open(p, encoding='utf-8'))

rules = a['dispatchRules']
rules = [r for r in rules if not r.startswith('show 让目标真的可见')]
rules.append('show 让目标真的可见：目标自身被藏就去掉它；目标没被藏但祖先在 hidden 里，连带把挡路的祖先一并去掉（对称于 hide 的连带子树）。目标在 AST 里不存在 → 这一步走不通（handled=false，整串不执行）')
rules.append('hide/show 的判定在完整 AST 上做，不在过滤后的可见树上做：可见树已经把被藏节点摘掉，问不出「目标是否存在」「谁挡着它」')
a['dispatchRules'] = rules
json.dump(a, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
open(p, 'a', encoding='utf-8').write('\n')
print('rules:', len(rules))
print(rules[-2][:40], '|', rules[-1][:40])
