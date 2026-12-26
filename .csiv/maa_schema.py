# -*- coding: utf-8 -*-
"""M2-AA：schema/lumen-schema.json 里 `Tabs` 进 containers，version → 1.29.0。
幂等；顺带打印改前改后，便于对照。"""
import io
import json
import os

P = r"D:\forMoonbit365\LumenUI\schema\lumen-schema.json"
raw = io.open(P, "r", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
doc = json.loads(raw)

print("before: version=%s containers=%s" % (doc["version"], doc["containers"]))
if "Tabs" not in doc["containers"]:
    doc["containers"].append("Tabs")
doc["version"] = "1.29.0"
print("after : version=%s containers=%s" % (doc["version"], doc["containers"]))

out = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
if crlf:
    out = out.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(out)
print("written")
