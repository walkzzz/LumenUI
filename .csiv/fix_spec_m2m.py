# -*- coding: utf-8 -*-
"""M2-M 规格卡：把 disabled 的生效范围扩到 Button/Checkbox/Switch，并补 schema 变更说明。"""
import io

p = r"D:\forMoonbit365\LumenUI\docs\规格卡-M2-M-onchange-enabled.md"
s = io.open(p, encoding="utf-8").read()

pairs = [
    ("- `init_disabled(nodes)`：`Button` 读 `enabled`，写 `false` 就把 id 收进集合；其余组件不看（目前只有 `Button` 支持禁用）。",
     "- `init_disabled(nodes)`：`Button` / `Checkbox` / `Switch` 读 `enabled`，写 `false` 就把 id 收进集合；其余组件不看（只这三种支持禁用）。\n"
     "- **schema 同步**：`Checkbox` / `Switch` 目前没有 `enabled` 字段（写上去会被 E1a 整行拒），本段给它们补上——"
     "`Checkbox {checked, enabled, label, on_change}`、`Switch {enabled, label, on, on_change}`，"
     "走 `tools/gen_schema.py` 重生成，`fieldsTotal` 346 → 348。"),

    ("- `mark_enabled(boxes, disabled)`：只对 `Button` 生效，`en = !(id ∈ disabled)`；其余组件恒 `true`（口径不变：`en==true` 不代表这个组件支持禁用，先看 `kind`）。",
     "- `mark_enabled(boxes, disabled)`：只对 `Button` / `Checkbox` / `Switch` 生效，`en = !(id ∈ disabled)`；"
     "其余组件恒 `true`（口径不变：`en==true` 不代表这个组件支持禁用，先看 `kind`）。\n"
     "- 为什么扩到 `Checkbox`/`Switch`：本段必须能测「禁用的开关点了不翻」（S27g），否则 `blocker → toggle` "
     "这个顺序在开关上没有判据守；而「不同意条款时复选框不可改」是真实需求，不是为测试造的字段。"),

    ("- `target` 必须是真实存在的 `Button`，否则整步走不通（与 `show`/`check` 同纪律）。",
     "- `target` 必须是真实存在的 `Button` / `Checkbox` / `Switch`，否则整步走不通（与 `show`/`check` 同纪律）。"),

    ("### 7.4 `disable` 只认 Button\n\n`mark_enabled` 只对 `Button` 生效，其余组件恒 `true`。`disabled` 段里写了非 `Button` 的 id 也不会报错（库不替宿主判断），但那个 id 没有任何效果——与 `checked` 段里写 `Text` 的 id 同型。",
     "### 7.4 `disable` 只认三种组件\n\n`mark_enabled` 只对 `Button` / `Checkbox` / `Switch` 生效，其余组件恒 `true`。"
     "`disabled` 段里写了别的 kind 的 id 也不会报错（库不替宿主判断），但那个 id 没有任何效果——与 `checked` 段里写 `Text` 的 id 同型。\n\n"
     "`Slider` / `Tabs` / `TextField` 没有 `enabled` 字段，也不在本段范围。"),

    ("| S27c | `disable` / `enable` 幂等；`target` 不存在或非 `Button` 走不通 | 动词不认识 → 整串不执行 |",
     "| S27c | `disable` / `enable` 幂等；`target` 不存在或非三种组件走不通 | 动词不认识 → 整串不执行 |"),

    ("| MUT-6 `disable` 动词不校验 `kind` | S27c（对 `Text` 用 `disable` 应失败） |",
     "| MUT-6 `disable` 动词不校验 `kind` | S27c（对 `Text` 用 `disable` 应失败） |\n"
     "| MUT-7 schema 没给 Checkbox/Switch 补 `enabled` | 语料写入 `enabled:false` 被 E1a 整行拒，S27g 的盒子里根本没有那个开关 |"),
]

for old, new in pairs:
    if old in s:
        s = s.replace(old, new)
        print("OK  ", old[:36].replace("\n", " "))
    else:
        print("MISS", old[:36].replace("\n", " "))

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
