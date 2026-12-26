# -*- coding: utf-8 -*-
"""修 m2q_step1 的重复 drag 字段（两条替换规则叠加导致）。"""
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "probe", "lumen-moon")

pat = re.compile(r"drag: ([^,\n}]+),\s*drag: \1(?=\s*[,}])")

for sub in ("", "cmd/api", "cmd/web"):
    d = os.path.join(LIB, *sub.split("/")) if sub else LIB
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".mbt"):
            continue
        p = os.path.join(d, fn)
        with io.open(p, encoding="utf-8") as f:
            s = f.read()
        n = len(pat.findall(s))
        if n:
            s2 = pat.sub(lambda m: "drag: " + m.group(1), s)
            with io.open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(s2)
            print("fixed", n, os.path.relpath(p, LIB))
