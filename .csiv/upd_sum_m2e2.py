# -*- coding: utf-8 -*-
"""把 §10 的 cΔ 行与 H 行更新到 M2-E 现状（含「cΔ 也可能结构性不可测」）。"""
import io
import pathlib

p = pathlib.Path(r"D:\forMoonbit365\LumenUI\设计概要.md")
s = io.open(p, encoding="utf-8").read()

old_c = "| `cΔ` | 变更集覆盖率（不是全仓覆盖） | **0.9808**（51/52 行） | 历史：0.2143（测试没跑）→ 0.9048 → 0.7402 → 0.8462 → 1.00（M1-D）→ 0.9675（M2-B）→ 0.9808（M2-C）。"
new_c = ("| `cΔ` | 变更集覆盖率（不是全仓覆盖） | **1.0（10/10 行）** | 历史：0.2143（测试没跑）→ 0.9048 → 0.7402 → 0.8462 → 1.00（M1-D）"
         "→ 0.9675（M2-B）→ 0.9808（M2-C）→ **null（M2-D：只改字符串字面量，无可判定语句）** → 1.0（M2-E：10/10）。")
assert old_c in s
s = s.replace(old_c, new_c, 1)

old_h = ("| `H` | 控制健康度 | **null** | 缺 `e`（逃逸率：台账 36 条里 `found_phase` 可判的只有本轮 5 条，"
         "覆盖率 13.9% < 80% 门槛，只给 `ePartial`）")
new_h = ("| `H` | 控制健康度 | **null** | 缺 `e`（逃逸率：台账 44 条里 `found_phase` 可判的只有最近两段的 8 条，"
         "覆盖率 18.2% < 80% 门槛，只给 `ePartial`）")
assert old_h in s
s = s.replace(old_h, new_h, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("c/H rows updated")
