# -*- coding: utf-8 -*-
"""m2k 的三处盒尾切片同样补 frac。"""
import io

p = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2k_wbtest.mbt"
s = io.open(p, encoding="utf-8").read()
n = s.count('"\\"prog\\":0}"')
s = s.replace('"\\"prog\\":0}"', '"\\"prog\\":0,\\"frac\\":0}"')
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print(f"m2k 修 {n} 处")
