# -*- coding: utf-8 -*-
"""M2-T 版本升到 1.22.0：一处可写来源（API_VERSION）+ 两处旧用例里硬写的版本（E82）。"""
import io

edits = [
    ("probe/lumen-moon/cmd/api/api.mbt", 'const API_VERSION : String = "1.21.0"',
     'const API_VERSION : String = "1.22.0"'),
    ("probe/lumen-moon/cmd/api/m2k_wbtest.mbt", 'assert_true(lumen_version() == "1.21.0")',
     'assert_true(lumen_version() == "1.22.0")'),
    ("probe/lumen-moon/cmd/api/m2l_wbtest.mbt", 'assert_true(lumen_version() == "1.21.0")',
     'assert_true(lumen_version() == "1.22.0")'),
]

for p, old, new in edits:
    s = io.open(p, encoding="utf-8").read()
    n = s.count(old)
    assert n == 1, "%s 命中 %d 次" % (p, n)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s.replace(old, new))
    print(p, "ok", old, "->", new)
