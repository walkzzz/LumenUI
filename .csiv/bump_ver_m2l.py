# -*- coding: utf-8 -*-
import io

for p in [
    r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\api.mbt",
]:
    s = io.open(p, encoding="utf-8").read()
    n = s.count('1.13.0')
    s = s.replace('1.13.0', '1.14.0')
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print(p, "替换", n, "处")
