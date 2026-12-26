# -*- coding: utf-8 -*-
import io
p = r"D:\forMoonbit365\LumenUI\.csiv\mut_m2n.py"
s = io.open(p, encoding="utf-8").read()
old = '''     "paint", "canvas 侧仍写死 0.4"),'''
new = '''     "api", "canvas 侧仍写死 0.4（22g 源码审计抓）"),'''
assert old in s
io.open(p, "w", encoding="utf-8", newline="\n").write(s.replace(old, new, 1))
print("MUT-7 检验器 -> api(22g)")
