#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""M2-V 覆盖率采集：js 段 + wasm-gc 段，两段分别 report 后合并。"""
import os
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
PM = os.path.join(ROOT, "probe", "lumen-moon")


def run(args, cwd=PM):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    tail = "\n".join([l for l in out.splitlines() if l.strip()][-3:])
    print("  rc=%d  %s" % (r.returncode, tail.replace("\n", " | ")[:200]))
    return r.returncode


for target, out in [("js", "coverage_js.xml"), ("wasm-gc", "coverage_wg.xml")]:
    print("== %s ==" % target)
    run(["moon", "clean"])
    rc = run(["moon", "test", "--target", target, "--enable-coverage"])
    if rc != 0:
        sys.exit(1)
    run(["moon", "coverage", "report", "-f", "cobertura", "-o",
         os.path.join(ROOT, ".csiv", out)])

print("== merge ==")
rc = run([sys.executable, os.path.join(ROOT, "tools", "merge_coverage.py"),
          "-o", os.path.join(ROOT, ".csiv", "coverage.xml"),
          os.path.join(ROOT, ".csiv", "coverage_js.xml"),
          os.path.join(ROOT, ".csiv", "coverage_wg.xml")], cwd=ROOT)
sys.exit(rc)
