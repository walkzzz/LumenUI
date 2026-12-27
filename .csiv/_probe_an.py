# -*- coding: utf-8 -*-
"""M2-AN 读数：把 MD / MM 两屏的真实现场量出来落盘（`.csiv/_probe_an.json`）。

为什么单独一个探针脚本而不是直接读 check_paint 的输出：判据在写之前要先看见读数，
否则判据的阈值就是拍的（M2-AL 的第一版就是这样，DAL-4/DAL-5 两个 MISS 全是阈值拍错）。
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import canvas_kind as ck

OUT = os.path.join(ROOT, ".csiv", "_probe_an.json")

COLS = ["role", "label", "x", "y", "w", "h", "size", "cov", "ink", "inkWi", "vspan",
        "avg", "cornerWhite", "rowCover", "innerAvg", "inkWTop", "inkWBot"]


def show(tag, s):
    print("\n=== %s  W=%s H=%s sc=%s n=%s" % (tag, s["W"], s["H"], s["sc"], s["n"]))
    print(" | ".join(c for c in COLS))
    for p in s["per"]:
        cells = []
        for c in COLS:
            v = p.get(c)
            if v is None:
                v = "-"
            cells.append(str(v)[:16])
        print(" | ".join(cells))


res = ck.collect(timeout_ms=60000, rich={"md": ck.MD_SAMPLE, "mm": ck.MM_SAMPLE})
io.open(OUT, "w", encoding="utf-8", newline="\n").write(
    json.dumps(res, ensure_ascii=False, indent=1)
)
print("ok", res.get("ok"), "why", res.get("why"))
sc = res.get("screens") or {}
for tag in ("MD", "MM"):
    if sc.get(tag):
        show(tag, sc[tag])
