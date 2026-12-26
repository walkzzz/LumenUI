# -*- coding: utf-8 -*-
"""M2-R 变异检验：8 处语义变异，每条绑定唯一能看见它的门。

纪律（E70/E74/E83）：
  * 每条变异前先重建 js 产物（否则跑的还是上一轮的库，「CAUGHT」是假的）；
  * 每条变异必须**语义不同**，不是改注释；
  * 每条变异必须点名一道门——判据覆盖面之外的变异不算 CAUGHT；
  * 无论成败，finally 把原文写回并再重建一次。

用法：python .csiv/mut_m2r.py [MUT-1 MUT-3 ...]
"""
import io, os, re, subprocess, sys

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


def gate_api():
    r = subprocess.run(["node", "tools/check_api.mjs"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def gate_paint():
    r = subprocess.run([sys.executable, "tools/check_paint.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


HEIGHT_OLD = '''  } else if kind == "ListTile" {
    // M2-R：有副行才两行高；空串等于没有副行（不写 ≡ 写空串）
    if str_field(fields, "subtitle").length() > 0 {
      64
    } else {
      48
    }'''
HEIGHT_NEW = '''  } else if kind == "ListTile" {
    48'''

TR_BLOCK = """        if (b.tr) {
          // 尾随宽度用**整数估算** len*12，与 Pillow 侧同一个公式（同 E79：两侧都不许用
          // 自己的字体度量，否则同一串字两侧右锚点会差几个像素）。中文按 1em 取上界，
          // 西文偏宽——但「偏宽」在两侧是同一个数，一致优先于精确。
          const tw = String(b.tr).length * 12 * S;
          let tx = x + w - 8 * S - tw;
          if (tx < x + 8 * S) tx = x + 8 * S;
          text(ctx, b.tr, tx, ty, 12, MUTED_INK);
        }
"""

MUTS = [
    ("MUT-1", "sizeof 里 ListTile 恒 48（副行不加高）", LAYOUT, HEIGHT_OLD, HEIGHT_NEW, "mbt", gate_api, "26a/26c"),
    ("MUT-2", "emit 不填 sub（副行永远空）", LAYOUT,
     '    sub: str_field(node.fields, "subtitle"),', '    sub: "",', "mbt", gate_api, "26a/26b"),
    ("MUT-3", "emit 不填 tr（尾随永远空）", LAYOUT,
     '    tr: str_field(node.fields, "trailing"),', '    tr: "",', "mbt", gate_api, "26b"),
    ("MUT-4", "盒 JSON 漏 sub 键（键序断链）", LAYOUT,
     '      "\\",\\"sub\\":\\"" +\n      esc(b.sub) +\n', '', "mbt", gate_api, "26e"),
    ("MUT-5", "空副行也算有副行（空串 → 64）", LAYOUT,
     'if str_field(fields, "subtitle").length() > 0 {', 'if str_field(fields, "subtitle").length() >= 0 {',
     "mbt", gate_api, "26c/26d"),
    ("MUT-6", "Pillow 侧副行改用墨色（次级文字不再是次级）", PAINT,
     'd.text((x + 8 * SCALE, y + 30 * SCALE), sub, font=font(12 * SCALE), fill=MUTED_INK)',
     'd.text((x + 8 * SCALE, y + 30 * SCALE), sub, font=font(12 * SCALE), fill=INK)',
     "py", gate_paint, "像素：副行 y 带里有次级灰"),
    ("MUT-7", "canvas 侧根本不画尾随", CANVAS, TR_BLOCK, "", "py", gate_api, "26i"),
    ("MUT-8", "尾随左对齐（丢掉右锚）", PAINT,
     'tx = x + w - 8 * SCALE - tw', 'tx = x + 8 * SCALE', "py", gate_paint, "像素：尾随在右端"),
]


def apply(path, old, new):
    s = rd(path)
    n = s.count(old)
    assert n == 1, "%s 命中 %d 次（期望 1）" % (path, n)
    wr(path, s.replace(old, new))


def main():
    only = [a for a in sys.argv[1:] if a.startswith("MUT")]
    results = []
    for name, desc, path, old, new, kind, gate, target in MUTS:
        if only and name not in only:
            continue
        orig = rd(path)
        try:
            apply(path, old, new)
            if kind == "mbt":
                rebuild_js()
            rc, out = gate()
            caught = rc != 0 and "FAIL" in out
            fails = [l.strip() for l in out.splitlines() if l.strip().startswith("FAIL")]
            results.append((name, desc, caught, target, fails[:2]))
            print("%s %s → %s（应向 %s 报红）%s" % (
                "CAUGHT" if caught else "MISS  ", name, target,
                "", "" if caught else "｜rc=%d" % rc))
            for f in fails[:2]:
                print("        " + f)
        finally:
            wr(path, orig)
            if kind == "mbt":
                rebuild_js()
    print("\n== 汇总 ==")
    for name, desc, caught, target, _ in results:
        print("%s %-8s %s" % ("CAUGHT" if caught else "MISS  ", name, desc))
    n = sum(1 for r in results if r[2])
    print("CAUGHT %d / %d" % (n, len(results)))
    return 0 if n == len(results) else 2


if __name__ == "__main__":
    sys.exit(main())
