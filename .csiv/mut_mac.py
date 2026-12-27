# -*- coding: utf-8 -*-
"""M2-AC 变异检验：窄段降级。

每条变异只改**一处**，跑 `python tools/check_paint.py`，看有没有判据点名它。
约定：CAUGHT = 有判据变红且失败行里能对上；SURVIVED = 全绿（判据不够）；
BUILD-ERR = 语法/导入就崩（变异本身写坏了，不算通过）。

为什么用 check_paint 而不是 moon test：本段没有 API 面变化，
全部行为都在绘制层，唯一的可观察出口是像素（这正是 D79 那条账的正面用法）。
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "tools" / "paint_layout.py"
JS = ROOT / "assets" / "render" / "lumen_canvas.js"
RES = ROOT / ".csiv" / "mut_mac_result.json"

MUTS = [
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
    ("MAC-8", JS, "        const edge = !ut || b.w >= TAB_EDGE_MIN;",
     "        const edge = true;", "canvas：描边不降级（无像素判据，预期 MISS）"),
    ("MAC-9", PY, "TAB_PAD = 8        #", "TAB_PAD = 16        #",
     "Pillow：呼吸位 8→16"),
    ("MAC-10", PY, "TAB_EDGE_MIN = 8   #", "TAB_EDGE_MIN = 4   #",
     "Pillow：描边阈值 8→4"),
    # D88 的回归锁：判定函数不动，只让**输入**（字宽）两侧不等。
    # P82 若只比 `tabsFit` 抓不到，它现在也比 `tabsTextW`。
    ("MAC-11", JS, "n += ch.codePointAt(0) >= 0x2E80 ? p : Math.floor(p * 0.55 + 0.5);",
     "n += ch.codePointAt(0) >= 0x2E80 ? p : Math.round(p * 0.72);",
     "canvas：半角系数 0.55→0.72（模拟另一套字体度量）"),
    # 反向：Pillow 侧把半角当全角（字宽高估）——两侧都改才骗过 P82，只改一侧必红。
    ("MAC-12", PY, "n += px if ord(ch) >= 0x2E80 else int(px * 0.55 + 0.5)",
     "n += px", "Pillow：半角按全角算（字宽高估）"),
]


def run_paint():
    r = subprocess.run([sys.executable, "tools/check_paint.py"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    total = [ln for ln in out.splitlines() if ln.startswith("TOTAL ")]
    fails = [ln for ln in out.splitlines() if ln.startswith("[FAIL]")]
    return r.returncode, (total[0] if total else ""), fails


def main(only=None):
    bak = {}
    for p in (PY, JS):
        bak[p] = p.read_text(encoding="utf-8")
        shutil.copy2(p, str(p) + ".macbak")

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
            if not total:
                verdict, detail = "BUILD-ERR", (fails[:1] or ["无 TOTAL 行"])[0][:120]
            elif fails:
                verdict, detail = "CAUGHT", " | ".join(f[7:60] for f in fails[:3])
            else:
                verdict, detail = "SURVIVED", total[:80]
            rows.append({"id": mid, "verdict": verdict, "detail": detail, "desc": desc})
            print(f"[{verdict}] {mid} {desc} → {detail[:110]}")
    finally:
        for p, s in bak.items():
            p.write_text(s, encoding="utf-8")
            Path(str(p) + ".macbak").unlink(missing_ok=True)

    caught = sum(1 for r in rows if r["verdict"] == "CAUGHT")
    RES.write_text(json.dumps({"total": len(rows), "caught": caught, "rows": rows},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"== {caught}/{len(rows)} CAUGHT ==")


if __name__ == "__main__":
    main(set(sys.argv[1:]) if len(sys.argv) > 1 else None)
