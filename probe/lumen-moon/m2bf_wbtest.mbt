///|
/// M2-BF：模态焦点圈 + Escape（借 CUI 的 Overlay 焦点作用域）。
/// 判据见 docs/规格卡-M2-BF-modal-focus.md 与 docs/准出判据.md E131。
fn m2bf_src() -> Array[Node] {
  mount_nodes([
    "Stack { id: \"root\", padding: 0 }",
    "Column { id: \"bg\", parent_id: \"root\", spacing: 8, padding: 16 }",
    "Button { id: \"bg1\", parent_id: \"bg\", label: \"背景一\", on_tap: \"hide:hint\" }",
    "Button { id: \"bg2\", parent_id: \"bg\", label: \"背景二\", on_tap: \"hide:hint\" }",
    "Text { id: \"hint\", parent_id: \"bg\", text: \"提示\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"确认\", closable: true, mask: true, on_close: \"hide:dlg\" }",
    "Row { id: \"acts\", parent_id: \"dlg\", spacing: 12 }",
    "Button { id: \"cancel\", parent_id: \"acts\", label: \"取消\", on_tap: \"hide:dlg\" }",
    "Button { id: \"ok\", parent_id: \"acts\", label: \"删除\", on_tap: \"hide:dlg\" }",
  ])
}

///|
fn m2bf_focusables(nodes : Array[Node], state : String) -> String {
  let ids : Array[String] = []
  for n in semantics_of(nodes, state) {
    if n.actions.length() > 0 {
      ids.push(n.id)
    }
  }
  ids.join(",")
}

///|
test "S53 模态焦点圈：可见 mask Dialog 时 Tab/Shift+Tab 只在其子树环绕" {
  let nodes = m2bf_src()
  // 全表（语义 actions 非空）顺序：背景两个 + Dialog 子树三个
  assert_eq(m2bf_focusables(nodes, ""), "bg1,bg2,cancel,ok,dlg__close")
  let k1 = key(nodes, "", "Tab")
  assert_true(k1.handled)
  assert_eq(k1.focus, "cancel")
  assert_eq(k1.state, "focus=cancel")
  let k2 = key(nodes, k1.state, "Tab")
  assert_eq(k2.focus, "ok")
  let k3 = key(nodes, k2.state, "Tab")
  assert_eq(k3.focus, "dlg__close")
  // 两端环绕：最后一个 Tab 回到作用域第一个
  let k4 = key(nodes, k3.state, "Tab")
  assert_eq(k4.focus, "cancel")
  // Shift+Tab：无焦点落作用域最后一个；从 cancel 反向绕到 dlg__close
  let kb0 = key(nodes, "", "Shift+Tab")
  assert_eq(kb0.focus, "dlg__close")
  let kb1 = key(nodes, k1.state, "Shift+Tab")
  assert_eq(kb1.focus, "dlg__close")
  // 背景按钮全程不出现在焦点里
  assert_true(!k1.state.contains("bg1"))
  assert_true(!k2.state.contains("bg2"))
  assert_true(!k4.state.contains("bg1"))
  // 焦点不改几何（每一步盒表与同 state 的 view_state 一致）
  let (_, b0) = view_state(nodes, "")
  assert_eq(m2bd_geom(k1.boxes), m2bd_geom(b0))
  assert_eq(m2bd_geom(k3.boxes), m2bd_geom(b0))
  // 焦点在作用域外（背景）→ 按无效清掉；Tab 从空起落作用域第一个
  let ko = key(nodes, "focus=bg1", "Tab")
  assert_true(ko.handled)
  assert_eq(ko.focus, "cancel")
  assert_eq(ko.state, "focus=cancel")
  let ke = key(nodes, "focus=bg1", "Enter")
  assert_true(!ke.handled)
  assert_eq(ke.focus, "")
  assert_eq(ke.state, "")
  // 关闭 Dialog（hidden=dlg）→ 无模态、Tab 回到全表：bg1,bg2
  let kh = key(nodes, "hidden=dlg", "Tab")
  assert_true(kh.handled)
  assert_eq(kh.focus, "bg1")
  let kh2 = key(nodes, "hidden=dlg", "Shift+Tab")
  assert_eq(kh2.focus, "bg2")
}

///|
test "S54 Escape：关闭模态 Dialog 并清焦点；无 on_close / 动作失败不改焦点" {
  let nodes = m2bf_src()
  // 焦点在 Dialog 内：Escape 走 on_close（hide:dlg）→ handled=true、hidden=dlg、focus 清空
  let e1 = key(nodes, "focus=ok", "Escape")
  assert_true(e1.handled)
  assert_eq(e1.focus, "")
  assert_eq(e1.state, "hidden=dlg")
  // 盒表里 Dialog 与其子树都不在了，fo 全 false
  let mut gone = true
  for b in e1.boxes {
    if b.id == "dlg" || b.id == "ok" || b.id == "dlg__close" || b.id == "cancel" {
      gone = false
    }
    if b.fo {
      gone = false
    }
  }
  assert_true(gone)
  // 再按一次：没有模态 Dialog → handled=false、焦点空、状态原样
  let e2 = key(nodes, e1.state, "Escape")
  assert_true(!e2.handled)
  assert_eq(e2.focus, "")
  assert_eq(e2.state, "hidden=dlg")
  // 没有焦点时按 Escape 也能关（关闭不要求焦点在 Dialog 里）
  let e3 = key(nodes, "", "Escape")
  assert_true(e3.handled)
  assert_eq(e3.state, "hidden=dlg")
  // on_close 为空：仍是模态（Tab 圈在子树里），但 Escape handled=false、不改焦点
  let no_close = mount_nodes([
    "Stack { id: \"root\" }",
    "Button { id: \"bg\", parent_id: \"root\", label: \"背景\", on_tap: \"hide:hint\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"只读\", mask: true }",
    "Button { id: \"inside\", parent_id: \"dlg\", label: \"里面\", on_tap: \"hide:hint\" }",
  ])
  let nt = key(no_close, "", "Tab")
  assert_eq(nt.focus, "inside")
  let ne = key(no_close, "focus=inside", "Escape")
  assert_true(!ne.handled)
  assert_eq(ne.focus, "inside")
  assert_eq(ne.state, "focus=inside")
  // on_close 动作走不通（show:ghost 目标不存在）→ handled=false、不改焦点、状态原样
  let bad_close = mount_nodes([
    "Stack { id: \"root\" }",
    "Button { id: \"bg\", parent_id: \"root\", label: \"背景\", on_tap: \"hide:hint\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"坏关闭\", mask: true, on_close: \"show:ghost\" }",
    "Button { id: \"inside\", parent_id: \"dlg\", label: \"里面\", on_tap: \"hide:hint\" }",
  ])
  let be = key(bad_close, "focus=inside", "Escape")
  assert_true(!be.handled)
  assert_eq(be.focus, "inside")
  assert_eq(be.state, "focus=inside")
}

///|
test "S55 无模态 / 非 mask Dialog：行为不变；12 屏仅 05_dialog 有模态" {
  // 非 mask Dialog 不是模态：Tab 走全表（背景 bg1 先），Escape 仍是未知键
  let plain = mount_nodes([
    "Stack { id: \"root\" }",
    "Column { id: \"bg\", parent_id: \"root\" }",
    "Button { id: \"bg1\", parent_id: \"bg\", label: \"背景一\", on_tap: \"hide:hint\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"普通\", closable: true, on_close: \"hide:dlg\" }",
    "Button { id: \"inside\", parent_id: \"dlg\", label: \"里面\", on_tap: \"hide:hint\" }",
  ])
  let p1 = key(plain, "", "Tab")
  assert_true(p1.handled)
  assert_eq(p1.focus, "bg1")
  let p2 = key(plain, p1.state, "Tab")
  assert_eq(p2.focus, "inside")
  let p3 = key(plain, p2.state, "Tab")
  assert_eq(p3.focus, "dlg__close")
  let pe = key(plain, "focus=bg1", "Escape")
  assert_true(!pe.handled)
  assert_eq(pe.focus, "bg1")
  assert_eq(pe.state, "focus=bg1")
  // 无 Dialog 的旧样本：Escape 仍是未知键
  let old = m2bd_src()
  let oe = key(old, "disabled=off;focus=cb", "Escape")
  assert_true(!oe.handled)
  assert_eq(oe.focus, "cb")
  assert_eq(oe.state, "disabled=off;focus=cb")
  // 12 屏语料：只有 05_dialog 有可见 mask Dialog；它的 Tab 序 = 作用域序
  let modal_screens : Array[String] = []
  for pair in corpus() {
    let name = pair.0
    let ns = mount_nodes(pair.1)
    let (_, bs) = view_state(ns, "")
    let mut has_modal = false
    for b in bs {
      if b.kind == "Dialog" && b.mask && b.vis {
        has_modal = true
      }
    }
    if has_modal {
      modal_screens.push(name)
    }
    let st0 = encode_state(init_state(ns))
    let esc = key(ns, st0, "Escape")
    if !has_modal {
      assert_true(!esc.handled)
    }
  }
  assert_eq(modal_screens.join(","), "05_dialog")
  let c5 = mount_nodes(corpus()[4].1)
  let t1 = key(c5, "", "Tab")
  assert_eq(t1.focus, "cancel")
  let t2 = key(c5, t1.state, "Tab")
  assert_eq(t2.focus, "ok")
  let t3 = key(c5, t2.state, "Tab")
  assert_eq(t3.focus, "confirm__close")
  let t4 = key(c5, t3.state, "Tab")
  assert_eq(t4.focus, "cancel")
  let e5 = key(c5, t2.state, "Escape")
  assert_true(e5.handled)
  assert_true(e5.state.contains("hidden=confirm"))
  assert_eq(e5.focus, "")
}
