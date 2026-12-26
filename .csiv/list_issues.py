# -*- coding: utf-8 -*-
"""列出台账条目：id 尾 8 位 / severity / stage / status / summary。"""
import json
import io

rows = []
with io.open(r"D:\forMoonbit365\LumenUI\.csiv\issues.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))

print("total", len(rows))
for i, r in enumerate(rows, 1):
    print("%3d %s %-6s %-9s %-8s %s" % (
        i,
        r.get("id", "")[-8:],
        (r.get("severity") or "")[:6],
        (r.get("stage") or "")[:9],
        (r.get("status") or "")[:8],
        (r.get("summary") or "")[:95],
    ))
