# -*- coding: utf-8 -*-
"""M2-O 第 2 步：两侧绘制按 tone 上色（ProgressBar 填充 / Badge 底色）。

一张表服务两个 tone4 组件，danger 取现状 Badge 的 #ef4444，
这样「引入 tone」不改变任何一屏的既有颜色（Badge 缺省仍是这个红）。
Button 的 danger 仍是 #dc2626，走自己的 variant 分支，不进这张表。
"""
import io

# ---------- canvas ----------
P = r"D:\forMoonbit365\LumenUI\assets\render\lumen_canvas.js"
s = io.open(P, encoding="utf-8").read()

OLD_CONST = """        WHITE = '#ffffff', SEL = '#4f46e5',"""
NEW_CONST = """        WHITE = '#ffffff', SEL = '#4f46e5',
        // M2-O：`tone4` 的四个颜色角色。**只有 ProgressBar / Badge 用这张表**——
        // 它们由用户的 `tone:` 驱动。Button 走的仍是 variant 分支里的颜色
        // （它的 danger 是更深的 #dc2626，大面积填充用）。
        // danger 取 #ef4444 是为了「引入 tone」不改任何既有像素：Badge 缺省就是这个红。
        TONE = { primary: PRIMARY, neutral: '#6b7280', warning: '#f59e0b', danger: '#ef4444' },"""
assert OLD_CONST in s
s = s.replace(OLD_CONST, NEW_CONST)

OLD_BADGE = """      case 'Badge':
        rr(ctx, x, y, w, h, 9 * S, '#ef4444'); return;"""
NEW_BADGE = """      case 'Badge':
        // M2-O：底色来自盒里的 `tone`（原来是写死 #ef4444，`tone: Warning` 毫无反应）。
        rr(ctx, x, y, w, h, 9 * S, TONE[b.tone] || TONE.danger); return;"""
assert OLD_BADGE in s
s = s.replace(OLD_BADGE, NEW_BADGE)

OLD_PROG = """        rr(ctx, x, y, w, h, h / 2, MUTED);
        const pw = Math.round(w * (b.prog || 0) / 1000);
        if (pw > 0) rr(ctx, x, y, pw, h, h / 2, PRIMARY);"""
NEW_PROG = """        // 槽恒灰：灰的意思是「未填充」，不是「中性」——`tone: Neutral` 若把整条刷灰，
        // 进度就看不见了。只有填充段吃 tone。
        rr(ctx, x, y, w, h, h / 2, MUTED);
        const pw = Math.round(w * (b.prog || 0) / 1000);
        if (pw > 0) rr(ctx, x, y, pw, h, h / 2, TONE[b.tone] || TONE.primary);"""
assert OLD_PROG in s
s = s.replace(OLD_PROG, NEW_PROG)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("canvas 已改")

# ---------- pillow ----------
Q = r"D:\forMoonbit365\LumenUI\tools\paint_layout.py"
t = io.open(Q, encoding="utf-8").read()

OLD_C = """SCALE = 2  # 2x 超采样，便于看字"""
NEW_C = """SCALE = 2  # 2x 超采样，便于看字

# M2-O：`tone4` 的四个颜色角色。只有 ProgressBar / Badge 用这张表（由用户的 `tone:` 驱动）；
# Button 走 variant 分支（danger 是更深的 DANGER）。危险色取 #ef4444 = Badge 的现状色，
# 这样「引入 tone」不改任何既有像素。两侧（canvas / Pillow）这张表必须逐值相同。
TONE = {
    "primary": PRIMARY,
    "neutral": (107, 114, 128),
    "warning": (245, 158, 11),
    "danger": (239, 68, 68),
}"""
assert OLD_C in t
t = t.replace(OLD_C, NEW_C)

OLD_B = '''    if k == "Badge": rounded(d, r, 9 * SCALE, fill=(239, 68, 68))'''
if OLD_B not in t:
    # 可能是多行写法，打印上下文以便修
    idx = t.find('"Badge"')
    print("Badge 锚点未命中，上下文：")
    print(t[max(0, idx - 200):idx + 200])
    raise SystemExit(1)
NEW_B = '''    if k == "Badge": rounded(d, r, 9 * SCALE, fill=TONE.get(b.get("tone") or "", TONE["danger"]))'''
t = t.replace(OLD_B, NEW_B)

OLD_P = '''    pw = round(w * int(b.get("prog") or 0) / 1000)
    if pw > 0: rounded(d, (x, y, x + pw,'''
if OLD_P not in t:
    idx = t.find('"ProgressBar"')
    print("ProgressBar 锚点未命中，上下文：")
    print(t[max(0, idx - 100):idx + 600])
    raise SystemExit(1)
print("ProgressBar 锚点已找到（下一步再改填充色）")
io.open(Q, "w", encoding="utf-8", newline="\n").write(t)
print("pillow Badge 已改")
