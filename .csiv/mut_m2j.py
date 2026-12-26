"""M2-J 变异检验：把「禁用挡住事件」的四个关键点各打断一次，看门禁/用例是否抓得住。

MUT-1  dispatch 里去掉 `!b.en` 判断        -> 禁用按钮照旧执行（18a/S24 必须红）
MUT-2  遇禁用节点不 return，继续往上找      -> 事件漏给父容器（18c/S24c 必须红）★最危险
MUT-3  enabled_of 恒 true                   -> enabled:false 失效（18a/S23 必须红）
MUT-4  copy_box 的 en 写成常量 true         -> 滚动后禁用态丢失（S23b 必须红）

用法：python .csiv/mut_m2j.py
每个变异：改 -> moon test + check_api -> 还原 -> 报告 CAUGHT/SURVIVED。
"""
import io
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MB = ROOT / "probe" / "lumen-moon"
EVENT = MB / "event.mbt"
LAYOUT = MB / "layout.mbt"
SCROLL = MB / "scroll.mbt"


def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", shell=False)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def tests_green():
    rc1, out1 = run(["moon", "test"], MB)
    rc2, out2 = run(["moon", "test", "-p", "cmd/api"], MB)
    return rc1 == 0 and rc2 == 0, out1 + out2


def api_green():
    # 变异后必须重编 js 才能让 check_api 看到新逻辑
    run(["moon", "build", "--target", "js", "--release"], MB)
    src = MB / "_build/js/release/build/cmd/api/api.js"
    dst = ROOT / "assets/render/lumen_api.js"
    if src.exists():
        write_bytes(dst, src.read_bytes())
    rc, out = run(["node", "tools/check_api.mjs"], ROOT)
    return rc == 0, out


def write_bytes(dst, data):
    with open(dst, "wb") as f:
        f.write(data)


def snapshot():
    return {p: read(p) for p in (EVENT, LAYOUT, SCROLL)}


def restore(snap):
    for p, s in snap.items():
        write(p, s)


MUTS = []


def mut(name, desc, apply):
    MUTS.append((name, desc, apply))


# --- MUT-1：去掉「命中链上有禁用节点就吞掉」的分支（等于回到 M2-I 之前） -------------
def m1(s):
    # 把 blocker 扫描整段替换成「找第一个 on_tap」的旧行为：直接让 blocked 恒 false、
    # 并且不 return（即当作不存在禁用），最小改动是让 `!b.en` 永远不成立
    pat = re.compile(r"!\s*b\.en")
    if not pat.search(s):
        raise SystemExit("MUT-1 定点失败：event.mbt 里找不到 `!b.en`")
    return pat.sub("false", s, count=1)


# --- MUT-2：★最危险——遇禁用节点不挡，继续往上找父的 on_tap ------------------------
def m2(s):
    # 找到「发现 blocker 就构造 blocked 并 return」的那段，删掉 return 前的构造，
    # 改成 `continue`——语义变成「跳过禁用节点继续往上冒泡」
    i = s.find("!b.en")
    if i < 0:
        raise SystemExit("MUT-2 定点失败：找不到 `!b.en`")
    # 在 blocker 命中处把 return 语句改成空操作（继续循环）——用最粗暴但语义准确的方式：
    # 把 `if blocker != ""` 之类的守卫改成 `if false`
    m = re.search(r"if\s+blocker\s*!=\s*\"\"", s)
    if not m:
        raise SystemExit("MUT-2 定点失败：找不到 blocker 守卫")
    return s[:m.start()] + 'if false' + s[m.end():]


# --- MUT-3：enabled_of 恒 true ----------------------------------------------------
def m3(s):
    lit = s.find('fn enabled_of(')
    if lit < 0:
        raise SystemExit("MUT-3 定点失败：layout.mbt 里找不到 enabled_of")
    # 在函数体最前面插一个恒 true 的早返回
    body = s.find('{', lit)
    return s[:body + 1] + "\n  // MUT-3\n  return true\n" + s[body + 1:]


# --- MUT-4：copy_box 的 en 写成常量 ----------------------------------------------
def m4(s):
    n = s.count("en: b.en")
    if n == 0:
        raise SystemExit("MUT-4 定点失败：scroll.mbt 里找不到 `en: b.en`")
    return s.replace("en: b.en", "en: true", 1)


mut("MUT-1", "event.mbt 去掉 `!b.en` 判断（禁用不再生效）", ("event.mbt", m1))
mut("MUT-2", "event.mbt 遇禁用不挡、继续往上冒泡（★最危险）", ("event.mbt", m2))
mut("MUT-3", "layout.mbt 的 enabled_of 恒 true", ("layout.mbt", m3))
mut("MUT-4", "scroll.mbt 的 copy_box 把 en 写成常量 true", ("scroll.mbt", m4))

FILE_OF = {"event.mbt": EVENT, "layout.mbt": LAYOUT, "scroll.mbt": SCROLL}


def main():
    snap = snapshot()
    rows = []
    try:
        for name, desc, (fname, fn) in MUTS:
            p = FILE_OF[fname]
            orig = read(p)
            mutated = fn(orig)
            if mutated == orig:
                rows.append((name, desc, "NOOP", "定点替换没改动文本"))
                continue
            write(p, mutated)
            tk, tout = tests_green()
            ak, aout = api_green() if tk else (None, "")
            caught = (not tk) or (ak is False)
            why = []
            if not tk:
                for line in tout.splitlines():
                    if "FAILED" in line or "failed:" in line:
                        why.append(line.strip()[:90])
                        if len(why) >= 2:
                            break
            if ak is False:
                for line in aout.splitlines():
                    if line.startswith("FAIL"):
                        why.append(line.strip()[:90])
                        if len(why) >= 3:
                            break
            rows.append((name, desc, "CAUGHT" if caught else "SURVIVED",
                         " | ".join(why) if why else "无失败输出"))
            write(p, orig)
    finally:
        restore(snap)

    print("### M2-J 变异检验")
    for name, desc, verdict, why in rows:
        print(f"{verdict:9s} {name}  {desc}")
        if why:
            print(f"          └ {why}")
    bad = [r for r in rows if r[2] != "CAUGHT"]
    print(f"\nTOTAL {len(rows)} 处，CAUGHT {len(rows) - len(bad)}，SURVIVED/NOOP {len(bad)}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
