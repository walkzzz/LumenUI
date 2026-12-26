# -*- coding: utf-8 -*-
"""M2-V 变异检验：语义色板 11 条语义变异，每条绑定唯一能看见它的门。

纪律（E70/E74/E83/E88/E90）：
- 每条变异前重建 js 产物；
- 每条必须是**语义变更**（E90 先验：改完行为必须真的变，否则记无效变异）；
- 两条门都跑：`check_api`（第 30 段）与 `moon test`（A106–A112），任一红即 CAUGHT，
  并打印是哪道门抓到的（E88：变异必须挂在真的执行到被改代码的那道门上）；
- finally 回滚并重建。

用法：python .csiv/mut_m2v.py [MUT-1 ...]
"""
import io
import os
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
PM = os.path.join(ROOT, "probe", "lumen-moon")
LAYOUT = os.path.join(PM, "layout.mbt")
CHECK = os.path.join(PM, "check.mbt")


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def rebuild_native():
    r = subprocess.run(["moon", "build", "--target", "native", "--release"], cwd=PM,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("moon build native 失败：" + (r.stdout or "")[-400:] + (r.stderr or "")[-400:])


def rebuild_js():
    r = subprocess.run(["moon", "build", "--target", "js", "--release"], cwd=PM,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("moon build js 失败：" + (r.stdout or "")[-400:] + (r.stderr or "")[-400:])
    wr(os.path.join(ROOT, "assets", "render", "lumen_api.js"),
       rd(os.path.join(PM, "_build", "js", "release", "build", "cmd", "api", "api.js")))


def gate_api():
    r = subprocess.run(["node", "tools/check_api.mjs"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    fails = [l.strip() for l in out.splitlines()
             if l.strip().startswith(("FAIL", "[FAIL]"))]
    return r.returncode, fails


def gate_tests():
    r = subprocess.run(["moon", "test"], cwd=PM, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    fails = [l.strip() for l in out.splitlines() if " failed:" in l]
    return r.returncode, fails


P_PRIMARY = '    ("primary", "#2563eb"),'
P_WARNING = '    ("warning", "#f59e0b"),'
P_DANGER = '    ("danger", "#dc2626"),'
P_ONP = '    ("on_primary", "#ffffff"),'

MUTS = [
    # ---- 历史缺陷复现：色表少一行，闸门照旧放行 → 静默 ----
    ("MUT-1", "色表删掉 primary（M2-S 缺陷复现）", LAYOUT, P_PRIMARY, "", "30b 精确值"),
    ("MUT-2", "色表删掉 warning（少一个名字）", LAYOUT, P_WARNING, "", "30a 名字计数"),
    # ---- 全映射到同一个色：色板「有」，但没信息 ----
    ("MUT-3", "primary 映射到黑（全色板塌成一个色）", LAYOUT, P_PRIMARY,
     '    ("primary", "#000000"),', "30b 精确值"),
    # ---- 近色漂移：肉眼几乎看不出，常量对不上 ----
    ("MUT-4", "primary 近色漂移 #2563ee（画面对不上常量）", LAYOUT, P_PRIMARY,
     '    ("primary", "#2563ee"),', "30b 精确值"),
    # ---- 别名写歪：danger 用了 TONE.danger 而不是 INK DANGER ----
    ("MUT-5", "danger 用 #ef4444（与 error 不再同义）", LAYOUT, P_DANGER,
     '    ("danger", "#ef4444"),', "30c 别名一致"),
    ("MUT-6", "on_primary 用 #fefefe（与 surface 不再同义）", LAYOUT, P_ONP,
     '    ("on_primary", "#fefefe"),', "30c 别名一致"),
    # ---- 遍历写错：比较错列，等于所有名字都解析不出 ----
    ("MUT-7", "named_ink 比较写错（比 pair.1 不比 pair.0）", LAYOUT,
     """  for pair in palette() {
    if pair.0 == name {
      return pair.1
    }
  }
  """,
     """  for pair in palette() {
    if pair.1 == name {
      return pair.1
    }
  }
  """, "30a 全部出色"),
    # ---- 校验放水：恒 true = 改前行为（过闸门、静默） ----
    ("MUT-8", "is_named_color 恒 true（校验放水，退回静默）", LAYOUT,
     """pub fn is_named_color(name : String) -> Bool {
  for pair in palette() {
    if pair.0 == name {
      return true
    }
  }
  false
}""",
     """pub fn is_named_color(name : String) -> Bool {
  true
}""", "30d 未知名被拒"),
    # ---- 校验过严：恒 false = 连语料一起拒 ----
    ("MUT-9", "is_named_color 恒 false（过严，语料被误伤）", LAYOUT,
     """pub fn is_named_color(name : String) -> Bool {
  for pair in palette() {
    if pair.0 == name {
      return true
    }
  }
  false
}""",
     """pub fn is_named_color(name : String) -> Bool {
  false
}""", "30a/30g 语料与色板"),
    # ---- 闸门不查名字（改回 1.23.0 的 KColor 分支）----
    ("MUT-10", "check.mbt 不查名字（退回 1.23.0 的放行）", CHECK,
     '            if n == "Named" {', '            if false {', "30d 未知名被拒"),
    # ---- 闸门对无引号 Named 放行 ----
    ("MUT-11", "Named 无引号被放行", CHECK,
     '                None => Some("`\\{spec.name}` 的 `Named(...)` 缺名字")',
     '                None => None', "30e 坏写法被拒"),
]


def main():
    only = [a for a in sys.argv[1:] if a.startswith("MUT")]
    results = []
    for name, desc, path, old, new, target in MUTS:
        if only and name not in only:
            continue
        orig = rd(path)
        try:
            n = orig.count(old)
            assert n == 1, "%s 命中 %d 次（期望 1）" % (name, n)
            wr(path, orig.replace(old, new))
            rebuild_js()
            rc_a, fa = gate_api()
            rc_t, ft = gate_tests()
            # 只认**目标判据**的红行。噪声红不算数：变异只改了 js 侧产物，native 落盘的
            # layout_*.json 没跟着重生成，于是「js 盒表 == native 盒表」这部分必然红——
            # 那条红证明的是「产物没同步」，不是「语义被改」（E88/E90：红因必须落在靶子上）。
            NOISE = ("js 与 native", "native 与 js", "盒表不一致")
            hits = [l for l in fa if not any(k in l for k in NOISE)]
            thits = [l for l in ft if ("m2v_wbtest" in l or "m2s_wbtest" in l or " failed:" in l)]
            caught = bool(hits) or bool(thits)
            ways = []
            if hits:
                ways.append("check_api:" + hits[0][:70])
            if thits:
                ways.append("moon_test:" + thits[0][:70])
            print("%s %s → %s" % ("CAUGHT" if caught else "MISS  ", name, target))
            for w in ways[:2]:
                print("        " + w)
            noise = [l for l in fa if any(k in l for k in NOISE)]
            if noise:
                print("        （另有 %d 条产物同步噪声红，不计）" % len(noise))
            results.append((name, desc, caught))
        finally:
            wr(path, orig)
            rebuild_js()
    print("\n== 汇总 ==")
    for name, desc, caught in results:
        print("%s %-8s %s" % ("CAUGHT" if caught else "MISS  ", name, desc))
    n = sum(1 for r in results if r[2])
    print("CAUGHT %d / %d" % (n, len(results)))
    return 0 if n == len(results) else 2


if __name__ == "__main__":
    sys.exit(main())
