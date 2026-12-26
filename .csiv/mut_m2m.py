#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-M 变异检验（单次一个变异，前台跑）。

用法：python .csiv/mut_m2m.py <1..7>

沿用 M2-L 的三条纪律（E62/E67）：
1. 带编号、一次一处、前台串行——任何一次被超时打断都不会让源码停在变异态；
2. 原文只进内存，不写 .bak（后台沙箱会吞 .bak，M2-L 踩过）；
3. finally 必恢复并重建产物——变异落在 probe 下时 check_api 看不见，除非重建。
"""
import io
import os
import shutil
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
LM = os.path.join(ROOT, "probe", "lumen-moon")
LAYOUT = os.path.join(LM, "layout.mbt")
EVENT = os.path.join(LM, "event.mbt")
SCHEMA = os.path.join(ROOT, "schema", "lumen-schema.json")

MUTS = {
    1: ("MUT-1 mark_enabled 恒 true", LAYOUT,
        '      en = !in_list_of(disabled, b.id)', "      en = true"),
    2: ("MUT-2 mark_enabled 恒 false", LAYOUT,
        '      en = !in_list_of(disabled, b.id)', "      en = false"),
    3: ("MUT-3 init_disabled 不折声明", EVENT,
        "    if off {\n      out.push(n.id)\n    }", "    if false {\n      out.push(n.id)\n    }"),
    4: ("MUT-4 on_change 不执行", EVENT,
        "          let (cok, craw) = apply_action(nodes, ocv, st_after_toggle)", "          let (cok, craw) = (false, st_after_toggle)"),
    5: ("MUT-5 on_change 用翻转前的状态", EVENT,
        "          let (cok, craw) = apply_action(nodes, ocv, st_after_toggle)", "          let (cok, craw) = apply_action(nodes, ocv, st)"),
    6: ("MUT-6 disable 动词不校验 kind", EVENT,
        '    if !exists || !is_able {', "    if !exists {"),
    7: ("MUT-7 schema 撤掉 Checkbox/Switch 的 enabled", SCHEMA,
        '"name": "enabled",\n          "kind": "KBool"', '"name": "enabled_a",\n          "kind": "KBool"'),
}


def selfheal():
    """启动自检：上一次运行若被外部 kill（finally 没跑到），源码会停在变异态。

    这里逐个检查「变异体在、原串不在」的文件，就地反向替换恢复。
    为什么不用 git checkout：工作区有大量未提交的正常改动（本段全部代码），
    checkout 会把它们一起丢掉——M2-L 那次就是靠 .bak 恢复，这次靠反向替换，都不碰别的。
    """
    healed = []
    for k in sorted(MUTS):
        name, path, old, new = MUTS[k]
        src = io.open(path, encoding="utf-8").read()
        if new in src and old not in src:
            io.open(path, "w", encoding="utf-8", newline="\n").write(src.replace(new, old, 1))
            healed.append(f"MUT-{k}")
    if healed:
        print(f"[SELFHEAL] 恢复残留变异：{', '.join(healed)}")
        if "MUT-7" in healed:
            run(["python", os.path.join(ROOT, "tools", "gen_schema.py")], ROOT)
        rebuild()
    return healed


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
    selfheal()
    name, path, old, new = MUTS[idx]
    src = io.open(path, encoding="utf-8").read()
    if old not in src:
        print(f"[SKIP] {name}：锚点未找到 {old[:50]!r}")
        return 3
    verdict, detail = "MISSED", ""
    try:
        mutated = src.replace(old, new, 1)
        io.open(path, "w", encoding="utf-8", newline="\n").write(mutated)
        if idx == 7:
            # schema 变异：必须重生成 schema_gen.mbt，否则库侧根本没变
            rc, out = run(["python", os.path.join(ROOT, "tools", "gen_schema.py")], ROOT)
            if rc != 0:
                verdict, detail = "CAUGHT", f"gen_schema 拒绝: {first_red(out)}"
        if verdict != "CAUGHT":
            rebuild()
            rc, out = run(["node", os.path.join(ROOT, "tools", "check_api.mjs")], ROOT)
            if rc != 0:
                verdict, detail = "CAUGHT", f"check_api: {first_red(out)}"
            else:
                rc, out = run(["moon", "test"], LM)
                if rc != 0:
                    verdict, detail = "CAUGHT", f"moon test: {first_red(out)}"
    finally:
        io.open(path, "w", encoding="utf-8", newline="\n").write(src)
        if idx == 7:
            run(["python", os.path.join(ROOT, "tools", "gen_schema.py")], ROOT)
        rebuild()
    print(f"[{verdict}] {name}")
    print(f"        {detail or '两道门禁全绿 —— 这处变异没有判据守'}")
    return 0 if verdict == "CAUGHT" else 2


if __name__ == "__main__":
    sys.exit(main())
