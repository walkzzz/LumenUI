# -*- coding: utf-8 -*-
"""给所有盒复制点的 mask 之后补 elev（幂等，按实际行尾与缩进）。"""
import io
import os
import re

root = r'D:\forMoonbit365\LumenUI\probe\lumen-moon'
pat = re.compile(r'( *)mask: b\.mask,(\r?\n)(?!)')
total = 0
for dirpath, _, files in os.walk(root):
    if '_build' in dirpath:
        continue
    for f in files:
        if not f.endswith('.mbt'):
            continue
        p = os.path.join(dirpath, f)
        s = io.open(p, encoding='utf-8', newline='').read()

        def sub(m):
            global total
            total += 1
            return m.group(1) + 'mask: b.mask,' + m.group(2) + m.group(1) + 'elev: b.elev,' + m.group(2)

        s2 = re.sub(r'( *)mask: b\.mask,(\r?\n)', sub, s)
        if s2 != s:
            io.open(p, 'w', encoding='utf-8', newline='').write(s2)
            print('patched', p)
print('total', total)
