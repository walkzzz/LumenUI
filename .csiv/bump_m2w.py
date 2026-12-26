import json, io

P = r'D:\forMoonbit365\LumenUI\schema\api-contract.json'
c = json.load(io.open(P, encoding='utf-8'))

# 1) 盒模板：frac 之后加 mask（27 -> 28）
old_tpl = 'on,prog,frac}>'
assert old_tpl in c['renderShape']['boxes'], 'box 模板锚点没找到'
assert 'mask' not in c['renderShape']['boxes'], '盒模板里已经有 mask 了？'

# 2) 说明文字末尾追加 mask 口径
tail_add = (
    '末尾第 28 个字段 `mask` 是 `Dialog` 的遮罩开关（Bool，**其余 kind 恒 false**）：'
    '`false` 既是「没写」也是正确语义（缺省不该带遮罩），所以它不需要哨兵（E89 不适用），'
    '而 `true` 会让绘制侧在它**之前**画的内容上盖一层（色 #111827、alpha 0.45）。'
    '`mask` **不改几何**（E86）：四坐标与不写时逐盒相同，布局核不读它做任何计算。'
    '铺哪里由 parent 链可达性决定，不许依赖盒表先序（E93）。'
)

c['renderShape']['boxes'] = c['renderShape']['boxes'].replace(old_tpl, 'on,prog,frac,mask}>', 1) + tail_add

# 3) 第 40 条规则
rule = (
    '40. 整屏级绘制效果（`Dialog.mask`）的契约：盒字段 `mask`（Bool，只有 Dialog 有值，其余恒 false，'
    '接在 `frac` 之后第 28 字段）。`false` 既是「没写」也是正确语义（缺省不该带遮罩），所以不需要哨兵。'
    '`mask` **不改几何**（E86）：四坐标与不写时逐盒相同。绘制侧口径（E93）：**按 parent 链可达性分两趟**——'
    '先画「不在任何遮罩子树里、且自身不是遮罩」的盒，铺一层遮罩（色 #111827、alpha 0.45；'
    'Canvas 写 `rgba(17,24,39,0.45)`，Pillow 走 `Image.blend(...,(17,24,39),0.45)`，两侧同值），'
    '再画遮罩 Dialog 自身及其全部后代。**不许**在 Dialog 的画盒分支里就地铺一层——'
    '那会隐式依赖「盒表先序、Dialog 之后没有非后代盒」，而盒序是布局核的实现细节、契约里没有这一条。'
    '限制：同屏多个遮罩只铺一次、不叠 alpha（叠加规则未定义）；遮罩不参与命中测试（本版无「点外部关闭」）。'
    '闸门侧本版**零改动**：非 Dialog 写 `mask` 仍是 `E1a`，`mask: 1` 仍是 `E1b`。'
)
assert len(c['dispatchRules']) == 39, len(c['dispatchRules'])
c['dispatchRules'].append(rule)

c['apiVersion'] = '1.25.0'
io.open(P, 'w', encoding='utf-8', newline='\n').write(json.dumps(c, ensure_ascii=False, indent=2) + '\n')

d = json.load(io.open(P, encoding='utf-8'))
print('apiVersion =', d['apiVersion'])
print('rules =', len(d['dispatchRules']))
print('last starts =', d['dispatchRules'][-1][:24])
print('box tpl head =', d['renderShape']['boxes'][:78])
print('box tpl tail =', d['renderShape']['boxes'][-60:])
