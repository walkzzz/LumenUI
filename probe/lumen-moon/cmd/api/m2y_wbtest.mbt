///|
/// M2-Y 白盒用例（cmd/api 边界）：`elev` 必须穿过 JSON 边界，且不许影响命中。
/// 键序（第 29 个、排在 `mask` 之后）由 `check_api` 第 33 段的 `shapeOk` 按契约判——
/// 那里是唯一读契约的地方，用例这边不重复钉死字段名序列（E91）。

///|
/// 一个带 Card 的屏，`extra` 决定 Card 的两个外观字段
fn y_api_screen(extra : String) -> String {
  "Column { id: \"root\", width: 360 }\n" +
  "Card { id: \"c\", parent_id: \"root\", title: \"卡片\"" + extra + "}\n" +
  "Text { id: \"t\", parent_id: \"c\", text: \"内容\" }\n"
}

///|
/// A150：`elev` 三态穿过边界——`-1`（没写）/ `0`（显式贴平）/ `12`，都是十进制文本。
test "A150 elev 穿过边界" {
  let none = lumen_render(y_api_screen(""))
  let zero = lumen_render(y_api_screen(", elevation: 0"))
  let twelve = lumen_render(y_api_screen(", elevation: 12"))
  assert_eq(box_field(none, "c", "elev"), "-1")
  assert_eq(box_field(zero, "c", "elev"), "0")
  assert_eq(box_field(twelve, "c", "elev"), "12")
  // 非 Card 恒 -1，且是**同一个字段**存在（不是缺键）
  assert_eq(box_field(twelve, "t", "elev"), "-1")
  assert_eq(box_field(twelve, "root", "elev"), "-1")
}

///|
/// A151：`radius` 也从 Card 穿出去（复用字段），且**只在 Card/Image 上有非 -1 值**。
test "A151 Card.radius 穿过边界" {
  let out = lumen_render(y_api_screen(", radius: 24"))
  assert_eq(box_field(out, "c", "radius"), "24")
  assert_eq(box_field(out, "t", "radius"), "-1")
}

///|
/// A152：阴影**不参与命中**（规格卡 §3.4 第①条）：Card 带 `elevation` 后，
/// 盒外那圈「看起来是阴影」的像素不属于任何盒——命中结果与不写 `elevation` 时完全相同。
/// 为什么这条必须测：若把阴影做成一个盒（或把命中矩形外扩 `blur`），
/// 用户点卡片旁边的空白会「点中卡片」，而像素判据与盒表判据全都看不出来。
test "A152 阴影不参与命中" {
  let with_elev = y_api_screen(", elevation: 12")
  let without = y_api_screen("")
  let lay_a = lumen_render(with_elev)
  let lay_b = lumen_render(without)
  for id in ["c", "t", "root"] {
    let x = m2x_int(box_field(lay_a, id, "x")) + 2
    let y = m2x_int(box_field(lay_a, id, "y")) + 2
    assert_eq(lumen_hittest(with_elev, x, y), lumen_hittest(without, x, y))
  }
}
