#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-L 变异检验（在隔离副本里跑）。

为什么隔离：主仓 `D:\\forMoonbit365\\LumenUI` 同期有别的进程在改
`probe/lumen-moon/layout.mbt`（本段实测：变异脚本中断 + 另一个变异进程并发，
源码在 `on = in_list_of` / `on = false` / `on = true` 之间反复跳），
在主仓跑变异，结论会被别人的写操作污染。所以把整仓（去掉 _build/.git/.csiv）
复制到 `D:\\temp\\lumen-mut`，在副本里变异、构建、跑门禁，主仓只读。

E62：变异必须穿过构建——每次变异都重建 js 产物并拷到 `assets/render/lumen_api.js`，
否则 `check_api` 读的是上一次的残留，看不见变异。
恢复只在内存里做（不写 .bak：后台沙箱会吞掉它），整轮结束后统一重建一次。

用法：python .csiv/mut_m2l_sandbox.py
"""
import os
import shutil
import subprocess
import sys

ROOT = r"D:\temp\lumen-mut"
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


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def rebuild():
    for t in ("js", "native"):
        run(["moon", "build", "--target", t, "--release"], LM)
    shutil.copy2(os.path.join(LM, "_build", "js", "release", "build", "cmd", "api", "api.js"),
                 os.path.join(ROOT, "assets", "render", "lumen_api.js"))


def first_red(txt):
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith("FAIL") or s.startswith("[FAIL]") or "FAILED" in s:
            return s[:170]
    return "(未找到红行)"


def main():
    report = []
    for name, path, old, new in MUTS:
        src = open(path, encoding="utf-8").read()
        if old not in src:
            report.append((name, "SKIP", f"锚点未找到：{old[:40]!r}"))
            continue
        verdict, detail = "MISSED", ""
        try:
            open(path, "w", encoding="utf-8", newline="\n").write(src.replace(old, new, 1))
            rebuild()
            rc, out = run(["node", os.path.join(ROOT, "tools", "check_api.mjs")], ROOT)
            if rc != 0:
                verdict, detail = "CAUGHT", f"check_api: {first_red(out)}"
            else:
                rc, out = run(["moon", "test"], LM)
                if rc != 0:
                    verdict, detail = "CAUGHT", f"moon test: {first_red(out)}"
        finally:
            open(path, "w", encoding="utf-8", newline="\n").write(src)
        if verdict == "MISSED":
            detail = "两道门禁全绿 —— 这处变异没有判据守"
        report.append((name, verdict, detail))
        print(f"[{verdict}] {name}\n        {detail}", flush=True)

    rebuild()
    caught = sum(1 for _, v, _ in report if v == "CAUGHT")
    print(f"\nCAUGHT {caught}/{len(report)}", flush=True)
    return 0 if caught == len(report) else 3


if __name__ == "__main__":
    sys.exit(main())
