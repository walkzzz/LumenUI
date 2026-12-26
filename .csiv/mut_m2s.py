# -*- coding: utf-8 -*-
"""M2-S 变异检验：9 处语义变异，每条绑定唯一能看见它的门。

纪律（E70/E74/E83）：每条变异前重建 js 产物；每条必须是语义变更；每条点名一道门；
finally 回滚并再重建。

用法：python .csiv/mut_m2s.py [MUT-1 ...]
"""
import io
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PM = os.path.join(ROOT, "probe", "lumen-moon")
LAYOUT = os.path.join(PM, "layout.mbt")
PAINT = os.path.join(ROOT, "tools", "paint_layout.py")
CANVAS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")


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
    """只跑默认包集的单测（`moon test`）。失败行形如 `... failed: Error`，
    与 `FAIL` 前缀不同 —— 这个门自己的输出格式要单独收。"""
    r = subprocess.run(["moon", "test"], cwd=PM, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    fails = [l for l in out.splitlines() if " failed:" in l or l.strip().startswith("FAIL")]
    return r.returncode, ("\n".join("FAIL " + l for l in fails) if fails else out)


NAMED_MATCH = '''    match first_quoted(t) {
      Some(name) => named_ink(name)
      None => ""
    }'''
NAMED_MUT = '''    match first_quoted(t) {
      Some(nm) => {
        let v = named_ink(nm)
        if v.length() > 0 {
          v
        } else {
          nm
        }
      }
      None => ""
    }'''

TEXT_TAIL = ", b.ink || INK, null, b.wt);"

MUTS = [
    ("MUT-1", "emit 不填 wt", LAYOUT, "    wt: wt_of(node.fields),", "    wt: 0,", "mbt", gate_api, "27b"),
    ("MUT-2", "emit 不填 ink", LAYOUT, "    ink: ink_of(node.fields),", '    ink: "",', "mbt", gate_api, "27b"),
    ("MUT-3", "wt 缺省填 400（丢掉哨兵）", LAYOUT,
     'int_field(fields, "weight", 0)', 'int_field(fields, "weight", 400)', "mbt", gate_api, "27f"),
    ("MUT-4", "Named(error) 解析成错色", LAYOUT, '    "#dc2626"', '    "#dc2727"', "mbt", gate_api, "27c"),
    ("MUT-5", "Rgb 通道顺序反（b,g,r）", LAYOUT,
     '"#" + hex2(r) + hex2(g) + hex2(b)', '"#" + hex2(b) + hex2(g) + hex2(r)', "mbt", gate_api, "27e"),
    ("MUT-6", "未知 named 回落成原串（把声明名写进盒）", LAYOUT, NAMED_MATCH, NAMED_MUT, "mbt",
     gate_api, "27d"),
    # canvas 侧没有像素判据（老欠账），这条变异只能由 27i 的「wt 原样作为 text() 末参」守。
    # 第一次写在 `gate_paint` 上，结果 MISS——那不是判据松，是**通道绑错**（M2-Q MUT-7 的同型错）。
    ("MUT-7", "canvas 拿到 wt 但不用（永远常规）", CANVAS, TEXT_TAIL,
     ", b.ink || INK, null, b.wt * 0);", "py", gate_api, "27i 传参断言"),
    ("MUT-8", "Pillow 不加粗（stroke=0）", PAINT,
     "stroke_width=(1 * SCALE if _bold else 0)", "stroke_width=0", "py", gate_paint,
     "像素：粗字笔画更多"),
    ("MUT-9", "canvas 自己持有 named 名（E87 违规）", CANVAS, TEXT_TAIL,
     ", (b.ink === 'on_surface_variant' ? '#6b7280' : (b.ink || INK)), null, b.wt);", "py",
     gate_api, "27i 源码断言"),
    # 补测 A80–A85 之后新点亮的分支也要有变异守着：越界钳位的上下限写反。
    # 这条只能由 `moon test`（A85 真断言）看见 —— check_api 走的是合法色值。
    ("MUT-10", "hex2 钳位上下限写反（负→ff、超→00）", LAYOUT,
     '''  let i = if n < 0 {
    0
  } else if n > 255 {
    255
  } else {
    n
  }
  dg[i / 16] + dg[i % 16]''',
     '''  let i = if n < 0 {
    255
  } else if n > 255 {
    0
  } else {
    n
  }
  dg[i / 16] + dg[i % 16]''', "mbt",
     gate_tests, "A85 越界钳位"),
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
