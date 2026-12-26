# -*- coding: utf-8 -*-
"""M2-X：把 check_api 里 8 处「钉死 96 盒」改成「== native 落盘总数」（E91 的正解）。

为什么：M2-W 立 E94 之前，E91 已经说过「判据不许钉全局计数」。本段一加合成盒，
盒数 96→97，于是 8 条与本段无关的断言（18e/19e/20f/21e/22d/23g/24g）同时红，
而它们**没有一条**在问「盒子总数」——它们在问「语料有没有被污染」。
按 E91 的修法：把常数换成从 native 落盘累加出来的 `nativeBoxes`（独立来源，
不是自证），语义条件一个字不动。
"""
import io
import re

P = r'D:\forMoonbit365\LumenUI\tools\check_api.mjs'
s = io.open(P, encoding='utf-8').read()

# 1) 在第 4 段循环里累加一个来自 native 落盘的独立总数
anchor = "let boxesTotal = 0;\n"
assert anchor in s
s = s.replace(anchor, "let boxesTotal = 0;\nlet nativeBoxes = 0;  // M2-X：来自 layout_*.json 的独立总数，给下面各段当基准\n", 1)
anchor2 = "  boxesTotal += got.length;\n"
assert anchor2 in s
s = s.replace(anchor2, "  boxesTotal += got.length;\n  nativeBoxes += native.boxes.length;\n", 1)

# 2) 7 处 `=== 96` 换成 `=== nativeBoxes`
pairs = [
    ("cBad === 0 && cBoxes === 96 && cDis.length === 0",
     "cBad === 0 && cBoxes === nativeBoxes && cDis.length === 0"),
    ("kBad === 0 && kBoxes === 96 && kOn.length === 0",
     "kBad === 0 && kBoxes === nativeBoxes && kOn.length === 0"),
    ("fBad === 0 && fBoxes === 96 && fOn.length === 0",
     "fBad === 0 && fBoxes === nativeBoxes && fOn.length === 0"),
    ("eBad === 0 && eBoxes === 96 && eOff.length === 0 && eDis.length === 0",
     "eBad === 0 && eBoxes === nativeBoxes && eOff.length === 0 && eDis.length === 0"),
    ("total === 96 && bads.length === 0", "total === nativeBoxes && bads.length === 0"),
    ("total === 96 && dirty === 0", "total === nativeBoxes && dirty === 0"),
]
for a, b in pairs:
    n = s.count(a)
    print('%-64s x%d' % (a[:64], n))
    s = s.replace(a, b)

io.open(P, 'w', encoding='utf-8', newline='\n').write(s)
left = [m.start() for m in re.finditer(r'=== 96\b', s)]
print('剩余 `=== 96`:', len(left))
