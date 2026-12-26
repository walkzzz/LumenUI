# -*- coding: utf-8 -*-
import io
PATH = r"D:\forMoonbit365\LumenUI\设计概要.md"
with io.open(PATH, "r", encoding="utf-8", newline="") as f:
    raw = f.read()
crlf = "\r\n" in raw
t = raw.replace("\r\n", "\n")
reps = [
    ("台账 **110 条 / 105 闭 / 5 开**，5 条 open 分别是：", "台账 **111 条 / 105 闭 / 6 开**，6 条 open 分别是："),
    ("21 条历史记录无 `found_phase`；**另 1 条已拍板不动**",
     "21 条历史记录无 `found_phase`、**本文件自己记下的 D76**（`found_phase` 错标，待下一轮回填后重算 `H`）；**另有 1 条已拍板不动**"),
    ("回填后 `e` 应为 0，`H` 应回到 **≈0.3622**。",
     "回填后 `e` 应为 0，`H` 应回到 **≈0.3622**。本轮已把这条作为 **open** 记入台账（111 条 / 105 闭 / 6 开），不是记在文档里就算完。"),
]
for old, new in reps:
    if t.count(old) != 1:
        raise SystemExit("命中 %d 次：%s" % (t.count(old), old[:30]))
    t = t.replace(old, new, 1)
if crlf:
    t = t.replace("\n", "\r\n")
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(t)
print("ok")
