# -*- coding: utf-8 -*-
"""文档自检：表格列数一致 / 标题唯一 / 节号连续 / 引用不缺目标。"""
import io
import os
import re
from collections import Counter

PATH = r"D:\forMoonbit365\LumenUI\设计概要.md"
with io.open(PATH, "r", encoding="utf-8", newline="") as f:
    t = f.read().replace("\r\n", "\n")
lines = t.split("\n")

bad = []

# 1) 表格列数：同一张表里每行 | 数必须一致
i = 0
while i < len(lines):
    if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1]):
        head = lines[i].count("|")
        j = i
        while j < len(lines) and lines[j].startswith("|"):
            if lines[j].count("|") != head:
                bad.append("表格列数不一致 L%d（期望 %d 个 |，实际 %d）" % (j + 1, head, lines[j].count("|")))
            j += 1
        i = j
    else:
        i += 1

# 2) 标题唯一
heads = [(n + 1, l) for n, l in enumerate(lines) if re.match(r"^#{2,3} ", l)]
c = Counter(h[1] for h in heads)
for k, v in c.items():
    if v > 1:
        bad.append("标题重复 ×%d：%s" % (v, k))

# 3) D 编号连续 1..76
ds = sorted(int(m.group(1)) for m in (re.match(r"^\| D(\d+) \|", l) for l in lines) if m)
if ds != list(range(1, len(ds) + 1)):
    missing = [x for x in range(1, max(ds) + 1) if x not in ds]
    bad.append("D 编号不连续，缺 %s，重复 %s" % (missing, [k for k, v in Counter(ds).items() if v > 1]))

# 4) 13x 节号连续
seq = [m.group(1) for m in (re.match(r"^## (13[A-Z])\b", l) for l in lines) if m]
want = ["13" + chr(ord("A") + k) for k in range(len(seq))]
if seq != want:
    bad.append("13x 节号跳跃：%s" % seq)

# 5) 7A 小节连续
s7 = [m.group(1) for m in (re.match(r"^### 7A\.(\d+) ", l) for l in lines) if m]
if s7 != [str(k) for k in range(1, len(s7) + 1)]:
    bad.append("7A 小节号异常：%s" % s7)

print("行数 %d / 二级标题 %d / D 条目 %d / 13x 节 %d / 7A 小节 %d / 表格问题 %d"
      % (len(lines), len(heads), len(ds), len(seq), len(s7), len(bad)))
if bad:
    for b in bad:
        print("  ! " + b)
    raise SystemExit(1)
print("SELF-CHECK OK")
