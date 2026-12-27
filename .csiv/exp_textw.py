# -*- coding: utf-8 -*-
"""M2-AH 起点实验：canvas 侧墨迹的**横向跨度**与字宽表声明的宽度差多少。

要回答的三个问题：
1. 真语料里 Text/Button 的 inkW（逻辑像素）与 `tabs_text_w(label, size)` 的比值分布。
2. 声明宽度是否**恒不小于**墨迹（字宽表作为「装得下」的判据，只有声明 >= 实际才安全）。
3. Pillow 侧同一 label 的 textlength 与声明的比（跨端看声明保守度）。

只读：不改任何源文件，输出 .csiv/exp_textw.json。
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import canvas_kind  # noqa: E402
from paint_layout import tabs_text_w  # noqa: E402

res = canvas_kind.collect(kinds=["Text", "Button"])
if not res.get("ok"):
    print("FAIL", res.get("why"))
    sys.exit(3)

rows = []
for tag, s in res["screens"].items():
    for p in s["per"]:
        lab = p.get("label") or ""
        if not lab or not p.get("inkW"):
            continue
        tw = tabs_text_w(lab, p.get("size") or 14)
        rows.append({
            "screen": tag, "id": p["id"], "kind": p["kind"], "label": lab,
            "size": p.get("size") or 14, "w": p["w"], "h": p["h"],
            "cov": p["cov"], "inkW": p["inkW"], "tw": tw,
            "ratio": round(p["inkW"] / tw, 3) if tw else None,
        })

rows.sort(key=lambda r: (r["kind"], -r["ratio"] if r["ratio"] else 0))
json.dump({"rows": rows}, io.open(os.path.join(ROOT, ".csiv", "exp_textw.json"), "w",
                                 encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

print("样本 %d 个（Text %d / Button %d）" % (
    len(rows), sum(1 for r in rows if r["kind"] == "Text"),
    sum(1 for r in rows if r["kind"] == "Button")))
print("%-14s %-8s %-6s %-4s %-5s %-6s %-4s %-6s %s" %
      ("screen", "id", "kind", "size", "w", "inkW", "tw", "ratio", "label"))
for r in rows:
    print("%-14s %-8s %-6s %-4s %-5s %-6s %-4s %-6s %s" %
          (r["screen"], r["id"], r["kind"], r["size"], r["w"], r["inkW"], r["tw"],
           r["ratio"], r["label"]))

rs = [r["ratio"] for r in rows if r["ratio"]]
if rs:
    print("\nratio min=%.3f max=%.3f mean=%.3f" % (min(rs), max(rs), sum(rs) / len(rs)))
    print("声明 >= 墨迹 的条数：%d/%d" % (sum(1 for x in rs if x <= 1.0), len(rs)))
