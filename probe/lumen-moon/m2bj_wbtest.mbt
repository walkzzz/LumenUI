///|
/// M2-BJ：按下态（`press=<id>` 段 v9 + 第 40 盒字段 `pr` + 两侧 2px `#475569` 按下环）。
/// 判据见 docs/规格卡-M2-BJ-press.md 与 docs/准出判据.md E135。
fn m2bj_src() -> Array[Node] {
  mount_nodes([
    "Column { id: \"root\", spacing: 6, padding: 12 }",
    "Text { id: \"title\", parent_id: \"root\", text: \"表单\" }",
    "Button { id: \"go\", parent_id: \"root\", label: \"去\", variant: Ghost, on_tap: \"hide:hint\" }",
    "Button { id: \"dead\", parent_id: \"root\", label: \"哑\", variant: Ghost }",
    "Button { id: \"off\", parent_id: \"root\", label: \"禁\", variant: Ghost, enabled: false, on_tap: \"hide:hint\" }",
    "Button { id: \"busy\", parent_id: \"root\", label: \"忙\", variant: Ghost, loading: true, on_tap: \"hide:hint\" }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同意\" }",
    "Tabs { id: \"tabs\", parent_id: \"root\" }",
    "Button { id: \"t1\", parent_id: \"tabs\", label: \"甲\" }",
    "TextField { id: \"name\", parent_id: \"root\", placeholder: \"姓名\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ])
}

///|
fn m2bj_pr_ids(boxes : Array[Box]) -> String {
  let ids : Array[String] = []
  for b in boxes {
    if b.pr {
      ids.push(b.id)
    }
  }
  ids.join(",")
}

///|
fn m2bj_hv_ids(boxes : Array[Box]) -> String {
  let ids : Array[String] = []
  for b in boxes {
    if b.hv {
      ids.push(b.id)
    }
  }
  ids.join(",")
}

///|
fn m2bj_count(s : String, sub : String) -> Int {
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
test "S62 parse_press：单 id、逗号列表先到者赢、重复段先到者赢、旧串不变、其余段不丢" {
  assert_eq(parse_press(""), "")
  assert_eq(parse_press("press=go"), "go")
  // 值按逗号列表拆，先到者赢（与 hidden/selected/checked/focus/hover 同口径）
  assert_eq(parse_press("press=go,cb"), "go")
  // 重复段先到者赢
  assert_eq(parse_press("press=go;press=cb"), "go")
  assert_eq(parse_press("press="), "")
  assert_eq(parse_press("hover=cb;press=go"), "go")
  assert_eq(parse_press("focus=cb;press=go"), "go")
  // 旧 v8 串：没有 press 就是空，hover 段仍在 unknown 里
  assert_eq(parse_press("hover=go"), "")
  assert_eq(parse_state("hover=go").unknown, ["hover=go"])
  // press 段落在 unknown 里原样保留：encode 后排 drag 之后、与输入顺序一致（规范 hover → press → focus）
  let st = parse_state("selected=a;drag=s:300;hover=go;press=go;focus=cb")
  assert_eq(encode_state(st), "selected=a;drag=s:300;hover=go;press=go;focus=cb")
  // 未知段不丢
  assert_eq(parse_state("press=go;zz=1").unknown, ["press=go", "zz=1"])
}

///|
test "S63 pr 只标可按下的 press id（与可悬停/可聚焦同真源）；dispatch/input/key 都标且都保留 press 段" {
  let nodes = m2bj_src()
  let st0 = encode_state(init_state(nodes))
  assert_eq(st0, "disabled=off")
  // 无 press 的初态：一个 pr 都没有（render/view_state 也不标）
  let (_, raw0) = view_state(nodes, st0)
  assert_eq(m2bj_pr_ids(raw0), "")
  // dispatch 按 state 的 press 段标；无命中时 state 原样回来（press 段逐字节保留）
  let dg = dispatch(nodes, "disabled=off;press=go", -9, -9)
  assert_eq(m2bj_pr_ids(dg.boxes), "go")
  assert_eq(dg.state, "disabled=off;press=go")
  // 可按下集合：Checkbox / Tabs 段 / TextField 都标
  assert_eq(m2bj_pr_ids(dispatch(nodes, "disabled=off;press=cb", -9, -9).boxes), "cb")
  assert_eq(m2bj_pr_ids(dispatch(nodes, "disabled=off;press=t1", -9, -9).boxes), "t1")
  assert_eq(m2bj_pr_ids(dispatch(nodes, "disabled=off;press=name", -9, -9).boxes), "name")
  // 不可按下：禁用 / 加载中 / 没 on_tap（actions 空）/ Text / 不存在 的 id 一个都不标
  assert_eq(m2bj_pr_ids(dispatch(nodes, "disabled=off;press=off", -9, -9).boxes), "")
  assert_eq(m2bj_pr_ids(dispatch(nodes, "disabled=off;press=busy", -9, -9).boxes), "")
  assert_eq(m2bj_pr_ids(dispatch(nodes, "disabled=off;press=dead", -9, -9).boxes), "")
  assert_eq(m2bj_pr_ids(dispatch(nodes, "disabled=off;press=title", -9, -9).boxes), "")
  assert_eq(m2bj_pr_ids(dispatch(nodes, "disabled=off;press=ghost", -9, -9).boxes), "")
  // 被隐藏的目标：盒都不在盒表里，自然没有 pr；press 段仍保留
  let dh = dispatch(nodes, "disabled=off;hidden=go;press=go", -9, -9)
  assert_eq(m2bj_pr_ids(dh.boxes), "")
  assert_eq(dh.state, "hidden=go;disabled=off;press=go")
  // input 保留 press 段并投影
  let inp = input(nodes, "disabled=off;press=go", "name", "Ada")
  assert_eq(m2bj_pr_ids(inp.boxes), "go")
  assert_true(inp.state.contains("press=go"))
  assert_true(inp.state.contains("value=name:Ada"))
  // key：Tab 改焦点不改 hover/press；状态串规范化后 hover → press → focus
  let k1 = key(nodes, "disabled=off;hover=go;press=go", "Tab")
  assert_eq(k1.focus, "go")
  assert_eq(m2bj_hv_ids(k1.boxes), "go")
  assert_eq(m2bj_pr_ids(k1.boxes), "go")
  assert_eq(k1.state, "disabled=off;hover=go;press=go;focus=go")
  let k2 = key(nodes, "disabled=off;hover=go;press=go;focus=cb", "Tab")
  assert_eq(k2.focus, "t1")
  assert_eq(m2bj_hv_ids(k2.boxes), "go")
  assert_eq(m2bj_pr_ids(k2.boxes), "go")
  assert_eq(k2.state, "disabled=off;hover=go;press=go;focus=t1")
  // 焦点/悬停/按下可在不同盒（各行其职），也可落在同一盒（fo/hv/pr 同时为 true）
  let ddiff = dispatch(nodes, "disabled=off;focus=cb;hover=name;press=go", -9, -9)
  let mut foIds = ""
  for b in ddiff.boxes {
    if b.fo {
      foIds = b.id
    }
  }
  assert_eq(foIds, "cb")
  assert_eq(m2bj_hv_ids(ddiff.boxes), "name")
  assert_eq(m2bj_pr_ids(ddiff.boxes), "go")
  let dsame = dispatch(nodes, "disabled=off;focus=go;hover=go;press=go", -9, -9)
  let mut sameFo = ""
  for b in dsame.boxes {
    if b.fo {
      sameFo = b.id
    }
  }
  assert_eq(sameFo, "go")
  assert_eq(m2bj_hv_ids(dsame.boxes), "go")
  assert_eq(m2bj_pr_ids(dsame.boxes), "go")
}

///|
test "S64 pr 是纯视图位：不改几何/其他字段；JSON 第 40 字段 pr 收尾；语义 focused 不受按下影响" {
  let nodes = m2bj_src()
  // 同 state 有无 press：除 pr 外逐字段相同（几何、sel/en/on/fo/hv 全不动）
  let (_, a0) = view_state(nodes, "disabled=off")
  let d = dispatch(nodes, "disabled=off;press=cb", -9, -9)
  assert_eq(a0.length(), d.boxes.length())
  for i in 0..<a0.length() {
    let a = a0[i]
    let b = d.boxes[i]
    assert_eq(a.id, b.id)
    assert_eq(a.x, b.x)
    assert_eq(a.y, b.y)
    assert_eq(a.w, b.w)
    assert_eq(a.h, b.h)
    assert_eq(a.kind, b.kind)
    assert_eq(a.label, b.label)
    assert_eq(a.vis, b.vis)
    assert_eq(a.sel, b.sel)
    assert_eq(a.en, b.en)
    assert_eq(a.on, b.on)
    assert_eq(a.fo, b.fo)
    assert_eq(a.hv, b.hv)
    if a.id == "cb" {
      assert_true(b.pr)
    } else {
      assert_true(!b.pr)
    }
  }
  // JSON：pr 紧跟 hv 收尾（第 39/40 字段），true 恰好 1 个
  let js = layout_json(d.boxes)
  assert_true(js.contains("\"barH\":0,\"fo\":false,\"hv\":false,\"pr\":true"))
  assert_eq(m2bj_count(js, "\"pr\":true"), 1)
  assert_eq(m2bj_count(js, "\"pr\":false"), d.boxes.length() - 1)
  // 语义树不受按下影响：focused 只看焦点段（press=cb 不会让任何节点 focused）
  let sem = semantics_of(nodes, "disabled=off;press=cb")
  let mut foc = 0
  for n in sem {
    if n.focused {
      foc = foc + 1
    }
  }
  assert_eq(foc, 0)
  // 语义树里也没有 pressed 字段（15 字段不变）
  let sem2 = semantics_of(nodes, "disabled=off;focus=go;press=cb")
  assert_eq(sem2.length(), sem.length())
}
