#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把多份 cobertura 覆盖率报告并起来。

为什么需要：MoonBit 的覆盖率计数文件是**按 build 累积**的（`_build/moonbit_coverage_*.txt`）。
`moon test` 默认不收 foreign_library 包（M1-A 实测 42 vs 46），所以本项目必须跑两段：
先全量、再 `-p cmd/api`。两段会产生不同 build 的计数文件，放进同一次 `moon coverage report`
会报 `counter length mismatch ... remove stale coverage outputs` —— 这条错误被重定向吞掉时，
报告会**静默产出残缺结果**（M2-A 实测：`event.mbt` 整个类都不在里面，cΔ 被算成 0.67 而不是 1.0）。

所以规矩是：**每次 report 前先清掉旧计数文件，两段各自出一份 xml，再在这里并按行取「或」**。

用法：
  python tools/merge_coverage.py -o .csiv/coverage.xml .csiv/cov_lib.xml .csiv/cov_api.xml
"""
import sys
import xml.etree.ElementTree as ET


PREFIX = "probe/lumen-moon/"


def norm_name(name):
    """MoonBit 报出来的文件名是相对模块根的（`event.mbt` / `cmd\\api\\api.mbt`），
    而 diff 里的路径是相对项目根的（`probe/lumen-moon/event.mbt`）。
    不统一就永远匹配不上——度量会如实回 c=null，看起来像「没有可判定行」。"""
    n = name.replace("\\\\", "/").lstrip("./")
    if not n.startswith(PREFIX):
        n = PREFIX + n
    return n


def load(path):
    tree = ET.parse(path)
    cov = {}
    for cls in tree.iter("class"):
        name = norm_name(cls.get("filename"))
        lines = cov.setdefault(name, {})
        for ln in cls.iter("line"):
            n = int(ln.get("number"))
            hit = int(ln.get("hits") or 0)
            lines[n] = max(lines.get(n, 0), hit)
    return cov


def main(argv):
    out = ".csiv/coverage.xml"
    inputs = []
    i = 0
    while i < len(argv):
        if argv[i] == "-o":
            out = argv[i + 1]
            i += 2
        else:
            inputs.append(argv[i])
            i += 1
    if not inputs:
        print("usage: merge_coverage.py -o out.xml in1.xml [in2.xml ...]")
        return 2

    merged = {}
    for p in inputs:
        for fname, lines in load(p).items():
            dst = merged.setdefault(fname, {})
            for n, hit in lines.items():
                dst[n] = max(dst.get(n, 0), hit)

    root = ET.Element("coverage")
    srcs = ET.SubElement(root, "sources")
    ET.SubElement(srcs, "source").text = "."
    pkgs = ET.SubElement(root, "packages")
    pkg = ET.SubElement(pkgs, "package", {"name": "merged"})
    classes = ET.SubElement(pkg, "classes")
    total = covered = 0
    for fname in sorted(merged):
        cls = ET.SubElement(classes, "class", {"filename": fname})
        lines_el = ET.SubElement(cls, "lines")
        for n in sorted(merged[fname]):
            hit = merged[fname][n]
            total += 1
            if hit > 0:
                covered += 1
            ET.SubElement(lines_el, "line", {"number": str(n), "hits": str(hit)})
    root.set("lines-valid", str(total))
    root.set("lines-covered", str(covered))
    ET.ElementTree(root).write(out, encoding="utf-8", xml_declaration=True)
    print(f"merged {len(inputs)} 份 -> {out}（{len(merged)} 个文件 / {covered}/{total} 行已覆盖）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

