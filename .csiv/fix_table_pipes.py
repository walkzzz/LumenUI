# -*- coding: utf-8 -*-
"""给两条漏了结尾竖线的表格行补上 `|`。"""
import io

PATH = r"D:\forMoonbit365\LumenUI\设计概要.md"
with io.open(PATH, "r", encoding="utf-8", newline="") as f:
    raw = f.read()
crlf = "\r\n" in raw
t = raw.replace("\r\n", "\n")
lines = t.split("\n")

fixed = []
for i, l in enumerate(lines):
    if not l.startswith("|"):
        continue
    if l.rstrip().endswith("|"):
        continue
    # 只有表格行（同一块里上一行也是 |）才补
    if i > 0 and lines[i - 1].startswith("|"):
        lines[i] = l.rstrip() + " |"
        fixed.append(i + 1)

t = "\n".join(lines)
if crlf:
    t = t.replace("\n", "\r\n")
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(t)
print("补齐行：", fixed)
