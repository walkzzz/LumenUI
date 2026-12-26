///|
/// M2-G 初始可见性（API 层）。规格卡：docs/规格卡-M2-G-初始可见性.md
/// 两条要钉的事实：首帧就该正确（不是点一下才收敛）；render 回的 state 递给 dispatch 必须同源。

///|
fn m2g_tabs_src() -> String {
  [
    "Column { id: \"root\", spacing: 0 }",
    "Row { id: \"tabs\", parent_id: \"root\", spacing: 0 }",
    "Button { id: \"tab_a\", parent_id: \"tabs\", label: \"全部\", on_tap: \"select:tab_a;show:panel_a;hide:panel_b;hide:panel_c\" }",
    "Button { id: \"tab_b\", parent_id: \"tabs\", label: \"已支付\", on_tap: \"select:tab_b;show:panel_b;hide:panel_a;hide:panel_c\" }",
    "Column { id: \"panel_a\", parent_id: \"root\" }",
    "Text { id: \"pa\", parent_id: \"panel_a\", text: \"全部 12 笔\" }",
    "Column { id: \"panel_b\", parent_id: \"root\", visible: false }",
    "Text { id: \"pb\", parent_id: \"panel_b\", text: \"已支付 9 笔\" }",
    "Column { id: \"panel_c\", parent_id: \"root\", visible: false }",
    "Text { id: \"pc\", parent_id: \"panel_c\", text: \"已取消 3 笔\" }",
  ].join("\n")
}

///|
/// A15 首帧正确：render 只画 panel_a，另两块不在盒表里，且 state 带回初态。
test "A15 visible:false 让首帧就对" {
  let src = m2g_tabs_src()
  let r = lumen_render(src)
  assert_eq(count_of(r, "\"state\":\"hidden=panel_b,panel_c\""), 1)
  assert_eq(count_of(r, "\"id\":\"panel_a\""), 1)
  assert_eq(count_of(r, "\"id\":\"panel_b\""), 0)
  assert_eq(count_of(r, "\"id\":\"pb\""), 0)
  assert_eq(count_of(r, "\"id\":\"panel_c\""), 0)
}

///|
/// A16 同源：把 render 回的 state 递给 dispatch 点「已支付」，面板真的换过来（不是「全显」也不是「没反应」）。
test "A16 render 的 state 递回 dispatch 同源" {
  let src = m2g_tabs_src()
  // 点「已支付」的坐标必须按**这个初态**算（m2f_center 复用 M2-F 留下的 helper）
  let (cx, cy) = m2f_center(src, ["panel_b", "panel_c"], "tab_b")
  assert_true(cx >= 0)
  let out = lumen_dispatch(src, "hidden=panel_b,panel_c", cx, cy)
  assert_eq(count_of(out, "\"handled\":true"), 1)
  assert_eq(count_of(out, "selected=tab_b"), 1)
  // panel_b 回来了，panel_a/panel_c 都不在
  assert_eq(count_of(out, "\"id\":\"panel_b\""), 1)
  assert_eq(count_of(out, "\"id\":\"pb\""), 1)
  assert_eq(count_of(out, "\"id\":\"panel_a\""), 0)
  assert_eq(count_of(out, "\"id\":\"panel_c\""), 0)
}
