# -*- coding: utf-8 -*-
"""M2-AG 起点审计（只读）：11 屏真语料里各 kind 的分布 + canvas 侧尚无判据的证据面。

数据源 assets/render/screens.js（build_viewer 生成，gate 第 4 道保证双后端逐盒一致），
不重新渲染、不改任何文件。
"""
import io
import json
import re
from collections import Counter, defaultdict

P = r"D:\forMoonbit365\LumenUI\assets\render\screens.js"
t = io.open(P, encoding="utf-8").read()
i = t.index("[")
j = t.rindex("]")
screens = json.loads(t[i:j + 1])

kind_screens = defaultdict(Counter)
field_samples = defaultdict(list)
total = 0
for sc in screens:
    for b in sc["boxes"]:
        total += 1
        kind_screens[b["kind"]][sc["screen"]] += 1
        if b.get("prog"):
            field_samples["prog"].append((sc["screen"], b["id"], b["kind"], b["prog"]))
        if b.get("frac"):
            field_samples["frac"].append((sc["screen"], b["id"], b["kind"], b["frac"]))
        if b.get("elev") not in (None, 0):
            field_samples["elev"].append((sc["screen"], b["id"], b["kind"], b["elev"]))
        if b.get("mask"):
            field_samples["mask"].append((sc["screen"], b["id"], b["kind"]))
        if b.get("fit"):
            field_samples["fit"].append((sc["screen"], b["id"], b["kind"], b["fit"]))
        if b.get("radius") not in (None, -1, 0):
            field_samples["radius"].append((sc["screen"], b["id"], b["kind"], b["radius"]))
        if b.get("sub") or b.get("tr"):
            field_samples["subtr"].append((sc["screen"], b["id"], b["kind"], b.get("sub"), b.get("tr")))

print("屏数 %d，盒数 %d，kind 数 %d" % (len(screens), total, len(kind_screens)))
print()
print("%-14s %5s  %s" % ("kind", "盒数", "分布"))
for k, c in sorted(kind_screens.items(), key=lambda x: -sum(x[1].values())):
    print("%-14s %5d  %s" % (k, sum(c.values()), dict(c)))
print()
for f, rows in field_samples.items():
    print("--- %s：%d 处" % (f, len(rows)))
    for r in rows:
        print("   ", r)
