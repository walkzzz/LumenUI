# -*- coding: utf-8 -*-
"""M2-AP 验收图：四格（盒表四态 / 三层判据 / 变异 / 门禁）→ assets/render/scroll_accept.png。

姿势沿用 `_shot_mao.py`：真跑、落 html、headless chrome 2x、PIL 裁白边。
"""
import html as H
import io
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PY = sys.executable
NODE = "node"


def run(args):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


# ---- ① 盒表四态：真跑 node 探针，原样贴 ----
rc_pr, out_pr = run([NODE, ".csiv/_probe_scroll2.mjs"])
pl = ["$ node .csiv/_probe_scroll2.mjs   →  rc=%d" % rc_pr, ""] + out_pr.rstrip("\n").splitlines()

# ---- ② 三层判据：box(§41 五条) + pixel(P125 三条)，都真跑 ----
rc_api, out_api = run([NODE, "tools/check_api.mjs"])
rc_px, out_px = run([PY, "tools/check_paint.py"])
bl = ["$ node tools/check_api.mjs  →  rc=%d" % rc_api]
bl += [ln for ln in out_api.splitlines() if ln.startswith("PASS 41")]
bl += [ln for ln in out_api.splitlines() if ln.startswith("TOTAL")]
bl += ["", "$ python tools/check_paint.py  →  rc=%d" % rc_px]
bl += [ln for ln in out_px.splitlines() if "M2-AP" in ln]
bl += [ln for ln in out_px.splitlines() if ln.startswith("TOTAL")]

# ---- ③ 变异 ----
mut = json.load(io.open(os.path.join(ROOT, ".csiv", "mut_map_result.json"), encoding="utf-8"))
ml = ["SUMMARY cases=%d ok=%d" % (mut["total"], mut["pass"]), ""]
for c in mut["cases"]:
    ml.append("%-6s %-4s 期望 api=%s paint=%s → 实测 api=%s paint=%s" % (
        c["id"], "OK" if c["ok"] else "MISS",
        ",".join(c["expectApi"]) or "-", ",".join(c["expectPaint"]) or "-",
        ",".join(c["apiReds"][:2]) or "-", ",".join(c["paintReds"][:2]) or "-"))
    ml.append("       %s" % c["why"])

# ---- ④ 门禁（真跑，落日志） ----
rc_gate, out_gate = run([PY, "tools/gate.py"])
io.open(os.path.join(ROOT, ".csiv", "_gate_map.log"), "w", encoding="utf-8", newline="\n").write(out_gate)
gl = [ln for ln in out_gate.splitlines()
      if ln.startswith(("[PASS]", "[FAIL]", "[SKIP]", "TOTAL")) or "moon test" in ln]

cells = [
    ("① 盒表四态真读数：偏移早就在 y / vis / clip 三个既有字段上——「恒 0」的真因是入口固定传空表",
     "node .csiv\\_probe_scroll2.mjs（vm 加载 assets/render/lumen_api.js，调 lumen_dispatch(src, state, -9, -9)）", pl),
    ("② 三层判据真跑：盒层 §41 a–e（位移 / 钳位 / 可见性 / clip 链 / 回顶等价）+ 像素层 P125 a–c",
     "node tools\\check_api.mjs  →  rc=%d     python tools\\check_paint.py  →  rc=%d" % (rc_api, rc_px), bl),
    ("③ 变异 mut_map：六例——五例打「坏了要红」（含一条打观测器本身），一例（off>0 与 off!=0 等价）打「好好改不许红」",
     "python .csiv\\mut_map.py  →  每例备份/改/moon build/同步产物/跑两层判据/还原，末尾 restore-check 双绿", ml),
    ("④ gate 十一道全绿（契约零变化仍 1.34.0；moon test 337、check_api 284、check_paint 127、skip 基线 38）",
     "python tools\\gate.py  →  rc=%d" % rc_gate, gl),
]


def pre(lines):
    return "<pre>" + H.escape("\n".join(lines)) + "</pre>"


body = []
for label, cmd, lines in cells:
    body.append('<section><div class="lab">%s</div><div class="cmd">%s</div>%s</section>'
                % (H.escape(label), H.escape(cmd), pre(lines)))

page = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}
body{margin:0;padding:28px 32px 20px;background:#fff;color:#111827;
     font-family:"Segoe UI","Microsoft YaHei",system-ui,sans-serif;width:1600px}
h1{font-size:22px;margin:0 0 4px;letter-spacing:.3px}
.sub{font-size:12.5px;color:#475569;margin:0 0 18px;line-height:1.6}
section{margin:0 0 16px;border:1px solid #cbd5e1;border-radius:8px;overflow:hidden}
.lab{background:#f1f5f9;padding:7px 12px;font-size:13.5px;font-weight:600;color:#1e293b;
     border-bottom:1px solid #e2e8f0}
.cmd{padding:6px 12px;font:12px/1.5 Consolas,monospace;color:#4f46e5;background:#fafaff;
     border-bottom:1px dashed #e2e8f0}
pre{margin:0;padding:10px 12px;font:12.4px/1.72 Consolas,"Microsoft YaHei","Cascadia Mono",monospace;
    white-space:pre-wrap;word-break:break-all;color:#0f172a;background:#fff}
footer{margin-top:6px;padding-top:10px;border-top:1px solid #e2e8f0;font-size:12px;
       color:#475569;line-height:1.65}
code{font-family:Consolas,monospace;font-size:12px;background:#f1f5f9;padding:1px 4px;border-radius:3px}
</style></head><body>
<h1>M2-AP 验收：台账 #9 要的不是新字段，是一次注入</h1>
<p class="sub">契约零变化：仍 <b>1.34.0</b> · 盒 <b>34</b> 字段 · 导出 <b>11</b> · 错误码 <b>10</b> · 语料 <b>12</b> 屏（<code>10_feed</code> 原样）·
本段只做：注入入口（<code>lumen_dispatch(-9,-9)</code> 与 <code>collect(scroll_spec=…)</code>）+
三层判据（<code>check_api</code> <b>284</b> / <code>moon test</code> <b>337</b> / <code>check_paint</code> <b>127</b>）·
skip 基线 <b>38</b> · 变异 <b>6/6</b> · 台账 <b>155</b> 条全闭 · E115</p>
""" + "\n".join(body) + """
<footer>
台账 #9 的原判是「canvas 侧 ScrollView 无像素判据，需语料带 scrolled 屏 + 盒表带 scroll 字段，均为契约变更」。
实测把这句话推翻了一半：<code>apply_scroll</code> 早已把偏移写进<strong>子盒 y（−68）、vis（滚出即 false）、clip（指向 feed）</strong>——
再加一个字段是把同一件事记第二遍，并让 y 与 scroll 产生「谁是真相」的二义。守恒的是入口：<code>cmd/web/main.mbt</code> 一直传空表。
<br>最值钱的两条口径：<strong><code>cov</code> 不是像素证据</strong>（盒 ∩ clip 的算术，绘制层完全不裁剪时照样是 0），
所以 P125 只认「上沿以上没有墨」与「搬进来的元素墨占比与无偏移同量级」；
<strong>判据红了先看读数</strong>（P125 首版恒红而读数全对，原因是 Python 把 <code>0</code> 当假值，改判据不改实现）。
<br>还有一条被撞出来的纪律：<strong>给观测器挂新样本面，先问它会不会改掉老判据的输入集</strong>——
3 屏滚动样本一度让 M2-AG/M2-AH 四条老判据变红，最终拆成独立的 <code>collect()["scroll"]</code> 面。
一句话：<strong>能力已经在跑、只是看不见时，先接观测，别先改契约</strong>。
</footer>
</body></html>"""
hp = os.path.join(ROOT, ".csiv", "scroll_accept.html")
io.open(hp, "w", encoding="utf-8", newline="\n").write(page)

out_png = os.path.join(os.environ["TEMP"], "shot_map_%d.png" % random.randint(1, 10 ** 6))
prof = os.path.join(os.environ["TEMP"], "map_%d" % random.randint(1, 10 ** 6))
url = "file:///" + hp.replace("\\", "/")
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=2", "--window-size=1660,4600",
                "--virtual-time-budget=20000", "--user-data-dir=" + prof,
                "--screenshot=" + out_png, url], capture_output=True)
if not os.path.exists(out_png):
    raise SystemExit("截图失败")
shutil.rmtree(prof, ignore_errors=True)

from PIL import Image
im = Image.open(out_png).convert("RGB")
w, h = im.size
px = im.load()
bottom = h - 1
while bottom > 0:
    if any(px[x, bottom] != (255, 255, 255) for x in range(0, w, 4)):
        break
    bottom -= 1
crop = im.crop((0, 0, w, min(h, bottom + 40)))
dst = os.path.join(ROOT, "assets", "render", "scroll_accept.png")
crop.save(dst)
print(dst, crop.size, "| api rc=%d px rc=%d | mut %d/%d | gate rc=%d"
      % (rc_api, rc_px, mut["pass"], mut["total"], rc_gate))
