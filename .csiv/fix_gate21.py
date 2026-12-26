# -*- coding: utf-8 -*-
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()
pairs = [
    ("const dOn = disBoxes('')[0].boxes", "const dOn = disBoxes('').boxes"),
    ("const dOff = disBoxes('disabled=b')[0].boxes", "const dOff = disBoxes('disabled=b').boxes"),
]
for a, b in pairs:
    if a in s:
        s = s.replace(a, b, 1)
        print("OK", b)
    else:
        print("MISS", a)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
