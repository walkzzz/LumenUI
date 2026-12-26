# -*- coding: utf-8 -*-
"""M2-U 变异检验：`align` 主轴 10 条语义变异，每条绑定唯一能看见它的门。

纪律（E70/E74/E83/E88/E90）：
- 每条变异前重建 js 产物（mbt 改动的）；
- 每条必须是**语义变更**；
- **E90 先验**：变异后先证明「行为真的变了」（这里是盒表变了），
  行为没变 = 无效变异，不许记 MISS/CAUGHT。M2-U 全部变在盒表上，可观测。
- finally 回滚并重建。

用法：python .csiv/mut_m2u.py [MUT-1 ...]
"""
import io
import os
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
PM = os.path.join(ROOT, "probe", "lumen-moon")
LAYOUT = os.path.join(PM, "layout.mbt")


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def rebuild_js():
    r = subprocess.run(["moon", "build", "--target", "js", "--release"], cwd=PM,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("moon build js 失败：" + (r.stdout or "")[-500:] + (r.stderr or "")[-500:])
    src = os.path.join(PM, "_build", "js", "release", "build", "cmd", "api", "api.js")
    wr(os.path.join(ROOT, "assets", "render", "lumen_api.js"), rd(src))


def gate_api():
    r = subprocess.run(["node", "tools/check_api.mjs"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def gate_tests():
    r = subprocess.run(["moon", "test"], cwd=PM, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    fails = [l for l in out.splitlines() if " failed:" in l or l.strip().startswith("FAIL")]
    return r.returncode, ("\n".join("FAIL " + l for l in fails) if fails else out)


ROW_OFF = "      let off = free * cross_x(al) / 2"
COL_OFF = "      let off = free * cross_y(al) / 2"

MUTS = [
    # ---- 主轴完全不生效（等于没实现）----
    ("MUT-1", "Row 主轴偏移恒 0", LAYOUT, ROW_OFF,
     "      let off = 0", "mbt", gate_api, "29a 主轴三档"),
    ("MUT-2", "Column 主轴偏移恒 0", LAYOUT, COL_OFF,
     "      let off = 0", "mbt", gate_api, "29b Column 主轴三档"),
    # ---- 问错轴（把交叉轴的成分当主轴用）----
    ("MUT-3", "Row 主轴误用 cross_y（问错轴）", LAYOUT, ROW_OFF,
     "      let off = free * cross_y(al) / 2", "mbt", gate_api, "29a 三档落点"),
    ("MUT-4", "Column 主轴误用 cross_x", LAYOUT, COL_OFF,
     "      let off = free * cross_x(al) / 2", "mbt", gate_api, "29b 三档落点"),
    # ---- 除以 2 漏掉（居中也贴右）----
    ("MUT-5", "off 不除 2（居中也贴右）", LAYOUT, ROW_OFF,
     "      let off = free * cross_x(al)", "mbt", gate_api, "29a/29c 居中落点"),
    # ---- free 不夹 0（溢出时负偏移）----
    ("MUT-6", "free 不夹 0（溢出时负偏移）", LAYOUT,
     """      let free = if cw - raw_total > 0 {
        cw - raw_total
      } else {
        0
      }""",
     "      let free = cw - raw_total", "mbt", gate_api, "29e 溢出保护"),
    # ---- 交叉轴被主轴带跑（eff_y 用了 al 的主轴成分）----
    ("MUT-7", "Row 交叉轴也用主轴成分（两轴不再正交）", LAYOUT,
     "        let cyy = if cross_y(eff_y) == 1 {",
     "        let cyy = if cross_x(eff_y) == 1 {", "mbt", gate_api, "29a 交叉轴 y 恒定"),
    # ---- 左列也被推（主轴对 0 不早退）----
    ("MUT-8", "左列也被推（k=0 时也不早退，加 1）", LAYOUT, ROW_OFF,
     "      let off = free * cross_x(al) / 2 + 1", "mbt", gate_api, "29d 左列恒 0"),
    # ---- 偏移基准错：用整个盒子而不是内容区 ----
    # 首跑 MISS 的真因是**变异体自己写漏了**：只改了 `if ch - raw_total > 0` 的条件，
    # 返回体仍是 `ch - raw_total` → 返回值没变 → 无效变异（E90 第二次命中）。
    # E90 的动作顺序（变异 → 先证明行为变了 → 再记分）本该拦住它。
    ("MUT-9", "Column 主轴在整盒里算（不扣 padding）", LAYOUT,
     """      let free = if ch - raw_total > 0 {
        ch - raw_total
      } else {
        0
      }""",
     """      let free = if h - raw_total > 0 {
        h - raw_total
      } else {
        0
      }""", "mbt", gate_api, "29k 内容区基准"),
    # ---- 每个子都再加一次偏移（累计漂移）----
    ("MUT-10", "偏移在循环里重复累加（子逐个漂移）", LAYOUT,
     "        cursor = cursor + cwd_eff + sp",
     "        cursor = cursor + cwd_eff + sp + off / 2", "mbt", gate_api, "29a 落点精确"),
]


def main():
    only = [a for a in sys.argv[1:] if a.startswith("MUT")]
    results = []
    for name, desc, path, old, new, kind, gate, target in MUTS:
        if only and name not in only:
            continue
        orig = rd(path)
        try:
            n = orig.count(old)
            assert n == 1, "%s 命中 %d 次（期望 1）" % (name, n)
            wr(path, orig.replace(old, new))
            if kind == "mbt":
                rebuild_js()
            rc, out = gate()
            fails = [l.strip() for l in out.splitlines()
                     if l.strip().startswith(("FAIL", "  [FAIL]", "[FAIL]"))]
            caught = rc != 0 and len(fails) > 0
            print("%s %s → %s" % ("CAUGHT" if caught else "MISS  ", name, target))
            for f in fails[:2]:
                print("        " + f)
            results.append((name, desc, caught))
        finally:
            wr(path, orig)
            if kind == "mbt":
                rebuild_js()
    print("\n== 汇总 ==")
    for name, desc, caught in results:
        print("%s %-8s %s" % ("CAUGHT" if caught else "MISS  ", name, desc))
    n = sum(1 for r in results if r[2])
    print("CAUGHT %d / %d" % (n, len(results)))
    return 0 if n == len(results) else 2


if __name__ == "__main__":
    sys.exit(main())
