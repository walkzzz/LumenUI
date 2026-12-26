# -*- coding: utf-8 -*-
"""M2-M：API_VERSION 1.14.0 → 1.15.0，并改 A23 的版本断言。"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\api.mbt"
s = io.open(P, encoding="utf-8").read()
assert 'const API_VERSION : String = "1.14.0"' in s
s = s.replace('const API_VERSION : String = "1.14.0"', 'const API_VERSION : String = "1.15.0"', 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("API_VERSION ok")

Q = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2l_wbtest.mbt"
t = io.open(Q, encoding="utf-8").read()
if "1.14.0" in t:
    t = t.replace("1.14.0", "1.15.0")
    io.open(Q, "w", encoding="utf-8", newline="\n").write(t)
    print("A23 版本断言 → 1.15.0")
