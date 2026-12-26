# -*- coding: utf-8 -*-
"""M2-P 第 3 步：两侧绘制读 frac + 版本 1.18.0 + 契约/schema 更新。"""
import io
import json
import re

ROOT = r"D:\forMoonbit365\LumenUI"

# ---------- 1. canvas ----------
p = ROOT + r"\assets\render\lumen_canvas.js"
s = io.open(p, encoding="utf-8").read()
OLD = """      case 'Slider':
        ctx.fillStyle = MUTED; ctx.fillRect(x, y + h / 2 - 2 * S, w, 4 * S);
        ctx.beginPath();
        ctx.arc(x + w / 2, y + h / 2, 8 * S, 0, Math.PI * 2);
        ctx.fillStyle = PRIMARY; ctx.fill(); return;"""
NEW = """      case 'Slider': {
        // M2-P：`frac` 是位置千分比（0..1000），由 MoonBit 侧按 `value/min/max` 折出。
        // 原来这里把拇指写死在 `x + w / 2`——`value: 0` 和 `value: 100` 画出来一模一样，
        // 写不写那个数没人看得出来。
        // 槽恒灰（灰=未填充，同 ProgressBar 的语汇），只有「已走过」的段和拇指吃 PRIMARY；
        // 但两个字段不合并：`prog` 归 total（进度），`frac` 归 min/max（位置）。
        const fw = Math.round(w * (b.frac || 0) / 1000);
        rr(ctx, x, y + h / 2 - 2 * S, w, 4 * S, 2 * S, MUTED);
        if (fw > 0) rr(ctx, x, y + h / 2 - 2 * S, fw, 4 * S, 2 * S, PRIMARY);
        ctx.beginPath();
        ctx.arc(x + fw, y + h / 2, 8 * S, 0, Math.PI * 2);
        ctx.fillStyle = PRIMARY; ctx.fill(); return;
      }"""
assert s.count(OLD) == 1
s = s.replace(OLD, NEW, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("canvas Slider 已读 b.frac")

# ---------- 2. pillow ----------
p = ROOT + r"\tools\paint_layout.py"
s = io.open(p, encoding="utf-8").read()
OLD = """    if k == "Slider":
        d.line([x, y + h / 2, x + w, y + h / 2], fill=MUTED, width=4 * SCALE)
        d.ellipse((x + w / 2 - 8 * SCALE, y + h / 2 - 8 * SCALE, x + w / 2 + 8 * SCALE, y + h / 2 + 8 * SCALE), fill=PRIMARY)
        return"""
NEW = """    if k == "Slider":
        # M2-P：`frac` 是位置千分比（0..1000）。原来拇指写死在 x + w / 2。
        # 这一侧**不许自己算比例**（同 ProgressBar 的理由：两侧各自算，舍入会分叉）。
        # 舍入显式 half-up：Python 的 round() 是银行家舍入（.5 取偶），
        # 与 JS 的 Math.round（.5 进位）在 .5 处分歧——这里用整数算术，
        # 与 canvas 侧 `Math.round(w * frac / 1000)` 逐值相同（E79）。
        fw = (w * int(b.get("frac") or 0) + 500) // 1000
        rounded(d, (x, y + h / 2 - 2 * SCALE, x + w, y + h / 2 + 2 * SCALE), 2 * SCALE, fill=MUTED)
        if fw > 0:
            rounded(d, (x, y + h / 2 - 2 * SCALE, x + fw, y + h / 2 + 2 * SCALE), 2 * SCALE, fill=PRIMARY)
        d.ellipse((x + fw - 8 * SCALE, y + h / 2 - 8 * SCALE, x + fw + 8 * SCALE, y + h / 2 + 8 * SCALE), fill=PRIMARY)
        return"""
assert s.count(OLD) == 1
s = s.replace(OLD, NEW, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("pillow Slider 已读 frac")

# ---------- 3. 版本 ----------
p = ROOT + r"\probe\lumen-moon\cmd\api\api.mbt"
s = io.open(p, encoding="utf-8").read()
assert 'const API_VERSION : String = "1.17.0"' in s
s = s.replace('const API_VERSION : String = "1.17.0"', 'const API_VERSION : String = "1.18.0"', 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("API_VERSION -> 1.18.0")

# ---------- 4. api-contract ----------
p = ROOT + r"\schema\api-contract.json"
d = json.load(io.open(p, encoding="utf-8"))
d["apiVersion"] = "1.18.0"
bx = d["renderShape"]["boxes"]
OLD_BX = "en,on}>。"
NEW_BX = "en,on,prog,frac}>。"
if OLD_BX not in bx:
    # prog 原来写在文字里、没进模板花括号，这次一并收进模板，让模板与真字段表对齐
    bx2 = bx.replace("sec,tone,en,on}>。", "sec,tone,en,on,prog,frac}>。", 1)
    assert bx2 != bx, bx[:200]
    bx = bx2
else:
    bx = bx.replace(OLD_BX, NEW_BX, 1)
OLD_TAIL = "末尾 `prog` 是 ProgressBar 的进度千分比（0..1000，其余恒 0）。"
NEW_TAIL = (
    "末尾 `prog` 是 ProgressBar 的进度千分比（0..1000，其余恒 0）、"
    "`frac` 是 Slider 的位置千分比（0..1000，其余恒 0）。两者**不合并**："
    "`prog` 归 `total`（做完了多少），`frac` 归 `min/max`（走到哪了），"
    "归约规则与注入面都不同（Slider 吃 state 的 `value` 段，ProgressBar 不吃）。"
    "`frac` 两端先钳死再折算，`max<=min` 给 0；缺省 `min=0/max=100/value=0`（与 schema `default` 同源）。"
)
assert OLD_TAIL in bx, bx[-200:]
bx = bx.replace(OLD_TAIL, NEW_TAIL, 1)
d["renderShape"]["boxes"] = bx
io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("api-contract 1.18.0 + boxes 描述")

# ---------- 5. schema：Slider.min/max/value 加 default ----------
p = ROOT + r"\schema\lumen-schema.json"
raw = io.open(p, encoding="utf-8").read()
d = json.loads(raw)
DFL = {"min": 0, "max": 100, "value": 0}
for c in d["components"]:
    if c["name"] == "Slider":
        for f in c["fields"]:
            if f["name"] in DFL:
                assert "default" not in f, f
                f["default"] = DFL[f["name"]]
io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("schema Slider min/max/value 加 default 0/100/0")
