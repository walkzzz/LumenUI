# -*- coding: utf-8 -*-
"""M2-AD 变异检验：canvas 侧像素判据链。

与 M2-AC 的 mut_mac.py 同一套约定：
CAUGHT = 有判据变红且失败行能对上；SURVIVED = 全绿（判据不够）；
BUILD-ERR = 语法/导入崩（变异本身写坏，不算通过）；BAD-MUT = 待替换串不唯一。

本段新增的两条针对**观测工具本身**（这是 M2-AC 没覆盖的面）：
MAC-13 让 canvas_px 的蓝判据失效 → 必须红（否则「取不到像素」会被读成「没有像素问题」）
MAC-14 让探针页漏挂真语料那一屏 → 必须红（否则缺屏静默通过）
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "tools" / "paint_layout.py"
JS = ROOT / "assets" / "render" / "lumen_canvas.js"
CPX = ROOT / "tools" / "canvas_px.py"
RES = ROOT / ".csiv" / "mut_mad_result.json"

MUTS = [
    # —— 以下 12 条与 M2-AC 完全相同（库未改，串应仍在）：用来证明新判据没有把旧的抓法挤掉 ——
    ("MAC-1", PY, "    return text_w <= w - TAB_PAD\n", "    return True\n",
     "Pillow：判定表恒真（永不降级）"),
    ("MAC-2", PY, "    return text_w <= w - TAB_PAD\n", "    return False\n",
     "Pillow：判定表恒假（宽段也不画）"),
    ("MAC-3", PY, "        _edge = (not under_tabs) or _wl >= TAB_EDGE_MIN",
     "        _edge = True", "Pillow：描边不降级"),
    ("MAC-4", PY, "            if label and _fits:", "            if label:",
     "Pillow：字照画（绕过判定）"),
    ("MAC-5", PY, "    if (not under_tabs) or b[\"w\"] >= TAB_SEL_MIN:",
     "    if True:", "Pillow：选中环不降级"),
    ("MAC-6", JS, "  function tabsFit(w, textW) {\n    return textW <= w - TAB_PAD;",
     "  function tabsFit(w, textW) {\n    return true;", "canvas：判定表恒真"),
    ("MAC-7", JS, "    return textW <= w - TAB_PAD;", "    return textW <= w - 4;",
     "canvas：阈值差 4px（w-4 而非 w-8）"),
    # D87 的正主：M2-AC 时这里 SURVIVED，本段必须 CAUGHT
    ("MAC-8", JS, "        const edge = !ut || b.w >= TAB_EDGE_MIN;",
     "        const edge = true;", "canvas：描边不降级（D87 正主）"),
    ("MAC-9", PY, "TAB_PAD = 8        #", "TAB_PAD = 16        #",
     "Pillow：呼吸位 8→16"),
    ("MAC-10", PY, "TAB_EDGE_MIN = 8   #", "TAB_EDGE_MIN = 4   #",
     "Pillow：描边阈值 8→4"),
    ("MAC-11", JS, "n += ch.codePointAt(0) >= 0x2E80 ? p : Math.floor(p * 0.55 + 0.5);",
     "n += ch.codePointAt(0) >= 0x2E80 ? p : Math.round(p * 0.72);",
     "canvas：半角系数 0.55→0.72（模拟另一套字体度量）"),
    ("MAC-12", PY, "n += px if ord(ch) >= 0x2E80 else int(px * 0.55 + 0.5)",
     "n += px", "Pillow：半角按全角算（字宽高估）"),
    # —— 本段新增：打观测工具本身 ——
    ("MAC-13", CPX, "  const isBlue = (p) => (p[2] - p[0]) > 80;",
     "  const isBlue = (p) => (p[2] - p[0]) > 800;",
     "采集：蓝判据失效（字永远测不到）"),
    ("MAC-14", CPX, "  if (t9) screens.push({ tag: 't09', screen: 'MAD t09', boxes: JSON.parse(window.lumen_render(t9.source)).boxes });",
     "  if (false) screens.push({ tag: 't09', screen: 'MAD t09', boxes: JSON.parse(window.lumen_render(t9.source)).boxes });",
     "采集：探针页漏挂真语料那一屏"),
]


def run_paint():
    r = subprocess.run([sys.executable, "tools/check_paint.py"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    total = [ln for ln in out.splitlines() if ln.startswith("TOTAL ")]
    fails = [ln for ln in out.splitlines() if ln.startswith("[FAIL]")]
    return r.returncode, (total[0] if total else ""), fails


def verdict_of(rc, total_line, fails):
    """四态判定（M2-AE）：CAUGHT / SURVIVED / UNCLEAR / BUILD-ERR。

    `UNCLEAR` 是这一版的新状态，也是整段的意义所在：
    变异跑完但**观测端自己没起来**（`skip > 0`）时，`fails` 一定是空的——
    老逻辑会把它判成 `SURVIVED`，或者更糟：换个方向就判成 `CAUGHT`。
    两种都是假话。看不见就说看不见。
    """
    if not total_line:
        return "BUILD-ERR", (fails[:1] or ["无 TOTAL 行"])[0][:120]
    skip = re.search(r"skip\s+(\d+)", total_line or "")
    if skip and int(skip.group(1)) > 0:
        return "UNCLEAR", total_line[:100]
    if fails:
        return "CAUGHT", " | ".join(f[7:70] for f in fails[:3])
    return "SURVIVED", total_line[:80]


def main(only=None):
    bak = {}
    for p in (PY, JS, CPX):
        bak[p] = p.read_text(encoding="utf-8")
        shutil.copy2(p, str(p) + ".madbak")

    rows = []
    try:
        for mid, path, old, new, desc in MUTS:
            if only and mid not in only:
                continue
            src = bak[path]
            n = src.count(old)
            if n != 1:
                rows.append({"id": mid, "verdict": "BAD-MUT", "detail": f"命中 {n} 处", "desc": desc})
                print(f"[BAD-MUT] {mid} {desc}（命中 {n} 处）")
                continue
            path.write_text(src.replace(old, new), encoding="utf-8")
            rc, total, fails = run_paint()
            path.write_text(src, encoding="utf-8")
            verdict, detail = verdict_of(rc, total, fails)
            rows.append({"id": mid, "verdict": verdict, "detail": detail, "desc": desc})
            print(f"[{verdict}] {mid} {desc} → {detail[:120]}", flush=True)
    finally:
        for p, s in bak.items():
            p.write_text(s, encoding="utf-8")
            Path(str(p) + ".madbak").unlink(missing_ok=True)

    caught = sum(1 for r in rows if r["verdict"] == "CAUGHT")
    unclear = sum(1 for r in rows if r["verdict"] == "UNCLEAR")
    RES.write_text(json.dumps({"total": len(rows), "caught": caught, "unclear": unclear,
                               "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"== {caught}/{len(rows)} CAUGHT" + (f"，{unclear} UNCLEAR" if unclear else "") + " ==")
    return unclear


if __name__ == "__main__":
    main(set(sys.argv[1:]) if len(sys.argv) > 1 else None)
