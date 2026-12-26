#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CR-006：给 schema 加 TextField（value/placeholder/max_chars/on_change）与 Text.text_from。

幂等：重复运行不会重复插入。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "schema" / "lumen-schema.json"

doc = json.loads(SRC.read_text(encoding="utf-8"))
comps = doc["components"]
names = [c["name"] for c in comps]

if "TextField" not in names:
    comps.append({
        "name": "TextField",
        "fields": [
            {"name": "value", "kind": "KStr"},
            {"name": "placeholder", "kind": "KStr"},
            {"name": "max_chars", "kind": "KInt", "lo": 0, "hi": 512},
            {"name": "on_change", "kind": "KBind"},
        ],
    })

text = next(c for c in comps if c["name"] == "Text")
if not any(f["name"] == "text_from" for f in text["fields"]):
    text["fields"].append({"name": "text_from", "kind": "KBind"})

# 键序稳定：顶层键原序写回
SRC.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"status": "ok", "components": len(comps),
                  "names": [c["name"] for c in comps][-3:]}, ensure_ascii=False))
