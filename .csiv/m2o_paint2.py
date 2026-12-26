# -*- coding: utf-8 -*-
"""修 pill 侧锚点（实际是 `if k == "Badge":` 换行写法）。"""
import io

Q = r"D:\forMoonbit365\LumenUI\tools\paint_layout.py"
t = io.open(Q, encoding="utf-8").read()

OLD_B = '''    if k == "Badge":
        rounded(d, r, 9 * SCALE, fill=(239, 68, 68))'''
NEW_B = '''    if k == "Badge":
        # M2-O：底色来自盒里的 `tone`（原来写死 #ef4444，`tone: Warning` 毫无反应）。
        rounded(d, r, 9 * SCALE, fill=TONE.get(b.get("tone") or "", TONE["danger"]))'''
assert OLD_B in t
t = t.replace(OLD_B, NEW_B)

idx = t.find('"ProgressBar"')
seg = t[idx:idx + 700]
print("ProgressBar 段：")
print(seg)
io.open(Q, "w", encoding="utf-8", newline="\n").write(t)
print("\npillow Badge 已改")
