# -*- coding: utf-8 -*-
"""补 pill 侧 TONE 表 + ProgressBar 填充吃 tone。"""
import io

Q = r"D:\forMoonbit365\LumenUI\tools\paint_layout.py"
t = io.open(Q, encoding="utf-8").read()

assert "TONE = {" not in t, "TONE 表已存在"

OLD_C = """SCALE = 2  # 2x 超采样，便于看字"""
NEW_C = """SCALE = 2  # 2x 超采样，便于看字

# M2-O：`tone4` 的四个颜色角色。只有 ProgressBar / Badge 用这张表（由用户的 `tone:` 驱动）；
# Button 走 variant 分支（danger 是更深的 DANGER）。危险色取 #ef4444 = Badge 的现状色，
# 这样「引入 tone」不改任何既有像素。
# **这张表必须与 assets/render/lumen_canvas.js 的 TONE 逐值相同**——门禁 23f 会比对两边的字面量。
TONE = {
    "primary": PRIMARY,
    "neutral": (107, 114, 128),
    "warning": (245, 158, 11),
    "danger": (239, 68, 68),
}"""
assert OLD_C in t
t = t.replace(OLD_C, NEW_C)

OLD_P = """        rounded(d, r, h / 2, fill=MUTED)
        pw = round(w * int(b.get("prog") or 0) / 1000)
        if pw > 0:
            rounded(d, (x, y, x + pw, y + h), h / 2, fill=PRIMARY)"""
NEW_P = """        # M2-O：槽恒灰——灰的意思是「未填充」，不是「中性」。`tone: Neutral` 若把整条刷灰，
        # 进度就看不见了。只有填充段吃 tone。
        rounded(d, r, h / 2, fill=MUTED)
        pw = round(w * int(b.get("prog") or 0) / 1000)
        if pw > 0:
            rounded(d, (x, y, x + pw, y + h), h / 2,
                    fill=TONE.get(b.get("tone") or "", TONE["primary"]))"""
assert OLD_P in t
t = t.replace(OLD_P, NEW_P)

io.open(Q, "w", encoding="utf-8", newline="\n").write(t)
print("pillow TONE 表 + ProgressBar 已改")
