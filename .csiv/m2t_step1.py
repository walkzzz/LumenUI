# -*- coding: utf-8 -*-
"""M2-T：给 5 处「复制已有盒」的字面量补 fit/radius（新增字段会让所有构造点编译失败）。
replace 前先数命中次数，避免「以为补了其实一处没命中」。"""
import io
import re

jobs = [
    ("probe/lumen-moon/layout.mbt",
     re.compile(r"(\n(\s+)src: b\.src,\n\2size: b\.size,)"),
     lambda m: m.group(1).replace(
         m.group(2) + "src: b.src,\n",
         m.group(2) + "src: b.src,\n" + m.group(2) + "fit: b.fit,\n" + m.group(2) + "radius: b.radius,\n")),
    ("probe/lumen-moon/scroll.mbt",
     re.compile(r"(\n(\s+)src: b\.src,\n\2size: b\.size,)"),
     lambda m: m.group(1).replace(
         m.group(2) + "src: b.src,\n",
         m.group(2) + "src: b.src,\n" + m.group(2) + "fit: b.fit,\n" + m.group(2) + "radius: b.radius,\n")),
]

for path, pat, fn in jobs:
    s = io.open(path, encoding="utf-8").read()
    n = len(pat.findall(s))
    s2 = pat.sub(fn, s)
    io.open(path, "w", encoding="utf-8", newline="\n").write(s2)
    print(path, "命中", n, "处")
