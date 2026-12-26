# -*- coding: utf-8 -*-
"""M2-P 第 2 步：修 4 条被「盒尾追加字段」打掉的旧断言。

这是口径变更连带红，不是先红失败——与 M2-N 加 prog 时同一处置：
把盒尾切片从 `"prog":0}` 改成 `"prog":0,"frac":0}`。
"""
import io

D = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api"

# m2n A35 + 语料零污染
p = D + r"\m2n_wbtest.mbt"
s = io.open(p, encoding="utf-8").read()
n = s.count('"\\"prog\\":0}"')
s = s.replace('"\\"prog\\":0}"', '"\\"prog\\":0,\\"frac\\":0}"')
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print(f"m2n A35 修 {n} 处")

# m2l A25
p = D + r"\m2l_wbtest.mbt"
s = io.open(p, encoding="utf-8").read()
n = s.count('"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":true,\\"prog\\":0}"')
s = s.replace('"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":true,\\"prog\\":0}"',
              '"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":true,\\"prog\\":0,\\"frac\\":0}"')
s = s.replace('"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":false,\\"prog\\":0}"',
              '"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":false,\\"prog\\":0,\\"frac\\":0}"')
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("m2l A25 修 2 处")

# m2k A23/A24：看原文再改
p = D + r"\m2k_wbtest.mbt"
s = io.open(p, encoding="utf-8").read()
print("m2k 里含 prog 的行：")
for i, line in enumerate(s.splitlines(), 1):
    if "prog" in line:
        print(f"  {i}: {line.strip()}")
