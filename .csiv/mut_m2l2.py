#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-L 变异检验（单次一个变异，前台跑）。

用法：python .csiv/mut_m2l2.py <1..6>

为什么带编号：把六处变异拆成六次调用，任何一次被超时打断都不会让源码
停在变异态（脚本 finally 用内存里的原文恢复，不写 .bak 文件——后台沙箱会吞掉 .bak）。

E62：变异落在 probe/lumen-moon 下时先重建两 target 再拷产物，否则 check_api 看不见。
"""
import os
import shutil
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
LAYOUT = os.path.join(LM, "layout.mbt")
EVENT = os.path.join(LM, "event.mbt")

MUTS = {
    1: ("MUT-1 mark_checked 恒 false", LAYOUT,
        "      on = in_list_of(checked, b.id)", "      on = false"),
    2: ("MUT-2 mark_checked 恒 true", LAYOUT,
        "      on = in_list_of(checked, b.id)", "      on = true"),
    3: ("MUT-3 init_checked 不折声明", EVENT,
        "    if on {\n      out.push(n.id)\n    }", "    if false {\n      out.push(n.id)\n    }"),
    4: ("MUT-4 dispatch 不自动翻转", EVENT,
        '      if hkind == "Checkbox" || hkind == "Switch" {', "      if false {"),
    5: ("MUT-5 未知段丢弃", EVENT,
        "            unknown.push(s)", "            let _ = s"),
    6: ("MUT-6 encode 不写 checked", EVENT,
        '    s = s + "checked=" + join_list(st.checked)\n', ""),
}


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
    idx = int(sys.argv[1])
    name, path, old, new = MUTS[idx]
    src = open(path, encoding="utf-8").read()   # 原文进内存，恢复只用它
    if old not in src:
        print(f"[SKIP] {name}：锚点未找到 {old[:40]!r}")
        return 3
    verdict, detail = "MISSED", ""
    try:
        open(path, "w", encoding="utf-8", newline="\n").write(src.replace(old, new, 1))
        rebuild()
        # 先跑读产物的那道门（快），它全绿才轮到 moon test
        rc, out = run(["node", os.path.join(ROOT, "tools", "check_api.mjs")], ROOT)
        if rc != 0:
            verdict, detail = "CAUGHT", f"check_api: {first_red(out)}"
        else:
            rc, out = run(["moon", "test"], LM)
            if rc != 0:
                verdict, detail = "CAUGHT", f"moon test: {first_red(out)}"
    finally:
        open(path, "w", encoding="utf-8", newline="\n").write(src)  # 内存恢复，最稳
        rebuild()
    print(f"[{verdict}] {name}")
    print(f"        {detail or '两道门禁全绿 —— 这处变异没有判据守'}")
    return 0 if verdict == "CAUGHT" else 2


if __name__ == "__main__":
    sys.exit(main())
