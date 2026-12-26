# -*- coding: utf-8 -*-
"""M2-S 第二批补测：把 6 个「畸形 color」分支的人生点亮（cov_delta 指出的 7 行）。
照 M2-Q/M2-R 的记账口径——不是为了让覆盖率好看，是这些分支本来就没被检验过。
"""
import io

ADD = r'''

///|
/// A80 `color: ""` —— 空串按「没写」处理（回落缺省墨色），不是「涂成黑色」。
test "A80 空串 color 回落" {
  let b = m2s_box(m2s_boxes(["Column { id: \"r\", padding: 8 }", "Text { id: \"t\", parent_id: \"r\", content: \"空\", color: \"\" }"]), "t")
  assert_eq(b.ink, "")
}

///|
/// A81 `Named` 不带引号 —— 解不出名字就不猜，回落空串。闸门本来就该拒这种写法，
/// 但库侧不许因为上游脏数据而崩或编一个颜色。
test "A81 Named 无引号回落" {
  let b = m2s_box(m2s_boxes(["Column { id: \"r\", padding: 8 }", "Text { id: \"t\", parent_id: \"r\", content: \"脏\", color: Named }"]), "t")
  assert_eq(b.ink, "")
}

///|
/// A82 引号里但长度不对（`"#fff"` 三位）—— 只认 `#rrggbb`，不做三位展开。
test "A82 三位色值不展开" {
  let b = m2s_box(m2s_boxes(["Column { id: \"r\", padding: 8 }", "Text { id: \"t\", parent_id: \"r\", content: \"短\", color: \"#fff\" }"]), "t")
  assert_eq(b.ink, "")
}

///|
/// A83 `Rgb(1, 2)` 通道不足 —— 回落空串（不拿缺的通道当 0 补）。
test "A83 Rgb 通道不足回落" {
  let b = m2s_box(m2s_boxes(["Column { id: \"r\", padding: 8 }", "Text { id: \"t\", parent_id: \"r\", content: \"缺\", color: Rgb(1, 2) }"]), "t")
  assert_eq(b.ink, "")
}

///|
/// A84 `Rgb(x, y, z)` 非整数 —— 解不出就不猜。
test "A84 Rgb 非整数回落" {
  let b = m2s_box(m2s_boxes(["Column { id: \"r\", padding: 8 }", "Text { id: \"t\", parent_id: \"r\", content: \"脏\", color: Rgb(x, y, z) }"]), "t")
  assert_eq(b.ink, "")
}

///|
/// A85 越界通道钳到 0..255 —— 这是 DEFECT 而不是报错：宿主传来越界值仍要出一张能看的图。
/// `-8 → 00`、`300 → ff`、`42 → 2a`。
test "A85 越界通道钳位" {
  let b = m2s_box(m2s_boxes(["Column { id: \"r\", padding: 8 }", "Text { id: \"t\", parent_id: \"r\", content: \"钳\", color: Rgb(-8, 300, 42) }"]), "t")
  assert_eq(b.ink, "#00ff2a")
}
'''

p = "probe/lumen-moon/m2s_wbtest.mbt"
s = io.open(p, encoding="utf-8").read()
if "A85" in s:
    print("已经加过")
else:
    io.open(p, "w", encoding="utf-8", newline="\n").write(s.rstrip("\n") + "\n" + ADD)
    print("已追加 A80–A85")
