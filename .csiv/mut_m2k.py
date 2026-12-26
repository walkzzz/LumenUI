#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-K 变异检验：每处变异必须被某道门禁抓到（CAUGHT），否则判据是假的。

MUT-1  on_of 恒 true            —— 所有盒 on=true，「非开关组件恒 false」必须红
MUT-2  on_of 恒 false           —— 勾上也不生效，「控制变量只有 on 不同」必须红
MUT-3  copy_box 的 on 写常量     —— 滚动/选中重建后 on 丢失，S25b 必须红
MUT-4  Switch 绘制忽略 on       —— 「永远画成开」回归，check_paint 必须红（这是本段的核心 bug）
"""
import os
import shutil
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
LAYOUT = os.path.join(LM, "layout.mbt")
SCROLL = os.path.join(LM, "scroll.mbt")
PYPAINT = os.path.join(ROOT, "tools", "paint_layout.py")

MUTS = [
    ("MUT-1 on_of 恒 true", LAYOUT,
     "fn on_of(node : Node) -> Bool {", "fn on_of(node : Node) -> Bool {\n  return true"),
    ("MUT-2 on_of 恒 false", LAYOUT,
     'return str_field(node.fields, "checked") == "true"', 'return false'),
    ("MUT-3 copy_box 丢 on", SCROLL,
     "on: b.on", "on: false"),
    ("MUT-4 Switch 忽略 on", PYPAINT,
     "on = b.get(\"on\") is True", "on = True"),
]

REBUILD = [["moon", "build", "--target", "js", "--release"],
           ["moon", "build", "--target", "native", "--release"]]

GATES = [
    ("check_api", ["node", os.path.join(ROOT, "tools", "check_api.mjs")]),
    ("check_paint", [sys.executable, os.path.join(ROOT, "tools", "check_paint.py")]),
    ("moon test", ["moon", "test"], LM),
]


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def rebuild(path):
    """变异若落在 MoonBit 源码上，必须重建产物，否则读产物的门禁看不见变异。"""
    if not path.startswith(LM):
        return
    for cmd in REBUILD:
        run(cmd, LM)
    shutil.copy2(os.path.join(LM, "_build", "js", "release", "build", "cmd", "api", "api.js"),
                 os.path.join(ROOT, "assets", "render", "lumen_api.js"))


def first_red(txt, tag):
    for ln in txt.splitlines():
        if ln.strip().startswith("FAIL") or ln.strip().startswith("[FAIL]") or "FAILED" in ln:
            return ln.strip()[:150]
    return "(未找到红行)"


def main():
    report = []
    for name, path, old, new in MUTS:
        src = open(path, encoding="utf-8").read()
        if old not in src:
            report.append((name, "SKIP", f"锚点未找到：{old[:40]}"))
            continue
        shutil.copy2(path, path + ".bak")
        try:
            open(path, "w", encoding="utf-8").write(src.replace(old, new, 1))
            # 关键：check_api 读的是构建产物，改 MoonBit 源码不重建，门禁根本看不见变异。
            # M2-J 学的纪律在这里再确认一次——变异必须穿过「构建」这道真实的门。
            rebuild(path)
            verdict, detail = "MISSED", ""
            for gname, cmd, *cwd in GATES:
                rc, out = run(cmd, cwd[0] if cwd else ROOT)
                if rc != 0:
                    verdict = "CAUGHT"
                    detail = f"{gname}: {first_red(out, gname)}"
                    break
            if verdict == "MISSED":
                detail = "三道门禁全绿 —— 这处变异没有判据守"
            report.append((name, verdict, detail))
        finally:
            shutil.move(path + ".bak", path)
            rebuild(path)

    print("=== M2-K 变异检验 ===")
    for name, verdict, detail in report:
        print(f"[{verdict}] {name}")
        print(f"        {detail}")
    caught = sum(1 for _, v, _ in report if v == "CAUGHT")
    print(f"\nCAUGHT {caught}/{len(report)}")
    return 0 if caught == len(report) else 3


if __name__ == "__main__":
    sys.exit(main())
