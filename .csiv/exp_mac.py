# -*- coding: utf-8 -*-
"""M2-AC 起点实验：窄段到底怎么糊。

量四件事（1.30.0 实跑）：
  1. 段宽（布局核边界式等分是否为整数 / 有几档宽度）
  2. 分隔线条数（<4px 抽稀）
  3. label 横向跨度 vs 段宽（居中文字溢出到邻段）
  4. 段内「描边 + 字」占段面积比（窄格糊成一团的可量化代理）

输出：.csiv/exp_mac.json + 控制台表
"""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CSIV = ROOT / ".csiv"
PRIM = (37, 99, 235)
SEL = (79, 70, 229)
MUT = (229, 231, 235)
LINE = (203, 213, 225)
INK = (17, 24, 39)
WHITE = (255, 255, 255)


def src(n, width, label="段"):
    rows = [f'Column {{ id: "zroot", padding: 0, spacing: 0, width: {width} }}',
            'Tabs { id: "zbar", parent_id: "zroot", active: 0 }']
    for i in range(n):
        rows.append(f'Button {{ id: "s{i}", parent_id: "zbar", label: "{label}{i+1}", variant: Ghost }}')
    return "\n".join(rows)


def render(tag, n, width, label="段"):
    bj = CSIV / f"_mac_boxes_{tag}.json"
    png = CSIV / f"_mac_paint_{tag}.png"
    run = CSIV / f"_mac_html_{tag}.cjs"
    run.write_text(
        "const fs = require('fs');\n"
        "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
        "const api = new Function(code + '; return {lumen_render};')();\n"
        f"const SRC = {json.dumps(src(n, width, label))};\n"
        "const r = JSON.parse(api.lumen_render(SRC));\n"
        f"fs.writeFileSync({json.dumps(str(bj).replace(chr(92), '/'))},\n"
        "  JSON.stringify({screen:'M2-AC narrow', nodes:r.boxes.length, boxes:r.boxes}, null, 1));\n",
        encoding="utf-8")
    r = subprocess.run(["node", str(run.relative_to(ROOT))], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("NODE FAIL", tag, (r.stderr or "")[-300:])
        return None, None
    d = json.loads(bj.read_text(encoding="utf-8"))
    p = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                       cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        print("PIL FAIL", tag, (p.stderr or p.stdout)[-300:])
        return None, None
    return Image.open(png).convert("RGB"), d


def measure(im, d, n):
    boxes = d["boxes"]
    bar = next(b for b in boxes if b["kind"] == "Tabs")
    segs = [b for b in boxes if b.get("parent") == bar["id"]]
    if len(segs) != n:
        return {"err": f"segs={len(segs)} want {n}"}
    ws = [b["w"] for b in segs]
    # 分隔线：取段中部 y，数 MUT 竖线簇
    yy = int((bar["y"] + 12) * 2)
    xs = sorted({xx for y2 in (yy, yy + 1)
                 for xx in range(bar["x"] * 2, (bar["x"] + bar["w"]) * 2)
                 if im.getpixel((xx, y2)) == MUT})
    seps = []
    for c in xs:
        if not seps or c - seps[-1] > 1:
            seps.append(c)
    # 每段：段内非白像素占比 + 蓝像素（字/描边）横向跨度
    per = []
    for b in segs:
        x0, x1 = b["x"] * 2, (b["x"] + b["w"]) * 2
        y0, y1 = b["y"] * 2, (b["y"] + b["h"]) * 2
        if x1 - x0 < 2:
            per.append({"w": b["w"], "nw": 0.0, "blue": 0, "marks": 0})
            continue
        tot = 0
        nonwhite = 0
        blue = 0
        xs_blue = []
        for yy2 in range(y0, y1):
            for xx in range(x0, x1):
                p = im.getpixel((xx, yy2))
                tot += 1
                if p != WHITE:
                    nonwhite += 1
                if p[2] - p[0] > 80:
                    blue += 1
                    xs_blue.append(xx)
        per.append({"w": b["w"], "nw": round(nonwhite / max(1, tot), 3),
                    "blue": blue,
                    "blue_span": (max(xs_blue) - min(xs_blue) + 1) if xs_blue else 0})
    # 选中段（s0）的描边是否吃满：SEL 像素数
    s0 = segs[0]
    selpx = 0
    for yy2 in range(s0["y"] * 2, (s0["y"] + s0["h"]) * 2):
        for xx in range(s0["x"] * 2, (s0["x"] + s0["w"]) * 2):
            if im.getpixel((xx, yy2)) == SEL:
                selpx += 1
    return {"n": n, "w": ws, "seps": len(seps), "per": per,
            "sel_px": selpx, "seg_h": segs[0]["h"], "bar_w": bar["w"]}


def main():
    out = []
    cases = [(3, 96), (8, 96), (16, 96), (32, 96), (3, 360), (8, 360), (16, 360), (32, 360)]
    for n, w in cases:
        tag = f"n{n}w{w}"
        im, d = render(tag, n, w)
        if im is None:
            out.append({"n": n, "w": w, "err": "render fail"})
            continue
        m = measure(im, d, n)
        m["case"] = f"{w}宽/{n}段"
        out.append(m)

    CSIV.joinpath("exp_mac.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"{'case':<12} {'段宽':<10} {'分隔线':<6} {'选中SELpx':<9} {'非白占比':<10} {'蓝跨度/段宽'}")
    for m in out:
        if "err" in m:
            print(f"{m.get('case','?'):<12} ERR {m['err']}")
            continue
        ws = m["w"]
        wss = f"{ws[0]}" if len(set(ws)) == 1 else f"{min(ws)}~{max(ws)}"
        nw = [p["nw"] for p in m["per"]]
        spans = " ".join(
            f"{p.get('blue_span',0)}/{p['w']}" for p in m["per"][:8])
        print(f"{m['case']:<12} {wss:<10} {m['seps']:<6} {m['sel_px']:<9} "
              f"{min(nw):.2f}~{max(nw):.2f}   {spans}")


main()
