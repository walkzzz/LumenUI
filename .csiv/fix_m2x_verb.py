# -*- coding: utf-8 -*-
import io

BASE = r'D:\forMoonbit365\LumenUI\probe\lumen-moon'
for p in ['corpus.mbt', 'm2x_wbtest.mbt', 'cmd/api/m2x_wbtest.mbt']:
    full = BASE + '\\' + p.replace('/', '\\')
    s = io.open(full, encoding='utf-8').read()
    n = s.count('hide(d)') + s.count('hide(confirm)')
    s = s.replace('hide(confirm)', 'hide:confirm').replace('hide(d)', 'hide:d')
    io.open(full, 'w', encoding='utf-8', newline='\n').write(s)
    print(p, 'replaced', n)
