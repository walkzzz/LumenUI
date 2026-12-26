# -*- coding: utf-8 -*-
"""M2-Q step2：版本号 1.19.0、契约补 drag 段、schema 补 step.default。"""
import io, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def rd(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()

def wr(p, s):
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)

def rep(s, old, new, tag):
    if s.count(old) != 1:
        print("MISS/DUP", tag, s.count(old))
        sys.exit(1)
    return s.replace(old, new)

# 1 api.mbt 版本
p = os.path.join(ROOT, "probe", "lumen-moon", "cmd", "api", "api.mbt")
s = rd(p)
s = rep(s, 'const API_VERSION : String = "1.18.0"', 'const API_VERSION : String = "1.19.0"', "API_VERSION")
wr(p, s)

# 2 api-contract.json
p = os.path.join(ROOT, "schema", "api-contract.json")
s = rd(p)
s = rep(s, '"apiVersion": "1.18.0"', '"apiVersion": "1.19.0"', "apiVersion")

s = rep(s,
    "段序 hidden→selected→checked→disabled→scroll→value，未知段接末尾）",
    "段序 hidden→selected→checked→disabled→scroll→value→drag，未知段接末尾）",
    "renderShape.state.order")

s = rep(s,
    "\"state\": \"string 紧凑状态串 v6，如 `checked=agree;disabled=submit`。",
    "\"state\": \"string 紧凑状态串 v7，如 `checked=agree;disabled=submit;drag=s:720`。",
    "dispatchShape.state.ver")

s = rep(s,
    "blocked 时这一串与入参**逐字节相同**。\",\n    \"boxes\": \"array 执行后的新几何",
    "blocked 时这一串与入参**逐字节相同**。v7 起 `drag` 段（拖动中的滑块位置，千分比）原样回写，宿主抬手时自行删段。\",\n    \"boxes\": \"array 执行后的新几何",
    "dispatchShape.state.drag")

# dispatchRules 末尾追加两条（在最后一条 tone default 之后）
old_tail = '    "`tone` 的缺省由 schema 的 `default` 定，不由绘制层定：ProgressBar 缺省 `Primary`（主色）、Badge 缺省 `Danger`（#ef4444，即引入 tone 之前的颜色）。这两条必须与盒表实测缺省一致，门禁会对不上就红——否则 default 只是文档。"\n  ],'
new_tail = ('    "`tone` 的缺省由 schema 的 `default` 定，不由绘制层定：ProgressBar 缺省 `Primary`（主色）、Badge 缺省 `Danger`（#ef4444，即引入 tone 之前的颜色）。这两条必须与盒表实测缺省一致，门禁会对不上就红——否则 default 只是文档。",\n'
            '    "状态串 v7：+drag 段（`id:千分比`，与 scroll 完整同构——`:` 分 id 与数、`,` 分段内、重复 id 先到者赢、非整数忽略、越界钳 [0,1000]）。`drag` 是**瞬态**：宿主 pointermove 时反复写同一段、只改数字，抬手时把这段删掉就是「拖动结束」——不另设 dragend 事件，因为「段在不在」本身够表达。存在即覆盖同 id 的 `value`：手指的位置是千分比，刻度值要经 `step` 吸附，拿吸附后的值反推位置会丢手指信息。",\n'
            '    "拖动只走 state、不进 dispatch 动词：`drag` 在布局前由 with_drag 折成刻度值（min/max 反解 → step 吸附 → 钳位），绘制层照旧只读 `frac`。库**不收绝对坐标**——坐标要几何才折得出值，而几何在布局之后、状态解析在布局之前；几何归宿主、语义归库（E80）。吸附后的 `frac` 与输入比例**允许不相等**，那个差就是 step 的可见证据（E81）。"\n'
            '  ],')
s = rep(s, old_tail, new_tail, "dispatchRules.tail")

# inputRules 追加一条
old_i = '    "secure 只改显示文本（按码点掩成 •），不改状态串里的明文，也不改几何",'
new_i = ('    "secure 只改显示文本（按码点掩成 •），不改状态串里的明文，也不改几何",\n'
         '    "input 与 dispatch 同一条注入链：先 with_values（value 段），再 with_drag（drag 段覆盖同 id 的 value），最后才布局——顺序反了会让拖动在输入路径上失效",')
s = rep(s, old_i, new_i, "inputRules.drag")

wr(p, s)
print("api-contract ok")

# 3 schema：Slider.step 补 default 1
p = os.path.join(ROOT, "schema", "lumen-schema.json")
s = rd(p)
old = '''          "name": "step",
          "kind": "KInt",
          "lo": 1,
          "hi": 100
        },'''
new = '''          "name": "step",
          "kind": "KInt",
          "lo": 1,
          "hi": 100,
          "default": 1
        },'''
s = rep(s, old, new, "step.default")
wr(p, s)
print("schema ok")

# 4 JSON 合法性
for f in ("api-contract.json", "lumen-schema.json"):
    json.load(io.open(os.path.join(ROOT, "schema", f), encoding="utf-8"))
print("json ok")
