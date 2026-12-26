# -*- coding: utf-8 -*-
"""M2-N：两侧绘制按 Box.prog 画，不许自己再算比例。"""
import io

PY = r"D:\forMoonbit365\LumenUI\tools\paint_layout.py"
JS = r"D:\forMoonbit365\LumenUI\assets\render\lumen_canvas.js"

# ---- Pillow 侧 ----
p = io.open(PY, encoding="utf-8").read()
OLD_P = """    if k == "ProgressBar":
        rounded(d, r, h / 2, fill=MUTED)
        rounded(d, (x, y, x + w * 0.4, y + h), h / 2, fill=PRIMARY)
        return"""
NEW_P = """    if k == "ProgressBar":
        # M2-N：填充比例只来自盒里的 `prog`（千分比）。原来这里写死 0.4——
        # `value: 0` 和 `value: 100` 画出来一模一样，声明等于没写。
        # 这一侧**不许自己算比例**：一旦自己算，两侧各自的舍入会让「同源」变成巧合。
        rounded(d, r, h / 2, fill=MUTED)
        pw = round(w * int(b.get("prog") or 0) / 1000)
        if pw > 0:
            rounded(d, (x, y, x + pw, y + h), h / 2, fill=PRIMARY)
        return"""
assert OLD_P in p
io.open(PY, "w", encoding="utf-8", newline="\n").write(p.replace(OLD_P, NEW_P, 1))
print("paint_layout.py 改完")

# ---- Canvas 侧 ----
j = io.open(JS, encoding="utf-8").read()
OLD_J = """      case 'ProgressBar':
        rr(ctx, x, y, w, h, h / 2, MUTED);
        rr(ctx, x, y, w * 0.4, h, h / 2, PRIMARY); return;"""
NEW_J = """      case 'ProgressBar': {
        // M2-N：填充比例只来自盒里的 `prog`（千分比），与 Pillow 侧同一个整数。
        // 原来这里写死 0.4，`value` 谁也没读。
        rr(ctx, x, y, w, h, h / 2, MUTED);
        const pw = Math.round(w * (b.prog || 0) / 1000);
        if (pw > 0) rr(ctx, x, y, pw, h, h / 2, PRIMARY);
        return;
      }"""
assert OLD_J in j
io.open(JS, "w", encoding="utf-8", newline="\n").write(j.replace(OLD_J, NEW_J, 1))
print("lumen_canvas.js 改完")
