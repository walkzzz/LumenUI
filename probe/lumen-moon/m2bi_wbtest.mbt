///|
/// M2-BI：悬停态（`hover=<id>` 段 v8 + 第 39 盒字段 `hv` + 两侧 1px `#94a3b8` 悬停环）。
/// 判据见 docs/规格卡-M2-BI-hover.md 与 docs/准出判据.md E134。
fn m2bi_src() -> Array[Node] {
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
fn m2bi_hv_ids(boxes : Array[Box]) -> String {
  let ids : Array[String] = []
  for b in boxes {
    if b.hv {
      ids.push(b.id)
    }
  }
  ids.join(",")
}

///|
fn m2bi_count(s : String, sub : String) -> Int {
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
test "S59 parse_hover：单 id、逗号列表先到者赢、重复段先到者赢、旧串不变、其余段不丢" {
  assert_eq(parse_hover(""), "")
  assert_eq(parse_hover("hover=go"), "go")
  // 值按逗号列表拆，先到者赢（与 hidden/selected/checked 同口径）
  assert_eq(parse_hover("hover=go,cb"), "go")
  // 重复段先到者赢
  assert_eq(parse_hover("hover=go;hover=cb"), "go")
  assert_eq(parse_hover("hover="), "")
  assert_eq(parse_hover("focus=cb;hover=go"), "go")
  // 旧 v7 串：没有 hover 就是空，focus 段仍在 unknown 里
  assert_eq(parse_hover("focus=go"), "")
  assert_eq(parse_state("focus=go").unknown, ["focus=go"])
  // hover 段落在 unknown 里原样保留：encode 后排 drag 之后、与输入顺序一致
  let st = parse_state("selected=a;drag=s:300;hover=go;focus=cb")
  assert_eq(encode_state(st), "selected=a;drag=s:300;hover=go;focus=cb")
  // 未知段不丢
  assert_eq(parse_state("hover=go;zz=1").unknown, ["hover=go", "zz=1"])
}

///|
test "S60 hv 只标可悬停的 hover id（与可聚焦同真源）；dispatch/input/key 都标且都保留 hover 段" {
  let nodes = m2bi_src()
  let st0 = encode_state(init_state(nodes))
  assert_eq(st0, "disabled=off")
  // 无 hover 的初态：一个 hv 都没有（render/view_state 也不标）
  let (_, raw0) = view_state(nodes, st0)
  assert_eq(m2bi_hv_ids(raw0), "")
  // dispatch 按 state 的 hover 段标；无命中时 state 原样回来（hover 段逐字节保留）
  let dg = dispatch(nodes, "disabled=off;hover=go", -9, -9)
  assert_eq(m2bi_hv_ids(dg.boxes), "go")
  assert_eq(dg.state, "disabled=off;hover=go")
  // 可悬停集合：Checkbox / Tabs 段 / TextField 都标
  assert_eq(m2bi_hv_ids(dispatch(nodes, "disabled=off;hover=cb", -9, -9).boxes), "cb")
  assert_eq(m2bi_hv_ids(dispatch(nodes, "disabled=off;hover=t1", -9, -9).boxes), "t1")
  assert_eq(m2bi_hv_ids(dispatch(nodes, "disabled=off;hover=name", -9, -9).boxes), "name")
  // 不可悬停：禁用 / 加载中 / 没 on_tap（actions 空）/ Text / 不存在 的 id 一个都不标
  assert_eq(m2bi_hv_ids(dispatch(nodes, "disabled=off;hover=off", -9, -9).boxes), "")
  assert_eq(m2bi_hv_ids(dispatch(nodes, "disabled=off;hover=busy", -9, -9).boxes), "")
  assert_eq(m2bi_hv_ids(dispatch(nodes, "disabled=off;hover=dead", -9, -9).boxes), "")
  assert_eq(m2bi_hv_ids(dispatch(nodes, "disabled=off;hover=title", -9, -9).boxes), "")
  assert_eq(m2bi_hv_ids(dispatch(nodes, "disabled=off;hover=ghost", -9, -9).boxes), "")
  // 被隐藏的目标：盒都不在盒表里，自然没有 hv；hover 段仍保留
  let dh = dispatch(nodes, "disabled=off;hidden=go;hover=go", -9, -9)
  assert_eq(m2bi_hv_ids(dh.boxes), "")
  assert_eq(dh.state, "hidden=go;disabled=off;hover=go")
  // input 保留 hover 段并投影
  let inp = input(nodes, "disabled=off;hover=go", "name", "Ada")
  assert_eq(m2bi_hv_ids(inp.boxes), "go")
  assert_true(inp.state.contains("hover=go"))
  assert_true(inp.state.contains("value=name:Ada"))
  // key：Tab 改焦点不改 hover；状态串规范化后 hover 在 focus 之前
  let k1 = key(nodes, "disabled=off;hover=go", "Tab")
  assert_eq(k1.focus, "go")
  assert_eq(m2bi_hv_ids(k1.boxes), "go")
  assert_eq(k1.state, "disabled=off;hover=go;focus=go")
  let k2 = key(nodes, "disabled=off;hover=go;focus=cb", "Tab")
  assert_eq(k2.focus, "t1")
  assert_eq(m2bi_hv_ids(k2.boxes), "go")
  assert_eq(k2.state, "disabled=off;hover=go;focus=t1")
  // 焦点与悬停可在不同盒（各行其职），也可落在同一盒（fo 与 hv 同时为 true）
  let ddiff = dispatch(nodes, "disabled=off;focus=cb;hover=go", -9, -9)
  let mut foIds = ""
  for b in ddiff.boxes {
    if b.fo {
      foIds = b.id
    }
  }
  assert_eq(foIds, "cb")
  assert_eq(m2bi_hv_ids(ddiff.boxes), "go")
  let dsame = dispatch(nodes, "disabled=off;focus=go;hover=go", -9, -9)
  let mut sameFo = ""
  for b in dsame.boxes {
    if b.fo {
      sameFo = b.id
    }
  }
  assert_eq(sameFo, "go")
  assert_eq(m2bi_hv_ids(dsame.boxes), "go")
}

///|
test "S61 hv 是纯视图位：不改几何/其他字段；JSON 第 39 字段 hv 收尾；语义 focused 不受悬停影响" {
  let nodes = m2bi_src()
  // 同 state 有无 hover：除 hv 外逐字段相同（几何、sel/en/on/fo 全不动）
  let (_, a0) = view_state(nodes, "disabled=off")
  let d = dispatch(nodes, "disabled=off;hover=cb", -9, -9)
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
    if a.id == "cb" {
      assert_true(b.hv)
    } else {
      assert_true(!b.hv)
    }
  }
  // JSON：hv 紧跟 fo 收尾（第 38/39 字段），true 恰好 1 个
  let js = layout_json(d.boxes)
  assert_true(js.contains("\"barH\":0,\"fo\":false,\"hv\":true"))
  assert_eq(m2bi_count(js, "\"hv\":true"), 1)
  assert_eq(m2bi_count(js, "\"hv\":false"), d.boxes.length() - 1)
  // 语义树不受悬停影响：focused 只看焦点段（hover=cb 不会让任何节点 focused）
  let sem = semantics_of(nodes, "disabled=off;hover=cb")
  let mut foc = 0
  for n in sem {
    if n.focused {
      foc = foc + 1
    }
  }
  assert_eq(foc, 0)
  // 语义树里也没有 hv 字段（15 字段不变，不新增 hovered）
  let sem2 = semantics_of(nodes, "disabled=off;focus=go;hover=cb")
  assert_eq(sem2.length(), sem.length())
}
