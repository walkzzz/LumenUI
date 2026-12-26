# -*- coding: utf-8 -*-
"""核实 MUT-7：schema 撤掉 Checkbox/Switch 的 enabled 后，到底是哪道门红了、红在哪一行。

不许「脚本崩了也算抓」——判据必须给出确定的红行（E67）。
"""
import io
import subprocess
import shutil
import os

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
SCHEMA = os.path.join(ROOT, "schema", "lumen-schema.json")

src = io.open(SCHEMA, encoding="utf-8").read()
mut = src.replace('"name": "enabled",\n          "kind": "KBool"',
                  '"name": "enabled_a",\n          "kind": "KBool"')
assert mut != src


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


try:
    io.open(SCHEMA, "w", encoding="utf-8", newline="\n").write(mut)
    rc, out = run(["python", os.path.join(ROOT, "tools", "gen_schema.py")], ROOT)
    print("gen_schema rc=", rc, out.strip()[:200])
    for t in ("js", "native"):
        run(["moon", "build", "--target", t, "--release"], LM)
    shutil.copy2(os.path.join(LM, "_build", "js", "release", "build", "cmd", "api", "api.js"),
                 os.path.join(ROOT, "assets", "render", "lumen_api.js"))
    rc, out = run(["node", os.path.join(ROOT, "tools", "check_api.mjs")], ROOT)
    print("=== check_api rc=", rc)
    lines = out.splitlines()
    reds = [l for l in lines if l.strip().startswith("FAIL")]
    print("红行数", len(reds))
    for l in reds[:6]:
        print("  ", l.strip()[:200])
    if not reds:
        print("--- 尾部 ---")
        for l in lines[-14:]:
            print("  ", l[:200])
    rc2, out2 = run(["moon", "test"], LM)
    print("=== moon test rc=", rc2)
    reds2 = [l.strip() for l in out2.splitlines() if "FAILED" in l or l.strip().startswith("[") and "failed:" in l]
    for l in reds2[:6]:
        print("  ", l[:200])
    for l in out2.splitlines():
        if l.startswith("Total tests"):
            print("  ", l)
finally:
    io.open(SCHEMA, "w", encoding="utf-8", newline="\n").write(src)
    run(["python", os.path.join(ROOT, "tools", "gen_schema.py")], ROOT)
    for t in ("js", "native"):
        run(["moon", "build", "--target", t, "--release"], LM)
    shutil.copy2(os.path.join(LM, "_build", "js", "release", "build", "cmd", "api", "api.js"),
                 os.path.join(ROOT, "assets", "render", "lumen_api.js"))
    print("已恢复")
