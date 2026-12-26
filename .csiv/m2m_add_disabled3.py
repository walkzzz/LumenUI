# -*- coding: utf-8 -*-
"""M2-M：`return (true, { ... })` 与 `encode_state({ ... })` 这类「行尾不是 }」的形式补 disabled。"""
import io
import re

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\event.mbt"
lines = io.open(P, encoding="utf-8").read().split("\n")
changed = 0
for idx, ln in enumerate(lines):
    if "checked:" not in ln or "unknown:" not in ln or "disabled:" in ln:
        continue
    dis = "st.disabled" if "st.hidden" in ln else "[]"
    lines[idx] = ln.replace("unknown:", f"disabled: {dis}, unknown:", 1)
    changed += 1
    print(idx + 1, lines[idx].strip()[:110])
io.open(P, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
print("补", changed)
