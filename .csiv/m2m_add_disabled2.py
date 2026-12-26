# -*- coding: utf-8 -*-
"""M2-M：单行 UiState 字面量补 disabled（形如 `{ hidden: st.hidden, ..., checked: st.checked, unknown: st.unknown }`）。"""
import io
import os
import re

LM = r"D:\forMoonbit365\LumenUI\probe\lumen-moon"

files = []
for root, dirs, fs in os.walk(LM):
    if ".mooncakes" in root or "_build" in root:
        continue
    for f in fs:
        if f.endswith(".mbt"):
            files.append(os.path.join(root, f))

total = 0
for p in files:
    src = io.open(p, encoding="utf-8").read()
    lines = src.split("\n")
    changed = 0
    for idx, ln in enumerate(lines):
        if "checked:" not in ln or "unknown:" not in ln or "disabled:" in ln:
            continue
        if not ln.strip().endswith("}"):
            continue
        if "st.hidden" in ln:
            dis = "st.disabled"
        else:
            dis = "[]"
        new = ln.replace("unknown:", f"disabled: {dis}, unknown:", 1)
        if new != ln:
            lines[idx] = new
            changed += 1
    if changed:
        io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
        print(f"{os.path.relpath(p, LM)}: 单行补 {changed} 处")
        total += changed
print("共补", total, "处")
