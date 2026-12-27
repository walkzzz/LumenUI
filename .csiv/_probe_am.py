# -*- coding: utf-8 -*-
"""M2-AM 读数：两屏（CHART / CHART2）的 per 表，落 .csiv/_probe_am.json。

与 check_paint 的 CHART_SPEC / CHART_SPEC2 逐字对齐（规格卡 M2-AM §4）。
"""
import importlib.util
import io
import json
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
sys.path.insert(0, ROOT + r"\tools")

CHART_SPEC = (
    "chart {\n"
    "  kind: Bar,\n"
    '  title: "月度销售",\n'
    '  x: "一月,二月,三月,四月,五月,六月,七月,八月",\n'
    '  y: "12,31,28,45,52,38,0,20",\n'
    "}"
)
CHART_SPEC2 = (
    "chart {\n"
    "  kind: Bar,\n"
    '  title: "12 个月（抽稀样本）",\n'
    '  x: "一月,二月,三月,四月,五月,六月,七月,八月,九月,十月,十一月,十二月",\n'
    '  y: "12,31,28,45,52,38,17,25,33,48,41,29",\n'
    "}"
)

spec = importlib.util.spec_from_file_location("canvas_kind", ROOT + r"\tools\canvas_kind.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

CK = mod.collect(chart_spec=[CHART_SPEC, CHART_SPEC2])
out = {"ok": CK.get("ok"), "why": CK.get("why"), "tags": sorted((CK.get("screens") or {}).keys())}
scr = {}
for tag, s in (CK.get("screens") or {}).items():
    if not tag.startswith("CHART"):
        continue
    per = s.get("per") or []
    keep = []
    for p in per:
        if p.get("cov", 0) < 0.9:
            continue
        keep.append({k: p.get(k) for k in
                     ("id", "kind", "role", "x", "y", "w", "h", "val", "cov",
                      "inkH", "top", "bot", "inkWi", "bl", "br", "avg")})
    scr[tag] = {"W": s.get("W"), "H": s.get("H"), "sc": s.get("sc"), "per": keep}
out["screens"] = scr

io.open(ROOT + r"\.csiv\_probe_am.json", "w", encoding="utf-8", newline="\n").write(
    json.dumps(out, ensure_ascii=False, indent=1))

print("ok", out["ok"], "why", out["why"])
print("tags", out["tags"])
for tag, s in scr.items():
    bars = [p for p in s["per"] if p["role"] == "bar"]
    lx = [p for p in s["per"] if p["role"] == "labelX"]
    print(tag, "W,H,sc", s["W"], s["H"], s["sc"], "bars", len(bars), "lx", len(lx))
    print("  bar x/w:", [(p["x"], p["w"]) for p in bars][:4])
    print("  lx  x/w:", [(p["x"], p["w"]) for p in lx])
