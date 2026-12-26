# -*- coding: utf-8 -*-
"""列 schema 里带 on_change / on_* 的组件，以及能改别的组件状态的动作型字段。"""
import io
import json

d = json.load(io.open(r"D:\forMoonbit365\LumenUI\schema\lumen-schema.json", encoding="utf-8"))
for c in d["components"]:
    names = [f["name"] for f in c["fields"]]
    hits = [n for n in names if n.startswith("on_") or n in ("active", "enabled", "checked", "on", "value")]
    if hits:
        print(f'{c["name"]:14s} {hits}')
print()
print("containers:", d["containers"])
print("common:", [f["name"] for f in d["common"]])
