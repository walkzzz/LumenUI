# -*- coding: utf-8 -*-
"""M2-R step1：Box 加 sub/tr、emit 填值、sizeof ListTile 48/64、5 处复制补字段。"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PM = os.path.join(ROOT, "probe", "lumen-moon")


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def sub1(s, old, new, why):
    n = s.count(old)
    assert n == 1, "%s: 期望 1 处，实际 %d" % (why, n)
    return s.replace(old, new)


# ---------- 1) Box 结构 ----------
p = os.path.join(PM, "layout.mbt")
s = rd(p)
old = "  label : String\n  src : String\n"
new = (
    "  label : String\n"
    "  /// M2-R：`ListTile` 的副行与尾随槽（其它组件恒空串）。\n"
    "  /// 两者都是「这个盒要显示的字」，所以紧挨 `label` 放；`tr` 只影响绘制，不改几何。\n"
    "  /// 副行**非空**时该盒高度从 48 变 64——高度由布局核决定（E85），绘制层只许跟随。\n"
    "  sub : String\n"
    "  tr : String\n"
    "  src : String\n"
)
s = sub1(s, old, new, "Box 加 sub/tr")

# ---------- 2) emit 填值 ----------
old = """    ph: node.kind == "TextField" && field_text(node.fields).1,"""
new = """    sub: str_field(node.fields, "subtitle"),
    tr: str_field(node.fields, "trailing"),
    ph: node.kind == "TextField" && field_text(node.fields).1,"""
s = sub1(s, old, new, "emit 填 sub/tr")

# ---------- 3) sizeof ListTile ----------
old = """  } else if kind == "ListTile" {
    48
  } else if kind == "Badge" {"""
new = """  } else if kind == "ListTile" {
    // M2-R：有副行才两行高；空串等于没有副行（不写 ≡ 写空串）
    if str_field(fields, "subtitle").length() > 0 {
      64
    } else {
      48
    }
  } else if kind == "Badge" {"""
s = sub1(s, old, new, "sizeof ListTile")

# ---------- 4) layout.mbt 里 3 处复制 ----------
n = s.count("      label: b.label,\n      src: b.src,")
assert n == 3, "layout 复制点数 %d" % n
s = s.replace(
    "      label: b.label,\n      src: b.src,",
    "      label: b.label,\n      sub: b.sub,\n      tr: b.tr,\n      src: b.src,",
)
wr(p, s)
print("layout.mbt ok")

# ---------- 5) scroll.mbt 2 处复制 ----------
p = os.path.join(PM, "scroll.mbt")
s = rd(p)
old = "    label: b.label,\n    src: b.src,"
n = s.count(old)
assert n == 2, "scroll 复制点数 %d" % n
s = s.replace(old, "    label: b.label,\n    sub: b.sub,\n    tr: b.tr,\n    src: b.src,")
wr(p, s)
print("scroll.mbt ok")
