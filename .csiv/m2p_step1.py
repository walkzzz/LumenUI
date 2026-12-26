# -*- coding: utf-8 -*-
"""M2-P 第 1 步：Box.frac + frac_of + 输出 + rebuild 补齐 + with_values 扩到 Slider。"""
import io
import re

ROOT = r"D:\forMoonbit365\LumenUI"
L = ROOT + r"\probe\lumen-moon\layout.mbt"
S = ROOT + r"\probe\lumen-moon\scroll.mbt"
I = ROOT + r"\probe\lumen-moon\input.mbt"

# ---------- 1. Box 字段 ----------
s = io.open(L, encoding="utf-8").read()
assert "frac : Int" not in s

OLD = """  prog : Int"""
NEW = """  prog : Int
  /// M2-P：`Slider` 的**位置**千分比（0..1000），接在 `prog` 之后。
  /// 与 `prog` 是两个字段：归约规则不同（`min/max` vs `total`），注入面也不同
  /// （Slider 吃 state 的 `value` 段、ProgressBar 不吃）。合并会让「谁决定这个数」变模糊，
  /// 而 E72 立的正是「`prog` 只来自声明」。非 `Slider` 恒 0（E78：两者互不污染）。
  frac : Int"""
assert s.count(OLD) == 1
s = s.replace(OLD, NEW, 1)

# ---------- 2. frac_of（放在 prog_of 之后） ----------
ANCHOR = """fn tone_of(node : Node) -> String {"""
FRAC = """///|
/// M2-P：`Slider` 的位置千分比。口径：
/// 1. 非 Slider 恒 0（含 ProgressBar——它的位置另有 `prog`，E78 钉两者不串味）；
/// 2. 读的是**注入后的** `value` 字段：首帧是声明值，`dispatch` 路径上是 state `value` 段的值
///    （`with_values` 在布局前注入，与 M2-C 给 TextField 做的是同一件事，本段只把注入面
///    从 TextField 扩到 Slider）；
/// 3. `max <= min` 给 0（除零保护，且不许把退化区间当满格）；
/// 4. 两端先钳死，剩下的除法只处理正数——避免负数除法的取整方向问题，
///    也让「钳过之后一定在 (0,1000) 内」成为可读的不变量（不再多一层钳位，不留死代码）。
fn frac_of(node : Node) -> Int {
  if node.kind != "Slider" {
    return 0
  }
  let v = int_field(node.fields, "value", 0)
  let lo = int_field(node.fields, "min", 0)
  let hi = int_field(node.fields, "max", 100)
  if hi <= lo {
    return 0
  }
  if v <= lo {
    return 0
  }
  if v >= hi {
    return 1000
  }
  ((v - lo) * 1000 + (hi - lo) / 2) / (hi - lo)
}

///|
fn tone_of(node : Node) -> String {"""
assert ANCHOR in s
s = s.replace(ANCHOR, FRAC, 1)

# ---------- 3. 构造处 ----------
assert s.count("    prog: prog_of(node),") == 1
s = s.replace("    prog: prog_of(node),", "    prog: prog_of(node),\n    frac: frac_of(node),", 1)

# ---------- 4. layout_json 末尾 ----------
OLD_JSON = """      ",\\"prog\\":" +
      b.prog.to_string() +"""
assert OLD_JSON in s, "layout_json 锚点未命中"
NEW_JSON = """      ",\\"prog\\":" +
      b.prog.to_string() +
      ",\\"frac\\":" +
      b.frac.to_string() +"""
s = s.replace(OLD_JSON, NEW_JSON, 1)

# ---------- 5. rebuild 处（layout.mbt 内所有 `prog: b.prog,`） ----------
n = s.count("prog: b.prog,")
s = re.sub(r"(?m)^(\s*)prog: b\.prog,$", lambda m: f"{m.group(1)}prog: b.prog,\n{m.group(1)}frac: b.frac,", s)
print(f"layout.mbt rebuild 补 {n} 处")
io.open(L, "w", encoding="utf-8", newline="\n").write(s)

# ---------- 6. scroll.mbt rebuild ----------
t = io.open(S, encoding="utf-8").read()
m = t.count("prog: b.prog,")
t = re.sub(r"(?m)^(\s*)prog: b\.prog,$", lambda m2: f"{m2.group(1)}prog: b.prog,\n{m2.group(1)}frac: b.frac,", t)
print(f"scroll.mbt rebuild 补 {m} 处")
io.open(S, "w", encoding="utf-8", newline="\n").write(t)

# ---------- 7. with_values 扩到 Slider ----------
u = io.open(I, encoding="utf-8").read()
OLD_W = """    if n.kind == "TextField" {
      match lookup_val(values, n.id) {"""
NEW_W = """    // M2-P：Slider 也吃 state 的 `value` 段——它的值是数字字符串，`set_field` 直接设即可
    // （闸门管的是源码，state 注入不过闸门）。没有这一支，`frac` 就只能来自声明，
    // 拖动段落地时得再改一次；有了它，拖动只需要往 `value` 段里写数。
    if n.kind == "TextField" || n.kind == "Slider" {
      match lookup_val(values, n.id) {"""
assert OLD_W in u, "with_values 锚点未命中"
u = u.replace(OLD_W, NEW_W, 1)
io.open(I, "w", encoding="utf-8", newline="\n").write(u)
print("with_values 已扩到 Slider")
