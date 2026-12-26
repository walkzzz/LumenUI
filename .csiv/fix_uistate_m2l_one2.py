# -*- coding: utf-8 -*-
"""M2-L 补充 2：单行 `: UiState = { ... }` 一律在行尾 `}` 前插入两个新字段（不论 value 是什么表达式）。"""
import io
import os

LM = r"D:\forMoonbit365\LumenUI\probe\lumen-moon"

FILES = []
for root, dirs, files in os.walk(LM):
    if ".mooncakes" in root or "_build" in root:
        continue
    for f in files:
        if f.endswith(".mbt"):
            FILES.append(os.path.join(root, f))

total = 0
for p in FILES:
    src = io.open(p, encoding="utf-8").read()
    lines = src.split("\n")
    changed = 0
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if ": UiState =" not in ln or "checked:" in ln or "value:" not in ln:
            continue
        if not s.endswith("}"):
            continue
        # 只处理单行形式：`=` 之后 `{` 与行尾 `}` 在同一行
        head, sep, tail = ln.rpartition("}")
        if not sep:
            continue
        stripped_tail = tail.strip()
        if stripped_tail not in ("", ","):
            continue
        lines[idx] = head + ", checked: [], unknown: [] }" + stripped_tail
        changed += 1
    if changed:
        io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
        print(f"{os.path.relpath(p, LM)}: 补 {changed} 处")
        total += changed
print(f"共补 {total} 处")
