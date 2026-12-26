# -*- coding: utf-8 -*-
"""README 与设计概要里剩余的 M2-L 旧度量数字，统一改成实测值。"""
import io

files = {
    r"D:\forMoonbit365\LumenUI\probe\lumen-moon\README.md": [
        ("- 度量 `p=0.2222` `c=1.0` `d=5.8` `e=0.0` `τ=0.0209` → **`H=0.2181 healthy`**",
         "- 度量 `p=0.2222` `c=0.9825（56/57）` `d=4.91（66 条）` `e=0.0（59/66 可判）` `τ=0.0190（27 样本）` → **`H=0.2281 healthy`**，`loopValue 0.5763`（59 闭 / 34 沉淀）"),
    ],
    r"D:\forMoonbit365\LumenUI\设计概要.md": [
        ("| `d` | 缺陷密度（缺陷/千行） | 5.8 |", "| `d` | 缺陷密度（缺陷/千行） | 4.91（M2-L，66 条） |"),
        ("`τ=0.0209h` 是 agent 连续作业的墙钟间隔", "`τ=0.0190h` 是 agent 连续作业的墙钟间隔"),
    ],
}

for p, pairs in files.items():
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        if old in s:
            s = s.replace(old, new)
            print("OK  ", p.split("\\")[-1], "|", old[:40])
        else:
            print("MISS", p.split("\\")[-1], "|", old[:40])
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
