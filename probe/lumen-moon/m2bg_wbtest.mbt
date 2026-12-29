///|
/// M2-BG：方向键焦点导航（空间选焦）。判据见 docs/规格卡-M2-BG-arrow-focus.md 与 docs/准出判据.md E132。
fn m2bg_src() -> Array[Node] {
  mount_nodes([
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Row { id: \"r1\", parent_id: \"root\", spacing: 12 }",
    "Button { id: \"a1\", parent_id: \"r1\", label: \"1\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Button { id: \"a2\", parent_id: \"r1\", label: \"2\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Button { id: \"a3\", parent_id: \"r1\", label: \"3\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Row { id: \"r2\", parent_id: \"root\", spacing: 12 }",
    "Button { id: \"b1\", parent_id: \"r2\", label: \"4\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Button { id: \"b2\", parent_id: \"r2\", label: \"5\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Button { id: \"b3\", parent_id: \"r2\", label: \"6\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ])
}

///|
fn m2bg_diag_src() -> Array[Node] {
  mount_nodes([
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Row { id: \"r1\", parent_id: \"root\", spacing: 12 }",
    "Button { id: \"s\", parent_id: \"r1\", label: \"S\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Button { id: \"f\", parent_id: \"r1\", label: \"F\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Row { id: \"r2\", parent_id: \"root\", spacing: 12 }",
    "Text { id: \"pad\", parent_id: \"r2\", text: \"-\", width: Px(28), height: Px(40) }",
    "Button { id: \"d\", parent_id: \"r2\", label: \"D\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ])
}

///|
fn m2bg_center(boxes : Array[Box], id : String) -> (Int, Int) {
  for b in boxes {
    if b.id == id {
      return (b.x + b.w / 2, b.y + b.h / 2)
    }
  }
  (-1, -1)
}

///|
test "S56 方向键空间选焦：2×3 网格四向、边界不环绕、几何不改" {
  let nodes = m2bg_src()
  let (_, b0) = view_state(nodes, "")
  // 网格几何：r1 行 a1/a2/a3 同 y，r2 行 b1/b2/b3 在下方且列对齐
  assert_eq(m2bg_center(b0, "a1").1, m2bg_center(b0, "a2").1)
  assert_eq(m2bg_center(b0, "a1").0, m2bg_center(b0, "b1").0)
  assert_true(m2bg_center(b0, "b1").1 > m2bg_center(b0, "a1").1)
  // Tab 起步 → a1；右移 a1→a2→a3；a3 再右无候选（不环绕）
  let t0 = key(nodes, "", "Tab")
  assert_eq(t0.focus, "a1")
  let r1 = key(nodes, t0.state, "ArrowRight")
  assert_true(r1.handled)
  assert_eq(r1.focus, "a2")
  assert_eq(r1.state, "focus=a2")
  let r2 = key(nodes, r1.state, "ArrowRight")
  assert_true(r2.handled)
  assert_eq(r2.focus, "a3")
  let r3 = key(nodes, r2.state, "ArrowRight")
  assert_true(!r3.handled)
  assert_eq(r3.focus, "a3")
  assert_eq(r3.state, "focus=a3")
  // 下移：a1→b1、a2→b2；上移：b2→a2、b3→a3
  let d1 = key(nodes, "focus=a1", "ArrowDown")
  assert_true(d1.handled)
  assert_eq(d1.focus, "b1")
  let d2 = key(nodes, "focus=a2", "ArrowDown")
  assert_eq(d2.focus, "b2")
  let u1 = key(nodes, "focus=b2", "ArrowUp")
  assert_true(u1.handled)
  assert_eq(u1.focus, "a2")
  let u2 = key(nodes, "focus=b3", "ArrowUp")
  assert_eq(u2.focus, "a3")
  // 左移：a3→a2、b3→b2
  let l1 = key(nodes, "focus=a3", "ArrowLeft")
  assert_eq(l1.focus, "a2")
  let l2 = key(nodes, "focus=b3", "ArrowLeft")
  assert_eq(l2.focus, "b2")
  // 边界：顶行上移 / 底行下移 / 首列左移 → handled=false、不改焦点
  let e1 = key(nodes, "focus=a1", "ArrowUp")
  assert_true(!e1.handled)
  assert_eq(e1.focus, "a1")
  let e2 = key(nodes, "focus=b1", "ArrowDown")
  assert_true(!e2.handled)
  assert_eq(e2.focus, "b1")
  assert_eq(e2.state, "focus=b1")
  let e3 = key(nodes, "focus=b1", "ArrowLeft")
  assert_true(!e3.handled)
  assert_eq(e3.focus, "b1")
  // 每步几何不改、fo == focus
  for (k, arrow, want) in [("focus=a1", "ArrowDown", "b1"), ("focus=a2", "ArrowDown", "b2"),
                           ("focus=b3", "ArrowUp", "a3"), ("focus=a3", "ArrowLeft", "a2")] {
    let kk = key(nodes, k, arrow)
    assert_eq(kk.focus, want)
    assert_eq(m2bd_geom(kk.boxes), m2bd_geom(b0))
    let mut fo = ""
    for b in kk.boxes {
      if b.fo {
        fo = b.id
      }
    }
    assert_eq(fo, kk.focus)
  }
}

///|
test "S57 垂直偏差罚分：正对较远胜过斜着较近（score = 主轴 + 2×垂直）" {
  let nodes = m2bg_diag_src()
  let (_, bs) = view_state(nodes, "")
  // 布局事实：s 与 f 同行；d 在下一行且相对 s 右移不到 f 那么远
  let (sx, sy) = m2bg_center(bs, "s")
  let (fx, fy) = m2bg_center(bs, "f")
  let (dx, dy) = m2bg_center(bs, "d")
  assert_eq(sy, fy)
  assert_true(dy > sy)
  assert_true(dx > sx)
  assert_true(dx - sx < fx - sx)
  // 从 s 右移：d 的主轴更近但斜着（42 vs 92），罚分后选正对的 f
  let r = key(nodes, "focus=s", "ArrowRight")
  assert_true(r.handled)
  assert_eq(r.focus, "f")
  // 从 d 左移/上移：两个候选里选偏差更小的 s（上行 s 与 f 里 s 的横偏差 40 < f 的 52）
  let l = key(nodes, "focus=d", "ArrowLeft")
  assert_true(l.handled)
  assert_eq(l.focus, "s")
  let u = key(nodes, "focus=d", "ArrowUp")
  assert_true(u.handled)
  assert_eq(u.focus, "s")
  // 从 s 下移：只有 d 在下方
  let dn = key(nodes, "focus=s", "ArrowDown")
  assert_true(dn.handled)
  assert_eq(dn.focus, "d")
  // 不变的是几何：箭头的盒表与同 state 的 view_state 逐项相同
  assert_eq(m2bd_geom(r.boxes), m2bd_geom(bs))
}

///|
test "S58 方向键边界：无焦点/无效焦点不接管；模态作用域内不越界到背景" {
  let nodes = m2bg_src()
  // 无焦点：方向键没有顺序起点 → handled=false、focus 空
  let nf = key(nodes, "", "ArrowDown")
  assert_true(!nf.handled)
  assert_eq(nf.focus, "")
  assert_eq(nf.state, "")
  // 无效焦点：归一清掉后不接管
  let inv = key(nodes, "focus=ghost", "ArrowRight")
  assert_true(!inv.handled)
  assert_eq(inv.focus, "")
  assert_eq(inv.state, "")
  // 不可聚焦节点（hint 是 Text）当焦点：同样被归一清掉
  let inv2 = key(nodes, "focus=hint", "ArrowRight")
  assert_true(!inv2.handled)
  assert_eq(inv2.focus, "")
  // 模态作用域（m2bf_src：dlg 子树 cancel/ok/dlg__close，背景 bg1/bg2 在作用域外）
  let modal = m2bf_src()
  let mr = key(modal, "focus=cancel", "ArrowRight")
  assert_true(mr.handled)
  assert_eq(mr.focus, "ok")
  // 从 cancel 左移：作用域内没有左侧候选 → handled=false（背景按钮在作用域外，不可达）
  let ml = key(modal, "focus=cancel", "ArrowLeft")
  assert_true(!ml.handled)
  assert_eq(ml.focus, "cancel")
  // 无焦点时方向键也不接管（即便作用域里可聚焦）
  let mn = key(modal, "", "ArrowDown")
  assert_true(!mn.handled)
  assert_eq(mn.focus, "")
  // 回归：Escape 仍关模态、Tab 仍只在作用域内
  let esc = key(modal, "focus=ok", "Escape")
  assert_true(esc.handled)
  assert_eq(esc.state, "hidden=dlg")
  assert_eq(key(modal, "", "Tab").focus, "cancel")
}
