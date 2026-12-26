# -*- coding: utf-8 -*-
"""M2-T 变异检验：10 处语义变异，每条绑定唯一能看见它的门。

纪律（E70/E74/E83/E88）：
- 每条变异前重建 js 产物（mbt 改动的）；
- 每条必须是**语义变更**，不是「删掉一行看会不会崩」；
- 每条点名一道门，且那道门**真的执行到被改的代码**（E88）——canvas 侧变异只能靠
  `check_api` 的源码断言，因为 Pillow 门看不见它；
- finally 回滚并重建。

用法：python .csiv/mut_m2t.py [MUT-1 ...]
"""
import io
import os
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
PM = os.path.join(ROOT, "probe", "lumen-moon")
LAYOUT = os.path.join(PM, "layout.mbt")
CANVAS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
PAINT = os.path.join(ROOT, "tools", "paint_layout.py")


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def rebuild_js():
    r = subprocess.run(["moon", "build", "--target", "js", "--release"], cwd=PM,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("moon build js 失败：" + (r.stdout or "")[-400:] + (r.stderr or "")[-400:])
    src = os.path.join(PM, "_build", "js", "release", "build", "cmd", "api", "api.js")
    wr(os.path.join(ROOT, "assets", "render", "lumen_api.js"), rd(src))


def gate_api():
    r = subprocess.run(["node", "tools/check_api.mjs"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def gate_paint():
    r = subprocess.run([sys.executable, "tools/check_paint.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def gate_tests():
    r = subprocess.run(["moon", "test"], cwd=PM, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    fails = [l for l in out.splitlines() if " failed:" in l or l.strip().startswith("FAIL")]
    return r.returncode, ("\n".join("FAIL " + l for l in fails) if fails else out)


MUTS = [
    ("MUT-1", "emit 不填 fit（永远空串）", LAYOUT,
     "    fit: fit_of(node),", '    fit: "",', "mbt", gate_api, "28a/28b 盒里有值"),
    ("MUT-2", "emit 不填 radius（永远 -1）", LAYOUT,
     "    radius: radius_of(node),", "    radius: -1,", "mbt", gate_api, "28a/28c"),
    ("MUT-3", "fit 哨兵写成 \"cover\"（缺省填合法值，E89 同型）", LAYOUT,
     '''  } else if raw == "Fill" {
    "fill"
  } else {
    ""
  }''',
     '''  } else if raw == "Fill" {
    "fill"
  } else {
    "cover"
  }''', "mbt", gate_api, "28e 没写 ≠ 写 cover"),
    ("MUT-4", "radius 哨兵用 0（落在合法域内，E89 违例）", LAYOUT,
     'int_field(node.fields, "radius", -1)', 'int_field(node.fields, "radius", 0)', "mbt",
     gate_api, "28d 哨兵"),
    # 圆角的钳位只对 canvas 有判据意义：PIL 的 rounded_rectangle 自己会钳，
    # 所以「Pillow 侧不钳」是不可观测的变异（首跑 MISS 就是这样来的）。
    # 迁移到 canvas 侧，由 28i 的 jsClamp 守——这也是 E88 的正面用例：
    # 同样的语义，挂在**会执行到**它的那道门上才有意义。
    ("MUT-5", "canvas 圆角不钳位（128 在小框上溢出）", CANVAS,
     "Math.min(r0 * S, Math.min(iw, ih) / 2)", "r0 * S", "js",
     gate_api, "28i canvas 钳位"),
    ("MUT-6", "Pillow 的 contain 不缩（等同铺满）", PAINT,
     'if _fit == "contain":', 'if False:', "py", gate_paint,
     "像素：contain 左边缘留白"),
    ("MUT-7", "Pillow 的 contain 缩了但贴左上（不居中）", PAINT,
     "ix, iy, iw, ih = x + (w - s) // 2, y + (h - s) // 2, s, s",
     "ix, iy, iw, ih = x, y, s, s", "py", gate_paint,
     "像素：contain 左边缘留白"),
    # canvas 侧的变异只能靠 check_api 的源码断言：check_paint 只渲 Pillow 替身（E88）。
    ("MUT-8", "canvas 拿到 fit 但不用（读了不生效）", CANVAS,
     "const fit = b.fit || 'cover';", "const fit = (b.fit && 'cover') || 'cover';", "js",
     gate_api, "28i 取值行形状"),
    ("MUT-9", "Pillow 不读 radius（永远缺省 10）", PAINT,
     '_r0 = b.get("radius", -1)', "_r0 = 10", "py", gate_paint,
     "像素：radius:0 角上填充 / 128 角上留白"),
    ("MUT-10", "绘制层持有声明名（\"Contain\" 大写）", PAINT,
     'if _fit == "contain":', 'if _fit == "Contain":', "py", gate_api,
     "28i namedFree"),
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
            fails = [l.strip() for l in out.splitlines() if l.strip().startswith(("FAIL", "  [FAIL]", "[FAIL]"))]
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
