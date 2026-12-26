# -*- coding: utf-8 -*-
"""把 .csiv/sec33_m2y.js 插进 check_api.mjs（32n 之后、RESULT 之前）。幂等。"""
import io
import os

root = r'D:\forMoonbit365\LumenUI'
target = os.path.join(root, 'tools', 'check_api.mjs')
sec = io.open(os.path.join(root, '.csiv', 'sec33_m2y.js'), encoding='utf-8').read()

s = io.open(target, encoding='utf-8', newline='').read()
assert '33a elev 是第 29 字段' not in s, '已经插过了'

anchor = "console.log(fail === 0 ? 'RESULT OK'"
i = s.index(anchor)
s = s[:i] + sec + '\n' + s[i:]
io.open(target, 'w', encoding='utf-8', newline='').write(s)
print('inserted, len', len(s))
