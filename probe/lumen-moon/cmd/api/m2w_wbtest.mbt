///|
/// M2-W `Dialog.mask` 的跨边界断言 + 一条**共用的按盒取字段计数器**。
///
/// 为什么要这个 helper：本段给盒表加了第 28 个字段 `mask`，于是所有「钉盒尾巴整串」的
/// 老断言（`"frac":0}`）一次全红——`m2k`/`m2l`/`m2p` 各有一处。那是**用例的写法问题**，
/// 不是实现回归：场里 5 条红全在这一型。按 E91 的正解，判据只该判「目标字段」，
/// 不该判「整条尾巴」（尾巴必然随字段增加而变）。
fn m2w_field_count(json : String, field : String, value : String) -> Int {
  // 值后面必须是分隔符（`,` 或 `}`）：否则 `"frac":9000` 会被 `"frac":900` 命中
  count_of(json, "\"" + field + "\":" + value + ",") +
  count_of(json, "\"" + field + "\":" + value + "}")
}

///|
/// A120 `mask` 必须穿过边界：`lumen_render` 的回包里能按「哪个盒的哪个字段」取到它。
test "A120 mask 穿过边界" {
  let out = lumen_render(
    "Column { id: \"root\", spacing: 8 }\n" +
    "Dialog { id: \"d1\", parent_id: \"root\", title: \"删？\", mask: true }\n" +
    "Dialog { id: \"d2\", parent_id: \"root\", title: \"改？\" }\n",
  )
  assert_eq(box_field(out, "d1", "mask"), "true")
  assert_eq(box_field(out, "d2", "mask"), "false")
  // root 是 Column：恒 false
  assert_eq(box_field(out, "root", "mask"), "false")
}

///|
/// A121 代号 `lumen_dispatch` 也一样（状态串不该影响遮罩——遮罩只来自声明）。
/// E72：`prog`/`frac`/`mask` 这类「由声明决定」的字段不许被状态串改写。
test "A121 dispatch 不改遮罩" {
  let src = "Column { id: \"root\" }\n" +
    "Dialog { id: \"d\", parent_id: \"root\", title: \"删？\", mask: true }\n"
  let out = lumen_dispatch(src, "hidden=nope", -1, -1)
  assert_eq(box_field(out, "d", "mask"), "true")
  let out2 = lumen_dispatch(src, "selected=d", -1, -1)
  assert_eq(box_field(out2, "d", "mask"), "true")
}

///|
/// A122 闸门边界不变（本段零改动）：非 Dialog 写 `mask` → `E1a`；`mask: 1` → `E1b`。
test "A122 闸门边界不动" {
  let bad = lumen_render(
    "Column { id: \"root\" }\n" +
    "Text { id: \"t\", parent_id: \"root\", text: \"x\", mask: true }\n",
  )
  assert_true(bad.contains("E1a"))
  let bad2 = lumen_render(
    "Column { id: \"root\" }\n" +
    "Dialog { id: \"d\", parent_id: \"root\", mask: 1 }\n",
  )
  assert_true(bad2.contains("E1b"))
}
