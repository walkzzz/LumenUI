# -*- coding: utf-8 -*-
"""恢复 MUT-3 残留变异：init_disabled 里的 `if false {` → `if off {`。

锚点带上上文的 `off = ...` 与 `}`，确保只命中 init_disabled 里那一处
（别处的 `if false` 不许碰）。
"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\event.mbt"
s = io.open(P, encoding="utf-8").read()
old = '      off = !bool_field(n.fields, "enabled", true)\n    }\n    if false {\n      out.push(n.id)\n    }'
new = '      off = !bool_field(n.fields, "enabled", true)\n    }\n    if off {\n      out.push(n.id)\n    }'
if old in s:
    io.open(P, "w", encoding="utf-8", newline="\n").write(s.replace(old, new, 1))
    print("已恢复 init_disabled 的 if off")
elif new in s:
    print("源码已是正常态")
else:
    print("!! 未找到锚点，需人工看")
