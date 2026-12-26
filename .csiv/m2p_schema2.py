# -*- coding: utf-8 -*-
import json

p = r"D:\forMoonbit365\LumenUI\schema\lumen-schema.json"
d = json.load(open(p, encoding="utf-8"))
comps = d["components"]
print("n comps:", len(comps), "sample keys:", list(comps[0].keys()))
for c in comps:
    name = c.get("name") or c.get("kind") or c.get("id")
    if name in ("Slider", "ProgressBar", "TextField"):
        print(f"\n== {name} ==")
        print(json.dumps(c, ensure_ascii=False, indent=1)[:1600])
print("\nnames:", [c.get("name") or c.get("kind") for c in comps])
