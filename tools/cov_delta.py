#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""变更行覆盖率 c：本次改动的**可测行**里有多少被执行到。

口径（沿用 M2-L 的手算方式，这里固化成脚本，免得每段临时拼）：
1. 从 `git diff` 的 unified diff 里取每个 .mbt / .mjs / .py 的**新增行号**（+ 行）；
2. 用 cobertura 的 `<line hits=...>` 判断该行是否「可测」（出现在报告里）与「被覆盖」（hits>0）；
3. c = 被覆盖的可测行 / 全部可测行；不在报告里的新增行（注释、空行、非 moon 文件）不计入分母，
   但要单独报出「有多少新增行落在采不到的位置」——那是测量的边界，不是覆盖率。

用法：
  python tools/cov_delta.py --diff .csiv/changes_m2m.diff --coverage .csiv/coverage.xml
"""
import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET


def parse_diff(path):
    """回 {相对路径: set(新增行号)}，路径分隔符统一成 /。"""
    added = {}
    cur = None
    newno = 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            if ln.startswith("+++ "):
                p = ln[4:].strip()
                if p.startswith("b/"):
                    p = p[2:]
                cur = p.replace("\\", "/") if p != "/dev/null" else None
                if cur:
                    added.setdefault(cur, set())
                newno = 0
                continue
            m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", ln)
            if m:
                newno = int(m.group(1)) - 1
                continue
            if cur is None or ln.startswith("---"):
                continue
            if ln.startswith("+"):
                newno += 1
                added[cur].add(newno)
            elif ln.startswith("-"):
                pass
            elif ln.startswith(" ") or ln.strip() == "":
                newno += 1
    return added


def parse_cov(path):
    """回 {相对路径: {行号: hits}}。"""
    out = {}
    root = ET.parse(path).getroot()
    for cls in root.iter("class"):
        fn = (cls.get("filename") or "").replace("\\", "/")
        d = out.setdefault(fn, {})
        for l in cls.iter("line"):
            try:
                d[int(l.get("number"))] = int(l.get("hits") or 0)
            except (TypeError, ValueError):
                pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diff", required=True)
    ap.add_argument("--coverage", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    added = parse_diff(a.diff)
    cov = parse_cov(a.coverage)

    total_added = sum(len(v) for v in added.values())
    measurable = 0
    covered = 0
    per_file = []
    misses = []
    for fn in sorted(added):
        lines = added[fn]
        d = cov.get(fn, {})
        m = [n for n in lines if n in d]
        c = [n for n in m if d[n] > 0]
        measurable += len(m)
        covered += len(c)
        per_file.append({
            "file": fn,
            "added": len(lines),
            "measurable": len(m),
            "covered": len(c),
            "uncovered": sorted(n for n in m if d[n] == 0),
        })
        for n in m:
            if d[n] == 0:
                misses.append(f"{fn}:{n}")

    c_rate = (covered / measurable) if measurable else None
    res = {
        "c": None if c_rate is None else round(c_rate, 4),
        "measurable": measurable,
        "covered": covered,
        "addedLines": total_added,
        "unmeasurable": total_added - measurable,
        "uncovered": misses,
        "perFile": per_file,
    }
    if a.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(f"c = {res['c']}  （{covered}/{measurable} 可测新增行；共 {total_added} 新增行，"
              f"{res['unmeasurable']} 行落在采不到的位置）")
        for f in per_file:
            if f["added"]:
                print(f"  {f['file']}: 新增 {f['added']} / 可测 {f['measurable']} / 覆盖 {f['covered']}"
                      + (f"  !! 未覆盖 {f['uncovered'][:12]}" if f["uncovered"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
