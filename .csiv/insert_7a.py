# -*- coding: utf-8 -*-
"""把 §7A 逐版本设计过程插到 §8 缺陷账之前（幂等：已存在则拒绝执行）。"""
import io
import os

ROOT = r"D:\forMoonbit365\LumenUI"
PATH = os.path.join(ROOT, "设计概要.md")

with io.open(PATH, "r", encoding="utf-8", newline="") as f:
    raw = f.read()
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")

if "## 7A. 逐版本设计过程" in text:
    raise SystemExit("已存在 §7A，拒绝重复插入")

p1 = io.open(os.path.join(ROOT, ".csiv", "_sec7a_part1.md"), "r", encoding="utf-8").read().replace("\r\n", "\n").rstrip("\n")
p2 = io.open(os.path.join(ROOT, ".csiv", "_sec7a_part2.md"), "r", encoding="utf-8").read().replace("\r\n", "\n").rstrip("\n")

anchor = "\n## 8. 缺陷账"
if text.count(anchor) != 1:
    raise SystemExit("锚点不唯一：%d" % text.count(anchor))

block = "\n" + p1 + "\n\n" + p2 + "\n\n---\n"
text = text.replace(anchor, block + anchor, 1)

if crlf:
    text = text.replace("\n", "\r\n")
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

print("ok crlf=%s lines=%d" % (crlf, text.count("\n")))
