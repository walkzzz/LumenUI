///|
/// M2-H `tone`：把 `variant` 从声明语汇搬到绘制语汇。规格卡：docs/规格卡-M2-H-tone.md
/// 钉两件事：四个值各有可辨语义；tone 是纯绘制属性，**不许碰几何**。

///|
fn m2h_nodes() -> Array[Node] {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8 }",
    "Button { id: \"b_primary\", parent_id: \"root\", label: \"登录\" }",
    "Button { id: \"b_danger\", parent_id: \"root\", label: \"删除\", variant: Danger }",
    "Button { id: \"b_second\", parent_id: \"root\", label: \"取消\", variant: Secondary }",
    "Button { id: \"b_ghost\", parent_id: \"root\", label: \"全部\", variant: Ghost }",
    "Button { id: \"b_expl\", parent_id: \"root\", label: \"显式主色\", variant: Primary }",
    "Button { id: \"b_lower\", parent_id: \"root\", label: \"小写\", variant: GHOST }",
    "Text { id: \"t\", parent_id: \"root\", text: \"标题\", variant: Danger }",
  ]
  check_file(src).nodes
}

///|
/// S18 `tone_of`：四值正确、缺省 primary、非 Button 给空串（不假装有语义）。
test "S18 tone 只对 Button 生效且缺省 primary" {
  for b in layout_screen(m2h_nodes()) {
    let got = b.tone
    let want = match b.id {
      "b_primary" => "primary"
      "b_danger" => "danger"
      "b_second" => "secondary"
      "b_ghost" => "ghost"
      "b_expl" => "primary"
      "b_lower" => "ghost"
      "t" => ""
      _ => got
    }
    assert_eq(got, want)
  }
}

///|
/// S19 tone 是纯绘制属性：同一份语料换 variant，所有盒的几何必须逐字段相同。
test "S19 tone 不影响几何" {
  let a : Array[String] = [
    "Column { id: \"root\", spacing: 8 }",
    "Button { id: \"x\", parent_id: \"root\", label: \"按钮\", variant: Primary }",
  ]
  let b : Array[String] = [
    "Column { id: \"root\", spacing: 8 }",
    "Button { id: \"x\", parent_id: \"root\", label: \"按钮\", variant: Danger }",
  ]
  let ba = layout_screen(check_file(a).nodes)
  let bb = layout_screen(check_file(b).nodes)
  assert_eq(ba.length(), bb.length())
  let mut i = 0
  while i < ba.length() {
    assert_eq(ba[i].tone, if ba[i].kind == "Button" { "primary" } else { "" })
    assert_eq(bb[i].tone, if bb[i].kind == "Button" { "danger" } else { "" })
    assert_eq(ba[i].x, bb[i].x)
    assert_eq(ba[i].y, bb[i].y)
    assert_eq(ba[i].w, bb[i].w)
    assert_eq(ba[i].h, bb[i].h)
    i = i + 1
  }
}
