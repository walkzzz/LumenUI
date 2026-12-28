///|
/// M2-BE：焦点环落地（第 38 盒字段 fo + 两侧 2px INK 内描边）。
/// 判据见 docs/规格卡-M2-BE-focus-ring.md 与 docs/准出判据.md E130。
fn m2be_src() -> Array[Node] {
  mount_nodes([
    "Column { id: \"root\", spacing: 6, padding: 12 }",
    "Text { id: \"title\", parent_id: \"root\", text: \"表单\" }",
    "Button { id: \"go\", parent_id: \"root\", label: \"去\", variant: Ghost, on_tap: \"hide:hint\" }",
    "Button { id: \"dead\", parent_id: \"root\", label: \"哑\", variant: Ghost }",
    "Button { id: \"off\", parent_id: \"root\", label: \"禁\", variant: Ghost, enabled: false, on_tap: \"hide:hint\" }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同意\" }",
    "Tabs { id: \"tabs\", parent_id: \"root\" }",
    "Button { id: \"t1\", parent_id: \"tabs\", label: \"甲\" }",
    "TextField { id: \"name\", parent_id: \"root\", placeholder: \"姓名\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ])
}

///|
fn m2be_fo_ids(boxes : Array[Box]) -> String {
  let ids : Array[String] = []
  for b in boxes {
    if b.fo {
      ids.push(b.id)
    }
  }
  ids.join(",")
}

///|
test "S51 盒字段 fo：第 38 字段、只标可聚焦焦点、四种入口都标" {
  let nodes = m2be_src()
  let st0 = encode_state(init_state(nodes))
  assert_eq(st0, "disabled=off")
  // 无焦点（render 初态）：整屏 fo 全 false
  let (_, raw0) = view_state(nodes, st0)
  assert_eq(m2be_fo_ids(raw0), "")
  // dispatch 按 state 的 focus 段标
  let dg = dispatch(nodes, "disabled=off;focus=go", -9, -9)
  assert_eq(m2be_fo_ids(dg.boxes), "go")
  let dcb = dispatch(nodes, "disabled=off;focus=cb", -9, -9)
  assert_eq(m2be_fo_ids(dcb.boxes), "cb")
  // 无效焦点（被 disabled 的 off）不虚报
  let di = dispatch(nodes, "disabled=off;focus=off", -9, -9)
  assert_eq(m2be_fo_ids(di.boxes), "")
  // key：Tab 移焦时 fo 跟着搬到新焦点；旧焦点清掉
  let k1 = key(nodes, st0, "Tab")
  assert_eq(k1.focus, "go")
  assert_eq(m2be_fo_ids(k1.boxes), "go")
  let k2 = key(nodes, k1.state, "Tab")
  assert_eq(k2.focus, "cb")
  assert_eq(m2be_fo_ids(k2.boxes), "cb")
  // Enter 激活后焦点仍在 go → fo 仍在 go
  let ke = key(nodes, "disabled=off;focus=go", "Enter")
  assert_eq(ke.focus, "go")
  assert_eq(m2be_fo_ids(ke.boxes), "go")
  // 无效焦点 key：Enter 清焦点 → 无 fo
  let ki = key(nodes, "disabled=off;focus=off", "Enter")
  assert_eq(ki.focus, "")
  assert_eq(m2be_fo_ids(ki.boxes), "")
  // JSON 第 38 字段 fo 收尾：barH 之后紧跟 fo，true 只出现 1 次
  let js = layout_json(dg.boxes)
  assert_true(js.contains("\"barH\":0,\"fo\":true"))
  assert_eq(count_fo_true(js), 1)
  assert_eq(count_fo_false(js), dg.boxes.length() - 1)
}

///|
fn count_fo_true(s : String) -> Int {
  count_piece(s, "\"fo\":true")
}

///|
fn count_fo_false(s : String) -> Int {
  count_piece(s, "\"fo\":false")
}

///|
fn count_piece(s : String, sub : String) -> Int {
  let mut n = 0
  let mut i = 0
  while i + sub.length() <= s.length() {
    if s[i:i + sub.length()].to_owned() == sub {
      n = n + 1
      i = i + sub.length()
    } else {
      i = i + 1
    }
  }
  n
}

///|
test "S52 fo 与语义 focused 同口径；焦点只改 fo 不改几何" {
  let nodes = m2be_src()
  let states = [
    "disabled=off",
    "disabled=off;focus=go",
    "disabled=off;focus=cb",
    "disabled=off;focus=t1",
    "disabled=off;focus=off",
    "disabled=off;focus=ghost",
  ]
  for st in states {
    let sem = semantics_of(nodes, st)
    let (_, raw) = view_state(nodes, st)
    let boxes = mark_focus(nodes, raw, parse_focus(st))
    // 语义 focused 与盒 fo 逐项一致（同一真源）
    for n in sem {
      let mut fo = false
      for b in boxes {
        if b.id == n.id {
          fo = b.fo
        }
      }
      assert_true(n.focused == fo)
    }
    // fo 只可能落在语义节点上（不存在 fo=true 却无 focused 的盒）
    let semIds : Array[String] = []
    for n in sem {
      semIds.push(n.id)
    }
    for b in boxes {
      if b.fo {
        let mut hit = false
        for id in semIds {
          if id == b.id {
            hit = true
          }
        }
        assert_true(hit)
      }
    }
  }
  // 焦点不改几何与其余字段：带焦点与无焦点的盒只有 fo 不同
  let (_, rawA) = view_state(nodes, "disabled=off")
  let (_, rawB) = view_state(nodes, "disabled=off;focus=cb")
  assert_eq(rawA.length(), rawB.length())
  for i in 0..<rawA.length() {
    let a = rawA[i]
    let b = rawB[i]
    assert_eq(a.id, b.id)
    assert_eq(a.x, b.x)
    assert_eq(a.y, b.y)
    assert_eq(a.w, b.w)
    assert_eq(a.h, b.h)
    assert_eq(a.label, b.label)
    assert_eq(a.vis, b.vis)
  }
}
