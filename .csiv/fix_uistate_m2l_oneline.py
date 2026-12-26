# -*- coding: utf-8 -*-
"""M2-L 补充：处理单行写法的 `: UiState = { ... value: [...] }`。"""
import io
import os
import re

LM = r"D:\forMoonbit365\LumenUI\probe\lumen-moon"

FILES = []
for root, dirs, files in os.walk(LM):
    if ".mooncakes" in root or "_build" in root:
        continue
    for f in files:
        if f.endswith(".mbt"):
            FILES.append(os.path.join(root, f))

# 单行：整行里有 `: UiState = {`，且有 `value:`，且行尾是 `}`，且没有 checked
pat = re.compile(r"(:\s*UiState\s*=\s*\{[^\n]*?value:\s*\[[^\]]*\])(\s*\})\s*$")

total = 0
for p in FILES:
    src = io.open(p, encoding="utf-8").read()
    lines = src.split("\n")
    changed = 0
    for idx, ln in enumerate(lines):
        if ": UiState =" not in ln or "checked:" in ln or "value:" not in ln:
            continue
        new = pat.sub(lambda m: m.group(1) + ", checked: [], unknown: []" + m.group(2), ln)
        if new != ln:
            lines[idx] = new
            changed += 1
    if changed:
        io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
        print(f"{os.path.relpath(p, LM)}: 单行补 {changed} 处")
        total += changed
print(f"单行共补 {total} 处")
