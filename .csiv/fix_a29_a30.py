# -*- coding: utf-8 -*-
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2m_wbtest.mbt"
s = io.open(P, encoding="utf-8").read()
pairs = [
    (
        '  // 盒表里它自己是 en:false（绘制层要灰化），其余按钮 en:true\n'
        '  assert_eq(count_of(g, "\\"en\\":false"), 1)\n'
        '  assert_eq(count_of(g, "\\"en\\":true"), 2)',
        '  // 盒表里它自己是 en:false（绘制层要灰化）；**en 对每个盒都存在**，\n'
        '  // 所以 en:true 的计数是 root + agree + cancel = 3（不是「按钮数 - 1」，这里踩过一次）\n'
        '  assert_eq(count_of(g, "\\"en\\":false"), 1)\n'
        '  assert_eq(count_of(g, "\\"en\\":true"), 3)',
    ),
    (
        '  assert_eq(count_of(d, "\\"en\\":false"), 0)\n'
        '  assert_eq(count_of(d, "\\"en\\":true"), 2)',
        '  // en 对每个盒都存在：root + agree + submit = 3 个 true，没有 false\n'
        '  assert_eq(count_of(d, "\\"en\\":false"), 0)\n'
        '  assert_eq(count_of(d, "\\"en\\":true"), 3)',
    ),
]
for a, b in pairs:
    if a in s:
        s = s.replace(a, b, 1)
        print("OK")
    else:
        print("MISS", a[:40])
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
