# -*- coding: utf-8 -*-
"""M2-AG 变异检验：canvas 侧逐 kind 像素判据（P90–P97）。

约定同 mut_mad.py（M2-AE 定稿的四态）：
CAUGHT / SURVIVED / UNCLEAR（观测端自己没起来、skip>0）/ BUILD-ERR / BAD-MUT。

分工：
- MAG-1..6 打**实现**（`assets/render/lumen_canvas.js`）——每条都必须让某条 P9x 变红，
  否则就是「判据看着严、其实抓不住」。
- MAG-7..8 打**采集工具本身**（`tools/canvas_kind.py`）——本段的前提是「读数可信」：
  MAG-7 让 `cov` 恒 1（视口外的盒也纳入），必须红；MAG-8 让 `centerAvg` 恒白，必须红。
  观测工具坏了而判据全绿，比没有判据更危险（D89 的形状）。
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "assets" / "render" / "lumen_canvas.js"
CK = ROOT / "tools" / "canvas_kind.py"
RES = ROOT / ".csiv" / "mut_mag_result.json"

MUTS = [
    ("MAG-1", JS,
     "rr(ctx, ix, iy, iw, ih, Math.min(r0 * S, Math.min(iw, ih) / 2), MUTED);",
     "rr(ctx, ix, iy, iw, ih, 0, MUTED);",
     "canvas：Image 圆角拉直（r 声明了但没照画）"),
    ("MAG-2", JS,
     "rr(ctx, ix, iy, iw, ih, Math.min(r0 * S, Math.min(iw, ih) / 2), MUTED);",
     "void 0;",
     "canvas：Image 占位块不铺（只剩 IMG 字）"),
    ("MAG-3", JS,
     "      case 'Divider':\n        ctx.fillStyle = LINE; ctx.fillRect(x, y, w, Math.max(1, h)); return;",
     "      case 'Divider':\n        return;",
     "canvas：Divider 不画（盒在、线没了）"),
    ("MAG-4", JS,
     "      ctx.fillStyle = MASK_FILL;\n      ctx.fillRect(0, 0, cv.width, cv.height);",
     "      ctx.fillStyle = MASK_FILL;",
     "canvas：遮罩不铺（mask:true 只分趟不压暗）"),
    ("MAG-5", JS,
     "        if (hasSub) text(ctx, b.sub, x + 8 * S, y + 30 * S, 12, MUTED_INK);",
     "        if (false) text(ctx, b.sub, x + 8 * S, y + 30 * S, 12, MUTED_INK);",
     "canvas：副行不画（sub 有值也单行）"),
    ("MAG-6", JS,
     "        const ty = hasSub ? y + 8 * S : y + 7 * S;",
     "        const ty = hasSub ? y + 8 * S : y + 30 * S;",
     "canvas：无 sub 也当下半行（主行掉到第二行位）"),
    ("MAG-7", CK,
     "    return +(bw / Math.max(1, b.w * b.h)).toFixed(3);",
     "    return 1;",
     "采集：cov 恒 1（视口外的盒也纳入判据）"),
    ("MAG-8", CK,
     "      o.centerAvg = avgIn(cx - k2 / 2, cy - k2 / 2, cx + k2 / 2, cy + k2 / 2);",
     "      o.centerAvg = [255, 255, 255];",
     "采集：centerAvg 恒白（中心色这一维失效）"),
]


def run_paint():
    r = subprocess.run([sys.executable, "tools/check_paint.py"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    total = [ln for ln in out.splitlines() if ln.startswith("TOTAL ")]
    fails = [ln for ln in out.splitlines() if ln.startswith("[FAIL]")]
    # 只认 M2-AG 那八条：别的判据红了不算这条变异被抓住
    ag = [f for f in fails if "M2-AG " in f]
    return r.returncode, (total[0] if total else ""), ag


def verdict_of(total_line, fails):
    if not total_line:
        return "BUILD-ERR", (fails[:1] or ["无 TOTAL 行"])[0][:120]
    skip = re.search(r"skip\s+(\d+)", total_line or "")
    if skip and int(skip.group(1)) > 0:
        return "UNCLEAR", total_line[:100]
    if fails:
        return "CAUGHT", " | ".join(f[7:78] for f in fails[:2])
    return "SURVIVED", total_line[:80]


def main(only=None):
    bak = {}
    for p in (JS, CK):
        bak[p] = p.read_text(encoding="utf-8")
        shutil.copy2(p, str(p) + ".magbak")

    rows = []
    try:
        for mid, path, old, new, desc in MUTS:
            if only and mid not in only:
                continue
            src = bak[path]
            n = src.count(old)
            if n != 1:
                rows.append({"id": mid, "verdict": "BAD-MUT", "detail": f"命中 {n} 处", "desc": desc})
                print(f"[BAD-MUT] {mid} {desc}（命中 {n} 处）", flush=True)
                continue
            path.write_text(src.replace(old, new), encoding="utf-8")
            _, total, fails = run_paint()
            path.write_text(src, encoding="utf-8")
            verdict, detail = verdict_of(total, fails)
            rows.append({"id": mid, "verdict": verdict, "detail": detail, "desc": desc})
            print(f"[{verdict}] {mid} {desc} → {detail[:130]}", flush=True)
    finally:
        for p, s in bak.items():
            p.write_text(s, encoding="utf-8")
            Path(str(p) + ".magbak").unlink(missing_ok=True)

    caught = sum(1 for r in rows if r["verdict"] == "CAUGHT")
    unclear = sum(1 for r in rows if r["verdict"] == "UNCLEAR")
    RES.write_text(json.dumps({"total": len(rows), "caught": caught, "unclear": unclear,
                               "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"== {caught}/{len(rows)} CAUGHT" + (f"，{unclear} UNCLEAR" if unclear else "") + " ==")
    return unclear


if __name__ == "__main__":
    sys.exit(1 if main(set(sys.argv[1:]) if len(sys.argv) > 1 else None) else 0)
