///|
/// M2-BD：焦点片段与键盘路由（借 CUI 的焦点片段/无坐标键盘事件）。
/// 判据见 docs/规格卡-M2-BD-focus-key.md 与 docs/准出判据.md E129。
fn m2bd_src() -> Array[Node] {
  mount_nodes([
    "Column { id: \"root\", spacing: 6, padding: 12 }",
    "Text { id: \"title\", parent_id: \"root\", text: \"表单\" }",
    "Button { id: \"go\", parent_id: \"root\", label: \"去\", on_tap: \"hide:hint\" }",
    "Button { id: \"dead\", parent_id: \"root\", label: \"哑\" }",
    "Button { id: \"off\", parent_id: \"root\", label: \"禁\", enabled: false, on_tap: \"hide:hint\" }",
    "Button { id: \"busy\", parent_id: \"root\", label: \"忙\", loading: true, on_tap: \"hide:hint\" }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同意\" }",
    "Switch { id: \"sw\", parent_id: \"root\", label: \"通知\" }",
    "Tabs { id: \"tabs\", parent_id: \"root\" }",
    "Button { id: \"t1\", parent_id: \"tabs\", label: \"甲\" }",
    "Button { id: \"t2\", parent_id: \"tabs\", label: \"乙\" }",
    "TextField { id: \"name\", parent_id: \"root\", placeholder: \"姓名\" }",
    "ListTile { id: \"li\", parent_id: \"root\", title: \"行\", on_tap: \"hide:hint\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ])
}

///|
fn m2bd_focusables(nodes : Array[Node], state : String) -> String {
  let ids : Array[String] = []
  for n in semantics_of(nodes, state) {
    if n.actions.length() > 0 {
      ids.push(n.id)
    }
  }
  ids.join(",")
}

///|
fn m2bd_focused(nodes : Array[Node], state : String) -> String {
  let ids : Array[String] = []
  for n in semantics_of(nodes, state) {
    if n.focused {
      ids.push(n.id)
    }
  }
  ids.join(",")
}

///|
/// M2-BE：焦点环落地后 boxes 多了第 38 字段 fo；M2-BD 的「焦点不改几何」断言改比几何四量。
fn m2bd_geom(boxes : Array[Box]) -> String {
  let parts : Array[String] = []
  for b in boxes {
    parts.push(
      b.id + ":" + b.x.to_string() + "," + b.y.to_string() + "," + b.w.to_string() + "," + b.h.to_string(),
    )
  }
  parts.join("|")
}

///|
fn m2bd_box_center(boxes : Array[Box], id : String) -> (Int, Int) {
  for b in boxes {
    if b.id == id {
      return (b.x + b.w / 2, b.y + b.h / 2)
    }
  }
  (-1, -1)
}

///|
test "S47 focus 段：解析/重写/段序与旧状态串不变" {
  assert_eq(parse_focus(""), "")
  assert_eq(parse_focus("focus=go"), "go")
  assert_eq(parse_focus("checked=cb;focus=go"), "go")
  assert_eq(parse_focus("focus=go;focus=sw"), "go")
  assert_eq(parse_focus("checked=cb"), "")
  assert_eq(with_focus("", "go"), "focus=go")
  assert_eq(with_focus("focus=go", ""), "")
  assert_eq(with_focus("checked=cb;focus=go", "sw"), "checked=cb;focus=sw")
  assert_eq(with_focus("focus=go;selected=t1", "sw"), "selected=t1;focus=sw")
  // 重复 focus 收成唯一一条；其他未知段原样保留
  assert_eq(with_focus("focus=go;foo=1;focus=sw", "cb"), "foo=1;focus=cb")
  assert_eq(with_focus("foo=1;focus=go", ""), "foo=1")
  // 旧串（无 focus）经 parse/encode 逐字节不变
  assert_eq(with_focus("hidden=h1;selected=s1;checked=cb", "cb"), "hidden=h1;selected=s1;checked=cb;focus=cb")
  let nodes = m2bd_src()
  let st0 = encode_state(init_state(nodes))
  assert_eq(st0, "disabled=off")
  let d = dispatch(nodes, "disabled=off;focus=go", -9, -9)
  assert_eq(parse_focus(d.state), "go")
  assert_eq(d.state, "disabled=off;focus=go")
}

///|
test "S48 可聚焦 == 语义 actions 非空；focused 只对可聚焦节点为真" {
  let nodes = m2bd_src()
  let st0 = encode_state(init_state(nodes))
  assert_eq(st0, "disabled=off")
  assert_eq(m2bd_focusables(nodes, st0), "go,cb,sw,t1,t2,name,li")
  assert_eq(m2bd_focusables(nodes, "disabled=off;focus=cb"), "go,cb,sw,t1,t2,name,li")
  assert_eq(m2bd_focused(nodes, st0), "")
  assert_eq(m2bd_focused(nodes, "disabled=off;focus=cb"), "cb")
  assert_eq(m2bd_focused(nodes, "disabled=off;focus=t2"), "t2")
  // 不可聚焦/不存在/被隐藏的焦点 id 不虚报 focused
  assert_eq(m2bd_focused(nodes, "disabled=off;focus=off"), "")
  assert_eq(m2bd_focused(nodes, "disabled=off;focus=title"), "")
  assert_eq(m2bd_focused(nodes, "disabled=off;focus=ghost"), "")
  assert_eq(m2bd_focused(nodes, "disabled=off;focus=busy"), "")
}

///|
test "S49 Tab/Shift+Tab：盒表顺序环绕、跳过不可聚焦；焦点不改几何" {
  let nodes = m2bd_src()
  let st0 = encode_state(init_state(nodes))
  let k1 = key(nodes, st0, "Tab")
  assert_true(k1.handled)
  assert_eq(k1.focus, "go")
  assert_eq(k1.state, "disabled=off;focus=go")
  let k2 = key(nodes, k1.state, "Tab")
  assert_eq(k2.focus, "cb")
  // Shift+Tab 从第一个绕回最后一个
  let kb = key(nodes, k1.state, "Shift+Tab")
  assert_true(kb.handled)
  assert_eq(kb.focus, "li")
  // 没有焦点时 Shift+Tab 落在最后一个；Tab 落在第一个
  let k0 = key(nodes, st0, "Shift+Tab")
  assert_eq(k0.focus, "li")
  // 从最后一个 Tab 绕回第一个
  let kw = key(nodes, k0.state, "Tab")
  assert_eq(kw.focus, "go")
  // 从 cb 往后跳过 off/busy/dead → sw
  let ks = key(nodes, k2.state, "Tab")
  assert_eq(ks.focus, "sw")
  // 焦点不改几何：任何一步的盒表与同 state 的 view_state 盒逐字节相同
  let (_, b0) = view_state(nodes, st0)
  assert_eq(m2bd_geom(kb.boxes), m2bd_geom(b0))
  assert_eq(m2bd_geom(k2.boxes), m2bd_geom(b0))
  // 无效焦点被归一清掉；Tab 从无效焦点起从第一个开始
  let ki = key(nodes, "disabled=off;focus=off", "Tab")
  assert_true(ki.handled)
  assert_eq(ki.focus, "go")
  let kx = key(nodes, "disabled=off;focus=ghost", "Enter")
  assert_true(!kx.handled)
  assert_eq(kx.focus, "")
  assert_eq(kx.state, "disabled=off")
  // 没有可聚焦节点：Tab handled=false、焦点空、状态不变
  let empty = mount_nodes([
    "Column { id: \"root\" }",
    "Text { id: \"t\", parent_id: \"root\", text: \"只有字\" }",
  ])
  let ke = key(empty, "", "Tab")
  assert_true(!ke.handled)
  assert_eq(ke.focus, "")
  assert_eq(ke.state, "")
}

///|
test "S50 Enter/Space 按 id 激活（与点中心同源、不走坐标）与 Close/TextField/未知键" {
  let nodes = m2bd_src()
  let st0 = "disabled=off"
  // Button on_tap：Enter 与「点按钮中心」states/box 数逐项一致
  let s_go = "disabled=off;focus=go"
  let ae = key(nodes, s_go, "Enter")
  assert_true(ae.handled)
  assert_eq(ae.focus, "go")
  let (_, boxes0) = view_state(nodes, s_go)
  let (cx, cy) = m2bd_box_center(boxes0, "go")
  let d = dispatch(nodes, s_go, cx, cy)
  assert_eq(ae.state, d.state)
  assert_eq(ae.handled, d.handled)
  assert_eq(ae.state, "hidden=hint;focus=go")
  // Space 与 Enter 等价
  let sp = key(nodes, s_go, "Space")
  assert_eq(sp.state, ae.state)
  assert_eq(sp.handled, true)
  // Checkbox：Enter 翻转（toggle 本体），焦点仍在
  let ac = key(nodes, "disabled=off;focus=cb", "Enter")
  assert_true(ac.handled)
  assert_eq(parse_focus(ac.state), "cb")
  assert_true(ac.state.contains("checked=cb"))
  // Tabs 段：Enter 走 select 本体
  let at = key(nodes, "disabled=off;focus=t2", "Enter")
  assert_true(at.handled)
  assert_eq(parse_focus(at.state), "t2")
  assert_true(at.state.contains("selected=t2"))
  // TextField：Enter 不激活（输入归 lumen_input），焦点保持、状态不变
  let af = key(nodes, "disabled=off;focus=name", "Enter")
  assert_true(!af.handled)
  assert_eq(af.focus, "name")
  assert_eq(af.state, "disabled=off;focus=name")
  // 未知键：handled=false，不改焦点
  let au = key(nodes, "disabled=off;focus=cb", "Escape")
  assert_true(!au.handled)
  assert_eq(au.focus, "cb")
  assert_eq(au.state, "disabled=off;focus=cb")
  // Dialog 的合成 Close：Enter 触发父 on_close，关闭后该 Close 不再可聚焦 → 焦点清空
  let dlg = mount_nodes([
    "Stack { id: \"root\" }",
    "Dialog { id: \"confirm\", parent_id: \"root\", title: \"确认\", closable: true, on_close: \"hide:confirm\" }",
  ])
  let dst = encode_state(init_state(dlg))
  let t1 = key(dlg, dst, "Tab")
  assert_eq(t1.focus, "confirm__close")
  let ent = key(dlg, t1.state, "Enter")
  assert_true(ent.handled)
  assert_eq(ent.focus, "")
  assert_true(ent.state.contains("hidden=confirm"))
  assert_true(!ent.state.contains("focus="))
}
