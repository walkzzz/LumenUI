# -*- coding: utf-8 -*-
"""M2-M：契约升 1.15.0——disabled 段 + on_change + enable/disable 动词。"""
import io
import json

P = r"D:\forMoonbit365\LumenUI\schema\api-contract.json"
d = json.loads(io.open(P, encoding="utf-8").read())

d["apiVersion"] = "1.15.0"
d["note"] = (
    "1.15.0（M2-M）：状态串升 v6——加 `disabled` 段（列出来的就是禁用的，与 `hidden` 同构的集合语义），"
    "段序 hidden→selected→checked→disabled→scroll→value，未知段仍接末尾。"
    "`boxes[].en` 从此由 state 决定：`mark_enabled` 覆盖声明侧 `enabled_of`，`enabled_of` 只服务 `init_disabled`。"
    "**危险的默认**：`disabled` 段缺失 = 没有任何人被禁用 = 全可用；宿主必须把 render 回的 state 原样递回，"
    "否则声明 `enabled: false` 不生效（A31 把这个事实显式钉在门禁里）。"
    "新增两个动词 `disable:target` / `enable:target`（只对 Button/Checkbox/Switch 有语义，幂等）。"
    "新增 `on_change` 执行：Checkbox/Switch 翻转后跑自己声明的那条动作，顺序 blocker→toggle→on_change→on_tap，"
    "失败不回滚翻转。schema 侧给 `Checkbox`/`Switch` 补 `enabled` 字段（fieldsTotal 346→348）。"
)

d["renderShape"]["state"] = (
    "string 这一帧使用的紧凑状态串 v6（段序 hidden→selected→checked→disabled→scroll→value，未知段接末尾）。"
    "首帧由声明折出：`visible:false` → hidden、`selected:true` → selected、"
    "`Checkbox.checked`/`Switch.on` → checked、`enabled:false`（Button/Checkbox/Switch）→ disabled。"
    "**宿主必须把这一串原样递回 dispatch/input**：`hidden`/`selected`/`checked`/`disabled` 四段的语义都是"
    "「列出来的就是处于该状态的」，缺段等于「一个都没有」——包括 `disabled` 缺段等于全可用。"
)

d["dispatchShape"]["state"] = (
    "string 紧凑状态串 v6，如 `checked=agree;disabled=submit`。"
    "语义变化（M2-M）：`disabled` 段决定 `boxes[].en`，缺段等于全可用；"
    "`on_change` 执行的副作用也落在这里（例如勾一下同意把 submit 从 disabled 里去掉）。"
    "blocked 时这一串与入参**逐字节相同**。"
)
d["dispatchShape"]["handled"] = (
    "bool 动作是否被真正执行。注意：点中 Checkbox/Switch 会**自动翻转**，"
    "且它自己声明的 `on_change` 会跟着执行；即便没写 on_tap 也算 handled=true。"
)

d["dispatchRules"] += [
    "disabled 段与 en 的真相：`boxes[].en` 由 state 的 `disabled` 集合覆盖，不在集合里的按钮/开关一律 en=true"
    "（**不是**「保持声明值」——否则宿主永远无法把禁用的按钮打开）。声明 `enabled:false` 只是初值，"
    "由 init_disabled 折进 disabled 段。代价：宿主不递回 state 时禁用失效（这是契约要求的代价，A31 显式断言）",
    "on_change 执行顺序：blocker → toggle → on_change → on_tap。on_change 看到的是**翻转之后**的状态；"
    "失败不回滚翻转（翻转是控件语义，on_change 是附加副作用）；宿主写错 id 时点击仍 handled=true、state 如实反映翻转",
    "disable/enable 动词：只对 Button/Checkbox/Switch 有语义，对其它 kind 或不存在 id 一律 handled=false 且 state 不变；"
    "幂等（disable 已禁用的仍 handled=true 且 state 不变）",
    "disabled 段集合语义：与 hidden 同构——列出来的是禁用的、重复 id 只收一次、空集合不写段；"
    "非 Button/Checkbox/Switch 的 id 出现在集合里当没看见（en 恒 true）",
]

io.open(P, "w", encoding="utf-8", newline="\n").write(
    json.dumps(d, ensure_ascii=False, indent=2) + "\n"
)
print("apiVersion", d["apiVersion"], "rules", len(d["dispatchRules"]))
