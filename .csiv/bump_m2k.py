"""M2-K 升契约：apiVersion 1.12.0 -> 1.13.0；boxes 末位加 `on`。"""
import io
import json

P = 'schema/api-contract.json'
d = json.load(io.open(P, encoding='utf-8'))

assert d['apiVersion'] in ('1.12.0', '1.13.0'), d['apiVersion']
d['apiVersion'] = '1.13.0'

boxes = d['renderShape']['boxes']
if ',en,on}>' not in boxes:
    assert ',en}>' in boxes, boxes
    boxes = boxes.replace(',en}>', ',en,on}>', 1)
# 补 `on` 的字段说明（幂等：已经写过就不重复）
if '`on` = 这个组件自己的开关' not in boxes:
    boxes = boxes + (
        '。`on` = 这个组件自己的开关是不是开着：`Checkbox` 读 `checked`、`Switch` 读 `on`，'
        '**其余组件恒 false**（与 `en` 方向相反：`en` 恒 true 是「不拦」，`on` 恒 false 是「没开」）。'
        '`on` 与 `sel` 不同：`sel` 同父互斥选一项，`on` 可以全开。'
        '**`on == false` 不代表这是个关着的开关**，先看 kind——与 `en` 的陷阱同型。'
    )
d['renderShape']['boxes'] = boxes

d['note'] = (
    '1.13.0（M2-K）：`boxes` 末位再加一个 `on`——「这个组件自己的开关是不是开着」。'
    '`Checkbox` 读 `checked`、`Switch` 读 `on`，**其余组件恒 false**（方向与 `en` 相反：'
    '`en` 恒 true 表示「不拦」，`on` 恒 false 表示「没开」）。'
    '`on` 与 `sel` 是两件事：`sel` 同父互斥地选一项，`on` 可以全开。'
    '本版只做**声明侧初态 + 首帧画对**；点一下翻转要等 M2-L（新增 state 段与动词）。'
    '上一版 1.12.0（M2-J）：`boxes` 末位加 `en`（只有 Button 读 `enabled`）、'
    '`dispatchShape` 的 `handled` 后加 `blocked`（命中链上遇到 `en==false` 就地吞掉点击，不冒泡）。'
)

io.open(P, 'w', encoding='utf-8', newline='\n').write(
    json.dumps(d, ensure_ascii=False, indent=2) + '\n')
print('apiVersion ->', d['apiVersion'])
print('boxes ->', d['renderShape']['boxes'][-60:])
