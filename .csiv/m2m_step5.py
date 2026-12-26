# -*- coding: utf-8 -*-
"""M2-M：mark_view 调用点补第四参。"""
import io
import os
import re

LM = r"D:\forMoonbit365\LumenUI\probe\lumen-moon"
pats = [
    (r"(st0\.checked)\)", r"\1, st0.disabled)"),
    (r"(next\.checked)\)", r"\1, next.disabled)"),
    (r"(?<![a-z0-9_])(st\.checked)\)", r"\1, st.disabled)"),
]
total = 0
for root, dirs, fs in os.walk(LM):
    if "_build" in root or "mooncakes" in root:
        continue
    for f in fs:
        if not f.endswith(".mbt"):
            continue
        p = os.path.join(root, f)
        s = io.open(p, encoding="utf-8").read()
        o = s
        for a, b in pats:
            s = re.sub(a, b, s)
        if s != o:
            io.open(p, "w", encoding="utf-8", newline="\n").write(s)
            n = len(re.findall(r"\.disabled\)", s)) - len(re.findall(r"\.disabled\)", o))
            print(os.path.relpath(p, LM), "补", n)
            total += n
print("共", total)
