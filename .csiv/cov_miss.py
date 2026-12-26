# -*- coding: utf-8 -*-
"""列出某文件在 coverage.xml 里的未覆盖行号（用于处理「新增行没跑到」）。"""
import sys
import xml.etree.ElementTree as ET

cov = sys.argv[1] if len(sys.argv) > 1 else ".csiv/coverage.xml"
want = sys.argv[2] if len(sys.argv) > 2 else "layout.mbt"
root = ET.parse(cov).getroot()
for cls in root.iter("class"):
    fn = cls.get("filename") or ""
    if want not in fn.replace("\\", "/"):
        continue
    miss = []
    for line in cls.iter("line"):
        if int(line.get("hits", "0")) == 0:
            miss.append(int(line.get("number")))
    print(fn, "miss:", sorted(miss))
