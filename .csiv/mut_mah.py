# -*- coding: utf-8 -*-
"""M2-AH 变异检验：字宽表与墨迹观测的定向破坏。

四条，两两打「实现」与「观测」：
  MAH-1  表所有 k ×0.8（声明变小）-> 期望 P98/P101 红（墨迹与 advance 都超过声明）
  MAH-2  表所有 k ×1.5（声明变大）-> 期望 P99 红（声明虚高，装得下也不画）
  MAH-3  只改 canvas 内联表一项    -> 期望 P100 红（两份表漂移）
  MAH-4  spanOf 恒返盒宽（观测坏） -> 期望 P98 红

判读口径与 mut_mag.py 一致：跑同一条命令、只看 [FAIL] 行与 rc，
「判据全绿而观测工具坏了」比没有判据更危险（D89 的形状），所以 MAH-4 这一条必须红。
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
TAB = os.path.join("tools", "char_adv.json")
JS = os.path.join("assets", "render", "lumen_canvas.js")
RES = os.path.join(".csiv", "mut_mah_result.json")


def read(p):
    return io.open(p, encoding="utf-8", newline="").read()


def write(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def run_paint():
    p = subprocess.run([sys.executable, "tools/check_paint.py"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    fails = [l for l in (p.stdout or "").splitlines() if l.startswith("[FAIL]")]
    total = [l for l in (p.stdout or "").splitlines() if l.startswith("TOTAL")]
    return p.returncode, fails, (total[0] if total else "")


def scale_table(f):
    doc = json.loads(read(TAB))
    doc["k"] = {k: round(v * f, 3) for k, v in doc["k"].items()}
    write(TAB, json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n")


def bump_js():
    s = read(JS)
    assert '"m":0.955' in s
    write(JS, s.replace('"m":0.955', '"m":0.5', 1))


MUTS = [
    ("MAH-1", "字宽表全部 k ×0.8（声明变小）", lambda: scale_table(0.8), TAB),
    ("MAH-2", "字宽表全部 k ×1.5（声明变大）", lambda: scale_table(1.5), TAB),
    ("MAH-3", "canvas 内联表 m:0.955→0.5（只改一侧）", bump_js, JS),
]


def span_break():
    s = read("tools/canvas_kind.py")
    old = "    return x1 >= x0 ? +(((x1 - x0 + 1) / sc)).toFixed(2) : null;"
    assert s.count(old) == 1
    write("tools/canvas_kind.py",
          s.replace(old, "    return +(b.w).toFixed(2);  // MAH-4 观测破坏"))


MUTS.append(("MAH-4", "spanOf 恒返盒宽（观测工具坏）", span_break, "tools/canvas_kind.py"))


def main():
    out = []
    for mid, what, fn, target in MUTS:
        baks = {p: read(p) for p in {target, TAB, JS} if os.path.exists(p)}
        try:
            rc0, f0, t0 = run_paint()
            if f0:
                out.append({"id": mid, "what": what, "verdict": "BASELINE-RED",
                            "fails": f0[:3], "total": t0})
                continue
            fn()
            rc, fails, total = run_paint()
            if rc != 0 and fails:
                verdict = "CAUGHT"
            elif rc != 0:
                verdict = "UNCLEAR"
            else:
                verdict = "SURVIVED"
            out.append({"id": mid, "what": what, "verdict": verdict, "rc": rc,
                        "fails": fails[:4], "total": total})
            print("%-6s %-36s %-9s %s" % (mid, what, verdict, (fails[:1] or [total])[0][:150]))
        finally:
            for p, s in baks.items():
                write(p, s)
        rc2, f2, t2 = run_paint()
        assert rc2 == 0 and not f2, (mid, "还原后仍红", f2[:3])
        print("        还原复跑 rc=0 %s" % t2[:40])

    json.dump(out, io.open(RES, "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=1)
    got = sum(1 for o in out if o["verdict"] == "CAUGHT")
    print("\n%d/%d CAUGHT -> %s" % (got, len(out), RES))


if __name__ == "__main__":
    main()
