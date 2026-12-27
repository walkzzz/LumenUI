# -*- coding: utf-8 -*-
"""M2-AE 变异检验：打 `skip` 协议本身。

与 mut_mad.py 同一套约定（CAUGHT / SURVIVED / UNCLEAR / BUILD-ERR / BAD-MUT），
但对象换成了这一版新写的那几行——三态输出、LUMEN_CHROME 注入、gate 的 skip 判读、
mut 的 UNCLEAR 分支。它们共同的性质是：**在正常机器上本来就不会走到**。
所以每一条变异都要真的把「不可测」那条路打开一次，看门禁会不会撒谎。

判定：跑 `tools/check_skip.py`，rc != 0 即 CAUGHT。
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CPX = ROOT / "tools" / "canvas_px.py"
CPA = ROOT / "tools" / "check_paint.py"
GATE = ROOT / "tools" / "gate.py"
MUT = ROOT / ".csiv" / "mut_mad.py"
CKS = ROOT / "tools" / "check_skip.py"
RES = ROOT / ".csiv" / "mut_mae_result.json"

MUTS = [
    ("MAE-1", CPX,
     '    env = (os.environ.get("LUMEN_CHROME") or "").strip()\n    if env.lower() in ("none", "off", "0"):',
     '    env = ""\n    if env.lower() in ("none", "off", "0"):',
     "注入被绕过（LUMEN_CHROME 失效 → 不可测那条路关死）"),
    ("MAE-2", CPA,
     '            print(f"[SKIP] {n}（{cpx_why}）")',
     '            print(f"[FAIL] {n}（{cpx_why}）")',
     "三态塌成两态（不可测被报成失败）"),
    ("MAE-3", CPA,
     "    return 0 if (not bad and not skip_n) else 3",
     "    return 0 if not bad else 3",
     "skip 退 0（看不见 = 通过）"),
    ("MAE-4", CPA,
     '    print(f"TOTAL {len(checks)} 项，红 {len(bad)}，skip {skip_n}；"',
     '    print(f"TOTAL {len(checks)} 项，红 {len(bad)}；"',
     "尾行不报 skip（下游无从判读）"),
    ("MAE-5", GATE,
     '    if total and parse_total(total[-1])[2] > 0:\n        return "skip"',
     '    if False:\n        return "skip"',
     "gate 不再判 skip（不可测被报成失败）"),
    ("MAE-6", MUT,
     '    if skip and int(skip.group(1)) > 0:\n        return "UNCLEAR", total_line[:100]',
     '    if False:\n        return "UNCLEAR", total_line[:100]',
     "变异判定丢了 UNCLEAR（看不见被读成 SURVIVED）"),
]


def run_cks():
    r = subprocess.run([sys.executable, "tools/check_skip.py"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    total = [ln for ln in out.splitlines() if ln.startswith("TOTAL ")]
    fails = [ln for ln in out.splitlines() if ln.startswith("[FAIL]")]
    return r.returncode, (total[0] if total else ""), fails


def main(only=None):
    bak = {}
    for p in (CPX, CPA, GATE, MUT):
        bak[p] = p.read_text(encoding="utf-8")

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
            rc, total, fails = run_cks()
            path.write_text(src, encoding="utf-8")
            if not total:
                verdict, detail = "BUILD-ERR", (fails[:1] or ["无 TOTAL 行"])[0][:120]
            elif rc != 0 and fails:
                verdict, detail = "CAUGHT", " | ".join(f[7:70] for f in fails[:2])
            elif rc != 0:
                verdict, detail = "CAUGHT", total[:100]
            else:
                verdict, detail = "SURVIVED", total[:100]
            rows.append({"id": mid, "verdict": verdict, "detail": detail, "desc": desc})
            print(f"[{verdict}] {mid} {desc} → {detail[:120]}", flush=True)
    finally:
        for p, s in bak.items():
            p.write_text(s, encoding="utf-8")

    caught = sum(1 for r in rows if r["verdict"] == "CAUGHT")
    RES.write_text(json.dumps({"total": len(rows), "caught": caught, "rows": rows},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"== {caught}/{len(rows)} CAUGHT ==")
    return 0 if caught == len(rows) else 3


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:]) if len(sys.argv) > 1 else None))
