# -*- coding: utf-8 -*-
"""M2-AP 像素侧探针：先看读数，再写判据（据未立、数先到）。"""
import sys, json
sys.path.insert(0, r"D:\forMoonbit365\LumenUI\tools")
import canvas_kind

SCROLL = [
    {"name": "10_feed", "state": "", "tag": "FEED0", "region": {"y0": 12, "y1": 60}},
    {"name": "10_feed", "state": "scroll=feed:68", "tag": "SCROLL", "region": {"y0": 0, "y1": 12}},
    {"name": "10_feed", "state": "scroll=feed:999", "tag": "SCROLL999"},
]
r = canvas_kind.collect(scroll_spec=SCROLL)
print("ok=", r.get("ok"), "why=", r.get("why"))
for tag in ("10_feed", "FEED0", "SCROLL", "SCROLL999"):
    s = r.get("screens", {}).get(tag)
    if not s:
        print(tag, "MISSING")
        continue
    print("%-10s regionInk=%s screenInk=%s sc=%s" % (tag, s.get("regionInk"), s.get("screenInk"), s.get("sc")))
    for b in s["per"]:
        if b["id"] in ("feed", "f1", "f2", "f3", "f6"):
            print("   %-5s y=%-7s cov=%-6s ink=%-6s row1=%-6s row2=%s" %
                  (b["id"], b["y"], b["cov"], b["ink"], b.get("row1"), b.get("row2")))
