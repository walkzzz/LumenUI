# -*- coding: utf-8 -*-
"""M2-E 步骤 1：schema 加 TextField.secure（KBool），并同步契约到 1.7.0。"""
import json
import pathlib

root = pathlib.Path(r"D:\forMoonbit365\LumenUI")

# --- 1) lumen-schema.json ---
sp = root / "schema" / "lumen-schema.json"
doc = json.loads(sp.read_text(encoding="utf-8"))
tf = [c for c in doc["components"] if c["name"] == "TextField"][0]
names = [f["name"] for f in tf["fields"]]
if "secure" not in names:
    tf["fields"].append({"name": "secure", "kind": "KBool"})
sp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

total = sum(len(c["fields"]) for c in doc["components"]) + sum(len(doc["common"]), )
print("TextField fields:", [f["name"] for f in tf["fields"]])
print("components:", len(doc["components"]))

# --- 2) api-contract.json ---
cp = root / "schema" / "api-contract.json"
a = json.loads(cp.read_text(encoding="utf-8"))
a["apiVersion"] = "1.7.0"
a["renderShape"]["boxes"] = (
    "array<{id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec}>"
)
rules = a.get("inputRules", [])
add = "secure 只改显示文本（按码点掩成 •），不改状态串里的明文，也不改几何"
if add not in rules:
    rules.append(add)
a["inputRules"] = rules
cp.write_text(json.dumps(a, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("apiVersion:", a["apiVersion"], "inputRules:", len(rules))
