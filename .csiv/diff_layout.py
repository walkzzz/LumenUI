# -*- coding: utf-8 -*-
"""逐盒比较 layout_*.json 的 git 版与工作区版，只打印变化的盒与字段。"""
import io
import json
import os
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
os.chdir(ROOT)

names = sorted(n for n in os.listdir("assets/render")
               if n.startswith("layout_") and n.endswith(".json"))

def old_of(name):
    try:
        s = subprocess.run(["git", "show", "HEAD:assets/render/" + name],
                           capture_output=True, check=True).stdout.decode("utf-8")
        return json.loads(s)
    except Exception:
        return None

total = 0
for n in names:
    new = json.load(io.open(os.path.join("assets/render", n), encoding="utf-8"))
    old = old_of(n)
    if old is None:
        print(n, "（无 git 版，跳过）")
        continue
    ob = {b["id"]: b for b in (old.get("boxes") or old if isinstance(old, list) else old["boxes"])}
    nb = {b["id"]: b for b in (new.get("boxes") or new if isinstance(new, list) else new["boxes"])}
    diffs = []
    for bid in nb:
        a, b = ob.get(bid), nb[bid]
        if a is None:
            diffs.append((bid, "新盒", None))
            continue
        for k in ("x", "y", "w", "h"):
            if a.get(k) != b.get(k):
                diffs.append((bid, k, (a.get(k), b.get(k))))
    if diffs:
        total += len(diffs)
        print("==", n, "盒数", len(nb))
        for bid, k, v in diffs:
            print("   %-14s %-3s %s" % (bid, k, v))
print("\n变化字段数", total)
