///|
/// M2-G 初始可见性。规格卡：docs/规格卡-M2-G-初始可见性.md
/// 一条要钉的事实：`visible: false` 从「语法闸门放行的空话」变成「初态不可见」，
/// 且初态与运行态共用同一套 hidden 段（没有第二套真相）。

///|
fn m2g_nodes() -> Array[Node] {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, width: Pct(100) }",
    "Column { id: \"panel_a\", parent_id: \"root\" }",
    "Text { id: \"pa\", parent_id: \"panel_a\", text: \"A\" }",
    "Column { id: \"panel_b\", parent_id: \"root\", visible: false }",
    "Text { id: \"pb\", parent_id: \"panel_b\", text: \"B\" }",
    "Column { id: \"panel_c\", parent_id: \"root\", visible: false }",
    "Column { id: \"inner\", parent_id: \"panel_c\", visible: false }",
    "Text { id: \"pc\", parent_id: \"inner\", text: \"C\" }",
    "Text { id: \"tail\", parent_id: \"root\", text: \"尾\", visible: true }",
  ]
  check_file(src).nodes
}

///|
/// S16 `visible:false` 折成初态 hidden：取最上层（子也写了就不重复），`visible:true` 无副作用。
test "S16 visible:false 折成初态 hidden 且只留最上层" {
  let hidden = init_hidden(m2g_nodes())
  // panel_c 与它的子 inner 都写了 visible:false → 只留 panel_c
  assert_eq(hidden_state(hidden), "hidden=panel_b,panel_c")
  // visible:true 与不写等价
  assert_false(in_list(hidden, "tail"))
  assert_false(in_list(hidden, "panel_a"))
}

///|
/// S17 初态与手动写 hidden 同源：两条路得到的盒表必须逐字段一致，否则就是第二套真相。
test "S17 初态与手写 hidden 渲染同源" {
  let nodes = m2g_nodes()
  let a = layout_screen(filter_hidden(nodes, init_hidden(nodes)))
  let b = layout_screen(filter_hidden(nodes, ["panel_b", "panel_c"]))
  assert_eq(a.length(), b.length())
  let mut i = 0
  while i < a.length() {
    assert_eq(a[i].id, b[i].id)
    assert_eq(a[i].y, b[i].y)
    assert_eq(a[i].h, b[i].h)
    i = i + 1
  }
  // 子树整体不见：pb / pc / inner 都不在
  for gone in ["panel_b", "pb", "panel_c", "inner", "pc"] {
    let mut found = false
    for bx in a {
      if bx.id == gone {
        found = true
      }
    }
    assert_false(found)
  }
}
