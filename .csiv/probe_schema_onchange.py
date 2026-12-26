# -*- coding: utf-8 -*-
"""查 schema 里哪些组件带 on_change，以及 enable/disable 类字段的分布。"""
import io
import json

d = json.load(io.open(r"D:\forMoonbit365\LumenUI\schema\lumen-schema.json", encoding="utf-8"))
print("顶层键：", list(d.keys()))
comps = d["components"]
print("组件数：", len(comps), type(comps))
first = comps[0] if isinstance(comps, list) else None
print("首项：", json.dumps(first, ensure_ascii=False)[:300])
