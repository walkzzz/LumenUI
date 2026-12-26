# -*- coding: utf-8 -*-
"""从审计表里挑下一条：按「语料里真的被写了」的次数排序 BLIND 字段。"""
import io
import json
import os
import re

ROOT = r"D:\forMoonbit365\LumenUI"
d = json.load(io.open(os.path.join(ROOT, ".csiv/audit_m2r.json"), encoding="utf-8"))
rows = [r for r in d["rows"] if str(r.get("status", "")).upper() == "BLIND"]

# 统计 11 屏源里每个「组件.字段」出现的次数
srcs = []
sd = os.path.join(ROOT, "probe/lumen-lab/assets/screens_lumen")
for fn in sorted(os.listdir(sd)):
    if fn.endswith(".lumen"):
        srcs.append((fn, io.open(os.path.join(sd, fn), encoding="utf-8").read()))

def count(field):
    # field 形如 "Tabs.active"
    if "." not in field:
        return 0
    comp, f = field.split(".", 1)
    if f == "*":
        return 0
    n = 0
    for _, s in srcs:
        for line in s.splitlines():
            if line.strip().startswith(comp + " {") and re.search(r"[{,]\s*" + re.escape(f) + r"\s*:", line):
                n += 1
    return n

out = []
for r in rows:
    f = (r.get("kind") or "") + "." + (r.get("field") or "")
    out.append((count(f), f, r.get("status"), (r.get("at") or "")[:30]))
out.sort(key=lambda t: (-t[0], t[1]))
for n, f, st, at in out:
    print("%3d  %-22s at=%s" % (n, f, at))
print("\n合计 BLIND", len(rows))
