# -*- coding: utf-8 -*-
"""M2-S：第 27 段的 helper 与既有段重名（`tSrc` 等已被前面的段用过），
只在本段区间内改名，不碰别的段。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.path.join(ROOT, "tools", "check_api.mjs")

s = io.open(API, encoding="utf-8").read()
start = s.index("// ===== 第 27 段：M2-S")
end = s.index("console.log(fail === 0 ? 'RESULT OK'", start)
seg = s[start:end]
before = seg
for a, b in (("tSrc", "s27Src"), ("tObj", "s27Obj"), ("tDiff", "s27Diff")):
    seg = seg.replace(a + "(", b + "(").replace(a + " =", b + " =").replace(a + ",", b + ",")
s = s[:start] + seg + s[end:]
io.open(API, "w", encoding="utf-8", newline="\n").write(s)
print("renamed:", before.count("tSrc"), "->", seg.count("s27Src"))
