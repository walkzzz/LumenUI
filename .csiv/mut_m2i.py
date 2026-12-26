"""M2-I 变异检验：三处变异，跑 moon test + check_api.mjs，任一处没红就是判据不够硬。

用法：python .csiv/mut_m2i.py
纪律：每处变异前备份、结束后还原并重建产物，绝不把变异体留在盘上。
"""
import os
import shutil
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
LIB = os.path.join(ROOT, "probe", "lumen-moon")
CHECK = os.path.join(LIB, "check.mbt")
API_JS = os.path.join(LIB, "_build", "js", "release", "build", "cmd", "api", "api.js")
API_DST = os.path.join(ROOT, "assets", "render", "lumen_api.js")

GUARD = "nd.parent != \"\" && selected_true(nd) && in_list(sel_groups, nd.parent)"
MSG_OLD = (
    '"父级 `\\{nd.parent}` 下已有 selected:true 的 `\\{owner_of(sel_owner, nd.parent)}`，'
    "同一组只能有一个选中项\""
)
MSG_NEW = '"父级 `\\{nd.parent}` 下已有 selected:true 的项，同一组只能有一个选中项"'

MUTS = [
    ("MUT-1 放行：组检查恒 false（等于没做互斥）", GUARD, 'nd.parent != "" && selected_true(nd) && false'),
    ("MUT-2 收过头：组检查恒 true（同父第一个也被拒）", GUARD, 'nd.parent != "" && selected_true(nd) && true'),
    ("MUT-3 诊断说不清：msg 里去掉占位者 id", MSG_OLD, MSG_NEW),
]


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def rebuild():
    rc, _ = run("moon build --target js --release", LIB)
    if rc != 0:
        return False
    shutil.copyfile(API_JS, API_DST)
    return True


def main():
    src = open(CHECK, encoding="utf-8").read()
    bak = CHECK + ".mutbak"
    shutil.copyfile(CHECK, bak)
    caught_all = True
    try:
        for name, old, new in MUTS:
            if src.count(old) != 1:
                print(f"SETUP-FAIL {name}：锚点出现 {src.count(old)} 次（必须恰好 1 次）")
                caught_all = False
                continue
            open(CHECK, "w", encoding="utf-8").write(src.replace(old, new))
            if not rebuild():
                print(f"SETUP-FAIL {name}：变异体编译失败（说明这类回归已被类型系统挡住，也算一种保护）")
                open(CHECK, "w", encoding="utf-8").write(src)
                continue
            rc_t, out_t = run("moon test", LIB)
            rc_a, out_a = run("node tools/check_api.mjs", ROOT)
            red_t = rc_t != 0
            red_a = ("RESULT FAIL" in out_a) or rc_a != 0
            verdict = "CAUGHT" if (red_t and red_a) else ("HALF" if (red_t or red_a) else "SURVIVED")
            if verdict != "CAUGHT":
                caught_all = False
            tests = [l.strip() for l in out_t.splitlines() if "Total tests" in l]
            fails = [l.strip() for l in out_a.splitlines() if l.startswith("FAIL")]
            print(f"{verdict} {name}")
            print(f"  moon test : {tests[-1] if tests else '(无总行)'}")
            for f in fails[:3]:
                print(f"  gate      : {f[:150]}")
            print(f"  抓住方    : {'moon test' if red_t else '-'} / {'check_api' if red_a else '-'}")
            open(CHECK, "w", encoding="utf-8").write(src)
    finally:
        open(CHECK, "w", encoding="utf-8").write(src)
        os.remove(bak)
        rebuild()
    print("VERDICT", "ALL-CAUGHT" if caught_all else "NOT-ALL-CAUGHT")
    return 0 if caught_all else 3


sys.exit(main())
