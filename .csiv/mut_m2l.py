#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-L 变异检验：每处变异必须被某道门禁抓到（CAUGHT），否则判据是假的。

MUT-1  mark_checked 恒 false   —— state 里有 checked 段也不标，20a 的 on=true 必须红
MUT-2  mark_checked 恒 true    —— 关着的开关被画成开，20a 的「差异键恰好 on」必须红
MUT-3  init_checked 不折声明   —— render 首帧 state 不带 checked，20b 必须红
MUT-4  dispatch 不自动翻转     —— 点一下 handled=false，20c 必须红（本段的核心能力）
MUT-5  未知段丢弃             —— `foo=bar` 被吞，20e/20f 必须红
MUT-6  encode 不写 checked 段  —— 翻转结果写不出去，20c 必须红
"""
import os
import shutil
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
LAYOUT = os.path.join(LM, "layout.mbt")
EVENT = os.path.join(LM, "event.mbt")

MUTS = [
    ("MUT-1 mark_checked 恒 false", LAYOUT,
     "      on = in_list_of(checked, b.id)", "      on = false"),
    ("MUT-2 mark_checked 恒 true", LAYOUT,
     "      on = in_list_of(checked, b.id)", "      on = true"),
    ("MUT-3 init_checked 不折声明", EVENT,
     "    if on {\n      out.push(n.id)\n    }", "    if false {\n      out.push(n.id)\n    }"),
    ("MUT-4 dispatch 不自动翻转", EVENT,
     '      if hkind == "Checkbox" || hkind == "Switch" {', "      if false {"),
    ("MUT-5 未知段丢弃", EVENT,
     "            unknown.push(s)", "            let _ = s"),
    ("MUT-6 encode 不写 checked", EVENT,
     '    s = s + "checked=" + join_list(st.checked)\n', ""),
]

REBUILD = [["moon", "build", "--target", "js", "--release"],
           ["moon", "build", "--target", "native", "--release"]]

GATES = [
    ("check_api", ["node", os.path.join(ROOT, "tools", "check_api.mjs")]),
    ("moon test", ["moon", "test"], LM),
]


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def rebuild(path):
    if not path.startswith(LM):
        return
    for cmd in REBUILD:
        run(cmd, LM)
    shutil.copy2(os.path.join(LM, "_build", "js", "release", "build", "cmd", "api", "api.js"),
                 os.path.join(ROOT, "assets", "render", "lumen_api.js"))


def first_red(txt, tag):
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith("FAIL") or s.startswith("[FAIL]") or "FAILED" in s or s.startswith("Error: ["):
            return s[:160]
    return "(未找到红行)"


def main():
    report = []
    for name, path, old, new in MUTS:
        src = open(path, encoding="utf-8").read()
        if old not in src:
            report.append((name, "SKIP", f"锚点未找到：{old[:40]!r}"))
            continue
        shutil.copy2(path, path + ".bak")
        try:
            open(path, "w", encoding="utf-8", newline="\n").write(src.replace(old, new, 1))
            # E62：变异必须穿过「构建」这道门——check_api 读的是产物，不重建就看不见。
            rebuild(path)
            verdict, detail = "MISSED", ""
            for entry in GATES:
                gname, cmd = entry[0], entry[1]
                cwd = entry[2] if len(entry) > 2 else ROOT
                rc, out = run(cmd, cwd)
                if rc != 0:
                    verdict = "CAUGHT"
                    detail = f"{gname}: {first_red(out, gname)}"
                    break
            if verdict == "MISSED":
                detail = "两道门禁全绿 —— 这处变异没有判据守"
            report.append((name, verdict, detail))
        finally:
            shutil.move(path + ".bak", path)
            rebuild(path)

    print("=== M2-L 变异检验 ===")
    for name, verdict, detail in report:
        print(f"[{verdict}] {name}")
        print(f"        {detail}")
    caught = sum(1 for _, v, _ in report if v == "CAUGHT")
    print(f"\nCAUGHT {caught}/{len(report)}")
    return 0 if caught == len(report) else 3


if __name__ == "__main__":
    sys.exit(main())
