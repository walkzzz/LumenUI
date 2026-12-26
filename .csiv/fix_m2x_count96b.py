# -*- coding: utf-8 -*-
import io

P = r'D:\forMoonbit365\LumenUI\tools\check_api.mjs'
s = io.open(P, encoding='utf-8').read()
subs = [
    ("bads.length === 0 && total === 96", "bads.length === 0 && total === nativeBoxes"),
    ("11 屏 0 拒绝、96 盒、全部 en=true", "11 屏 0 拒绝、盒数与 native 一致、全部 en=true"),
    ("11 屏仍 0 拒绝、96 盒、全部 on=false", "11 屏仍 0 拒绝、盒数与 native 一致、全部 on=false"),
    ("11 屏 0 拒绝、96 盒、无一个 en=false", "11 屏 0 拒绝、盒数与 native 一致、无一个 en=false"),
    ("真语料 96 盒 frac 全 0", "真语料盒数与 native 一致、frac 全 0"),
]
for a, b in subs:
    print('%-56s x%d' % (a, s.count(a)))
    s = s.replace(a, b)
io.open(P, 'w', encoding='utf-8', newline='\n').write(s)
print('剩余 96:', s.count('=== 96'))
