# -*- coding: utf-8 -*-
"""新增行 ∩ 未覆盖行。"""
import io
import re
import sys
import xml.etree.ElementTree as ET

want = sys.argv[1] if len(sys.argv) > 1 else "layout.mbt"
cov_p = ".csiv/coverage.xml"

added = {}
cur = None
n = 0
for ln in io.open(".csiv/changes_m2s.diff", encoding="utf-8", errors="replace").read().splitlines():
    if ln.startswith("+++ b/"):
        cur = ln[6:].strip()
        continue
    if not cur or not cur.endswith(want):
        continue
    m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)", ln)
    if m:
        n = int(m.group(1)) - 1
        continue
    if ln.startswith("+") and not ln.startswith("+++"):
        n += 1
        added[n] = ln[1:].rstrip()

cov = {}
for cls in ET.parse(cov_p).getroot().iter("class"):
    fn = (cls.get("filename") or "").replace("\\", "/")
    if fn.endswith(want):
        cov = {int(l.get("number")): int(l.get("hits", "0")) for l in cls.iter("line")}

meas = [k for k in added if k in cov]
miss = sorted(k for k in meas if cov[k] == 0)
print(f"{want}: 新增可测 {len(meas)}，未覆盖 {len(miss)}")
for k in miss:
    print(f"  {k}: {added[k][:100]}")
