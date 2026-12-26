# -*- coding: utf-8 -*-
"""M2-S 第三批补测：畸形 color 的 6 个分支。
上一版用 `content:` 拼的声明是错的（Text 的键是 `text`），且绕过了 m2s_src 的统一形状，
六条全 panic。改成复用 m2s_src，只把 color 片段作为 extra 传进去。
"""
import io

p = "probe/lumen-moon/m2s_wbtest.mbt"
s = io.open(p, encoding="utf-8").read()
i = s.find("///|\n/// A80 ")
if i > 0:
    s = s[:i]
    print("已截断旧的 A80 起")
s = s.rstrip("\n")

ADD = r'''

///|
/// A80 `color: ""` —— 空串按「没写」处理，不是「涂成黑色」。
test "A80 空串 color 回落" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: \"\"")), "t").ink, "")
}

///|
/// A81 `Named` 不带引号 —— 解不出名字就不猜。上游脏数据不许让库侧崩，也不许编一个颜色。
test "A81 Named 无引号回落" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Named")), "t").ink, "")
}

///|
/// A82 引号里但长度不对（`"#fff"` 三位）—— 只认 `#rrggbb`，不做三位展开。
test "A82 三位色值不展开" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: \"#fff\"")), "t").ink, "")
}

///|
/// A83 `Rgb(1, 2)` 通道不足 —— 回落空串，不拿缺的通道当 0 补。
test "A83 Rgb 通道不足回落" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgb(1, 2)")), "t").ink, "")
}

///|
/// A84 `Rgb(x, y, z)` 非整数 —— 解不出就不猜。
test "A84 Rgb 非整数回落" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgb(x, y, z)")), "t").ink, "")
}

///|
/// A85 越界通道钳到 0..255 —— 这是 DEFECT 而不是报错：宿主传越界值也要出一张能看的图。
/// `-8 → 00`、`300 → ff`、`42 → 2a`。
test "A85 越界通道钳位" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgb(-8, 300, 42)")), "t").ink, "#00ff2a")
}
'''

io.open(p, "w", encoding="utf-8", newline="\n").write(s + "\n" + ADD)
print("已重写 A80–A85")
