# -*- coding: utf-8 -*-
"""M2-AH 第二跑：把「声明宽度是不是保守的」变成读数。

对每个带 label 的 Text/Button 盒，同时拿到四个量（逻辑像素）：
  tw   = tabs_text_w(label, size)     两侧共用的声明宽度
  inkW = canvas 实际墨迹横向跨度
  advC = canvas measureText（浏览器 advance）
  advP = Pillow textlength（msyh advance）

判定的三条（本脚本先测余量，不判红绿）：
  A 墨迹不超声明：inkW <= tw + 2
  B 声明不虚高：  inkW >= tw * 0.70
  C 声明覆盖两端 advance：tw >= advC 且 tw >= advP

只读：不改源文件，输出 .csiv/exp_textw2.json。
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import canvas_kind  # noqa: E402
from paint_layout import tabs_text_w, font  # noqa: E402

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
        px = p.get("size") or 14
        tw = tabs_text_w(lab, px)
        advP = font(px).getlength(lab)
        rows.append({
            "screen": tag, "id": p["id"], "kind": p["kind"], "label": lab, "size": px,
            "cov": p["cov"], "tw": tw, "inkW": p["inkW"], "advC": p.get("adv"),
            "advP": round(advP, 2),
            "A_inkW_minus_tw": round(p["inkW"] - tw, 2),
            "B_ratio": round(p["inkW"] / tw, 3),
            "C_tw_over_advC": round(tw / p["adv"], 3) if p.get("adv") else None,
            "C_tw_over_advP": round(tw / advP, 3) if advP else None,
        })

json.dump({"rows": rows}, io.open(os.path.join(ROOT, ".csiv", "exp_textw2.json"), "w",
                                 encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

print("%-14s %-10s %-6s %-5s %-5s %-6s %-6s %-6s %-6s %-6s %s" %
      ("screen", "id", "kind", "tw", "inkW", "advC", "advP", "ink-tw", "tw/advC", "tw/advP", "label"))
for r in rows:
    print("%-14s %-10s %-6s %-5s %-5s %-6s %-6s %-6s %-6s %-6s %s" %
          (r["screen"], r["id"], r["kind"], r["tw"], r["inkW"], r["advC"], r["advP"],
           r["A_inkW_minus_tw"], r["C_tw_over_advC"], r["C_tw_over_advP"], r["label"]))

A = [r for r in rows if r["A_inkW_minus_tw"] > 2]
B = [r for r in rows if r["B_ratio"] < 0.70]
C = [r for r in rows if (r["C_tw_over_advC"] or 9) < 1 or (r["C_tw_over_advP"] or 9) < 1]
print("\nA 违规 %d / B 违规 %d / C 违规 %d  共 %d 条" % (len(A), len(B), len(C), len(rows)))
print("A 余量：最大 inkW-tw = %.2f" % max(r["A_inkW_minus_tw"] for r in rows))
print("B 余量：最小 ratio = %.3f" % min(r["B_ratio"] for r in rows))
print("C 余量：最小 tw/advC = %.3f，最小 tw/advP = %.3f" % (
    min(r["C_tw_over_advC"] for r in rows if r["C_tw_over_advC"]),
    min(r["C_tw_over_advP"] for r in rows if r["C_tw_over_advP"])))
for r in A: print("  A 超 %s %s %s +%.2f" % (r["screen"], r["id"], r["label"], r["A_inkW_minus_tw"]))
for r in C: print("  C 不足 %s %s tw=%s advC=%s advP=%s %s" % (r["screen"], r["id"], r["tw"], r["advC"], r["advP"], r["label"]))
