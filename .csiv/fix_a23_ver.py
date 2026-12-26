# -*- coding: utf-8 -*-
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2k_wbtest.mbt"
s = io.open(P, encoding="utf-8").read()
old = 'lumen_version() == "1.14.0"'
new = 'lumen_version() == "1.15.0"'
assert old in s
io.open(P, "w", encoding="utf-8", newline="\n").write(s.replace(old, new, 1))
print("ok")
