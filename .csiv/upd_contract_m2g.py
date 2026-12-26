import json

p = 'schema/api-contract.json'
a = json.load(open(p, encoding='utf-8'))
a['apiVersion'] = '1.9.0'

rs = a['renderShape']
# 保持字段顺序：version/mounted/.../boxes/diags 之后追加 state 不太自然，
# 直接把 state 放在 boxes 之前（与产物输出顺序一致）
new = {}
for k, v in rs.items():
    if k == 'boxes':
        new['state'] = 'string 这一帧使用的初态（`""` 或 `hidden=a,b`）。来自源码里的 `visible: false`；宿主必须把它递回 lumen_dispatch，否则首次点击会把初始不可见的节点全放出来'
    new[k] = v
a['renderShape'] = new

rules = a['dispatchRules']
rules = [r for r in rules if not r.startswith('visible: false')]
rules.append('visible: false 是初态不是动态状态：该节点与整棵子树初始不可见，等价于初态 hidden 含该 id（只取最上层的 id，后代自写不重复）；render/layout/hittest 都按初态渲染，render 把该初态作为 state 回给宿主，之后一律由 hidden 段接管')
a['dispatchRules'] = rules

json.dump(a, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
open(p, 'a', encoding='utf-8').write('\n')
print('version', a['apiVersion'], 'render fields', list(a['renderShape']), 'rules', len(rules))
