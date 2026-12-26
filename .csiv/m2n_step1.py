# -*- coding: utf-8 -*-
"""M2-N 实现：Box.prog（ProgressBar 千分比）进盒表。"""
import io, re, sys

R = r"D:\forMoonbit365\LumenUI\probe\lumen-moon"
LAY = R + r"\layout.mbt"
s = io.open(LAY, encoding="utf-8").read()

# ---- 1. Box 加字段（on 之后，末尾）----
OLD_F = """  /// 与 `sel` 也不同：`sel` 是「同父互斥地选一项」，`on` 可以全开。
  on : Bool
}"""
NEW_F = """  /// 与 `sel` 也不同：`sel` 是「同父互斥地选一项」，`on` 可以全开。
  on : Bool
  /// M2-N：进度条的千分比（`0..1000`），**只对 `ProgressBar` 非零，其余恒 `0`**。
  ///
  /// 为什么千分而不是百分：`value:1, total:3` 要能表达成 `333`。若只给百分（`33`），
  /// 绘制层还得再乘再除一次，两侧各自舍入就必然对不齐——「盒表与像素同源」会变成巧合。
  /// 所以契约是：**这个整数就是真相**，绘制层只许 `w * prog / 1000`，不许自己再算比例。
  ///
  /// 为什么 `0` 是安全的默认（与 `on` 恒 `false` 同理）：`0` = 「没有进度」，
  /// 写成别的默认值等于替页面编造进度。
  prog : Int
}"""
assert OLD_F in s
s = s.replace(OLD_F, NEW_F, 1)

# ---- 2. prog_of（插在 on_of 之后）----
ANCHOR = """  if node.kind == "Switch" {
    return str_field(node.fields, "on") == "true"
  }
  false
}
"""
NEW_FN = ANCHOR + """
///|
/// M2-N：进度条的千分比。
///
/// 口径（三条都会被门禁钉住）：
/// 1. `total` **不写** 按 `100`——「只写 value: 60」应当就是 60%，否则最直觉的写法反而画空槽。
/// 2. `total <= 0` 给 `0`——`total: 0` 表达「没有内容」，这里是除零保护而不是特例。
/// 3. 结果钳在 `[0, 1000]`——`value > total` 是合法声明（闸门只保证各自在 [0,100]），
///    但它只能表达「满了」，不许溢出成 `2500` 让绘制层画出槽外。
///
/// 非 `ProgressBar` 一律 `0`。**`Slider` 也是 0**：它可交互，值归 state 不归声明，
/// 现在给它一个 prog 等于说「滑块的声明 value 就是真相」，那是另一段（拖动）才敢说的话。
fn prog_of(node : Node) -> Int {
  if node.kind != "ProgressBar" {
    return 0
  }
  let v = int_field(node.fields, "value", 0)
  let t = int_field(node.fields, "total", 100)
  if t <= 0 {
    return 0
  }
  let raw = (v * 1000 + t / 2) / t
  if raw < 0 {
    0
  } else if raw > 1000 {
    1000
  } else {
    raw
  }
}
"""
assert ANCHOR in s
s = s.replace(ANCHOR, NEW_FN, 1)

# ---- 3. 构造处 ----
OLD_C = "    on: on_of(node),"
assert s.count(OLD_C) == 1
s = s.replace(OLD_C, "    on: on_of(node),\n    prog: prog_of(node),", 1)

# ---- 4. 重建处 on: b.on,（4 处，缩进各按原位）----
def do_rebuild(path, want):
    txt = io.open(path, encoding="utf-8").read()
    cnt = [0]
    def reb(m):
        cnt[0] += 1
        ind = m.group(1)
        return f"{ind}on: b.on,\n{ind}prog: b.prog,"
    txt2 = re.sub(r"(?m)^(\s*)on: b\.on,$", reb, txt)
    assert cnt[0] == want, f"{path} 期望 {want} 处 rebuild，实际 {cnt[0]}"
    io.open(path, "w", encoding="utf-8", newline="\n").write(txt2)
    return cnt[0]

# layout.mbt 的两处 rebuild 作用在内存里的 s 上（与上面其它改动同一份文本）
nl = [0]
def reb_l(m):
    nl[0] += 1
    ind = m.group(1)
    return f"{ind}on: b.on,\n{ind}prog: b.prog,"
s = re.sub(r"(?m)^(\s*)on: b\.on,$", reb_l, s)
assert nl[0] == 2, f"layout rebuild 期望 2 处，实际 {nl[0]}"

# ---- 5. layout_json 末尾字段 ----
OLD_J = """      ",\\"on\\":" +
      (if b.on { "true" } else { "false" }) +
      "}\""""
NEW_J = """      ",\\"on\\":" +
      (if b.on { "true" } else { "false" }) +
      ",\\"prog\\":" +
      b.prog.to_string() +
      "}\""""
assert OLD_J in s, "layout_json 尾部锚点未命中"
s = s.replace(OLD_J, NEW_J, 1)

io.open(LAY, "w", encoding="utf-8", newline="\n").write(s)
print("scroll rebuild:", do_rebuild(R + r"\scroll.mbt", 2))
print("layout.mbt 改完：Box.prog / prog_of / 构造 / rebuild×2 / json")
