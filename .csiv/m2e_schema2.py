# -*- coding: utf-8 -*-
"""M2-E 步骤 1b：契约升 1.7.0（renderShape 加 sec、inputRules 加掩码口径）。"""
import json
import pathlib

root = pathlib.Path(r"D:\forMoonbit365\LumenUI")
sp = root / "schema" / "lumen-schema.json"
doc = json.loads(sp.read_text(encoding="utf-8"))
fields_total = sum(len(c["fields"]) for c in doc["components"]) + len(doc["common"])
print("fields total (components+common) =", fields_total)

cp = root / "schema" / "api-contract.json"
a = json.loads(cp.read_text(encoding="utf-8"))
a["apiVersion"] = "1.7.0"
a["renderShape"]["boxes"] = (
    "array<{id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec}>"
)
rules = list(a.get("inputRules", []))
add = "secure 只改显示文本（按码点掩成 •），不改状态串里的明文，也不改几何"
if add not in rules:
    rules.append(add)
a["inputRules"] = rules
cp.write_text(json.dumps(a, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("apiVersion:", a["apiVersion"], "inputRules:", len(rules))

m = root / "schema" / "manifest.json"
if m.exists():
    print("manifest keys:", list(json.loads(m.read_text(encoding="utf-8")).keys()))
