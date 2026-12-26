///|
/// M2-R `ListTile` 的两行与尾随（`subtitle` / `trailing`）。规格卡：docs/规格卡-M2-R-listtile-two-lines.md
///
/// 要钉的事实：`ListTile` 的两行结构与右对齐尾随是**布局/盒表**的事，不是绘制层自己挤出来的
/// ——高度 48/64 由布局核定（E85），盒里必须带 `sub` / `tr`（E84），两侧绘制只许跟随。
///
/// 第一批（本文件上半部）只用「不引用新字段」的行为断言：高度、几何不变、不撑宽。
/// 这样先红是真断言失败，而不是「结构体缺字段」的编译错掩盖一切。

///|
fn m2r_boxes(lines : Array[String]) -> Array[Box] {
  layout_screen(check_file(lines).nodes)
}

///|
fn m2r_box(boxes : Array[Box], id : String) -> Box {
  for b in boxes {
    if b.id == id {
      return b
    }
  }
  abort("m2r_box 找不到 " + id + "；盒数 " + boxes.length().to_string())
}

///|
fn m2r_src(extra : String) -> Array[String] {
  [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "ListTile { id: \"t\", parent_id: \"root\"" + extra + " }",
  ]
}

///|
/// A59 高度只由「有没有副行」决定：有副行 64，没有 48。
test "A59 ListTile 高度 48/64" {
  assert_eq(m2r_box(m2r_boxes(m2r_src(", title: \"主行\", subtitle: \"副行\"")), "t").h, 64)
  assert_eq(m2r_box(m2r_boxes(m2r_src(", title: \"主行\"")), "t").h, 48)
}

///|
/// A61 不写 ≡ 写空串（高度侧）：空副行仍是 48，不是「有副行的高度、空内容」。
test "A61 空副行等于没有副行" {
  assert_eq(m2r_box(m2r_boxes(m2r_src(", title: \"主行\", subtitle: \"\"")), "t").h, 48)
}

///|
/// A62 trailing 不改几何：加不加尾随，盒的 x/y/w/h 全同（尾随只进盒、只影响绘制）。
test "A62 尾随不改几何" {
  let a = m2r_box(m2r_boxes(m2r_src(", title: \"主行\", trailing: \"¥ 189\"")), "t")
  let b = m2r_box(m2r_boxes(m2r_src(", title: \"主行\"")), "t")
  assert_eq(a.x, b.x)
  assert_eq(a.y, b.y)
  assert_eq(a.w, b.w)
  assert_eq(a.h, b.h)
}

///|
/// A64 副行不撑宽：副行比标题长得多，盒宽仍等于父内容宽（不做内在宽度膨胀）。
test "A64 副行不撑宽" {
  let long = "这是一句很长很长的副标题，长到超过容器宽度"
  let w1 = m2r_box(m2r_boxes(m2r_src(", title: \"短\", subtitle: \"" + long + "\"")), "t").w
  let w2 = m2r_box(m2r_boxes(m2r_src(", title: \"短\"")), "t").w
  assert_eq(w1, w2)
}

///|
/// A66 长副行不撑高：高度是 64 这个常数，不是「按字数长高」。
test "A66 长副行高度固定" {
  let long = "很长很长很长很长很长很长很长很长很长很长"
  let h = m2r_box(m2r_boxes(m2r_src(", title: \"短\", subtitle: \"" + long + "\"")), "t").h
  assert_eq(h, 64)
}

///|
/// A60 两个新字段原样进盒：副行与尾随都是声明里那串字（不截断、不改写）。
test "A60 sub/tr 原样进盒" {
  let b = m2r_box(m2r_boxes(m2r_src(", title: \"主行\", subtitle: \"副行\", trailing: \"¥ 189\"")), "t")
  assert_eq(b.sub, "副行")
  assert_eq(b.tr, "¥ 189")
  // 其它组件恒空串（不假装有副行）
  let c = m2r_box(m2r_boxes(m2r_src(", title: \"主行\"")), "t")
  assert_eq(c.sub, "")
  assert_eq(c.tr, "")
}

///|
/// A63 盒 JSON 键序：label → sub → tr（三者相邻，`label` 之后就是它的第二行与尾随）。
test "A63 盒 JSON 键序" {
  let js = layout_json(m2r_boxes(m2r_src(", title: \"主行\", subtitle: \"副行\", trailing: \"尾\"")), )
  assert_true(js.contains("\"label\":\"主行\",\"sub\":\"副行\",\"tr\":\"尾\",\"src\":"))
}

///|
/// A67 非 ListTile 的组件即使写了 subtitle/trailing（schema 会拒），盒里也不会带出内容。
test "A67 sub/tr 只对 ListTile 有值" {
  let b = m2r_box(m2r_boxes(m2r_src(", title: \"主行\", subtitle: \"副行\"")), "t")
  assert_eq(b.sub, "副行")
  let btn = m2r_box(
    m2r_boxes([
      "Column { id: \"root\", padding: 16 }",
      "Button { id: \"b\", parent_id: \"root\", label: \"x\" }",
    ]),
    "b",
  )
  assert_eq(btn.sub, "")
  assert_eq(btn.tr, "")
}
