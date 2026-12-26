# -*- coding: utf-8 -*-
"""把 dis1r 提到块外（18d 还在用它），并给 18d 加空保护。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()

pairs = [
    (
        "  const subB = dis1.boxes.find((b) => b.id === 'sub');\n"
        "  // 门禁自守",
        "  const subB = dis1.boxes.find((b) => b.id === 'sub');\n"
        "  let dis1r = null;\n"
        "  // 门禁自守",
    ),
    ("    const dis1r = JSON.parse(lumen_dispatch(", "    dis1r = JSON.parse(lumen_dispatch("),
    (
        "   dis1r.boxes.every((b) => b.en === true || b.id === 'sub') &&\n"
        "   dis1r.boxes.find((b) => b.id === 'sub').en === false)",
        "   dis1r !== null && dis1r.boxes.every((b) => b.en === true || b.id === 'sub') &&\n"
        "   (dis1r.boxes.find((b) => b.id === 'sub') || { en: null }).en === false)",
    ),
    (
        "    : bad(`18d en 口径不一致：${JSON.stringify(dis1r.boxes.map((b) => [b.id, b.en])).slice(0, 300)}`);",
        "    : bad(`18d en 口径不一致：${JSON.stringify(dis1r ? dis1r.boxes.map((b) => [b.id, b.en]) : 'dis1r=null').slice(0, 300)}`);",
    ),
]
for a, b in pairs:
    if a in s:
        s = s.replace(a, b, 1)
        print("OK", b.strip()[:60])
    else:
        print("MISS", a.strip()[:60])
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
