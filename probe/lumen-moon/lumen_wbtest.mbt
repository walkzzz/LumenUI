///|
/// 单元/契约测试（白盒）。Test List 见 docs/规格卡-M0-A-schema生成.md
/// 覆盖：E1c 未知组件 / N1 裸枚举与限定枚举 / E1a 多余字段 / E0 展开基 /
///       E1b 越界 / P1 首过率 / P4 坏行隔离 / E2 单一来源

///|
fn first_code(ds : Array[Diag]) -> String {
  if ds.length() == 0 {
    ""
  } else {
    ds[0].code
  }
}

///|
fn has_fatal(ds : Array[Diag]) -> Bool {
  let mut fatal = false
  for d in ds {
    if d.code == "E0" || d.code == "E1a" || d.code == "E1b" || d.code == "E1c" {
      fatal = true
    }
  }
  fatal
}

///|
test "T01 组件数 == 21" {
  assert_eq(gen_components().length(), 21)
}

///|
test "T02 每个组件都必须有 id 且为字符串" {
  for ty in gen_components() {
    let specs = match fields_of(ty) {
      Some(s) => s
      None => panic()
    }
    let id = match find_spec(specs, "id") {
      Some(s) => s
      None => panic()
    }
    assert_eq(id.k, KStr)
  }
}

///|
test "T03 容器集合必须落在组件集合内" {
  for c in gen_containers() {
    assert_true(gen_components().contains(c))
  }
}

///|
test "T04 未知组件返回 None（E1c）" {
  assert_true(fields_of("NotAComponent") is None)
  let (_, ds) = check_line("NotAComponent { id: \"x\" }", 1, [], [])
  assert_eq(first_code(ds), "E1c")
}

///|
test "T05 裸枚举可解析（N1）" {
  let (node, ds) = check_line("Image { id: \"a\", fit: Cover }", 1, [], [])
  assert_false(has_fatal(ds))
  assert_true(node is Some(_))
}

///|
test "T06 Text 上写 padding 必须被拒（E1a）" {
  let (_, ds) = check_line(
    "Text { id: \"t\", parent_id: \"root\", text: \"a\", padding: 8 }",
    1,
    ["root"],
    [],
  )
  assert_eq(first_code(ds), "E1a")
}

///|
test "T07 展开基一律按 schema 默认值补齐（N4，2026-12-25 规格变更）" {
  // 变更说明：v1.6.1 及以前记的是「大写展开基 → E0」。M0-B 落地时实测发现，
  // 这条口径会让 8 屏语料里的 02_product_list 整屏无根、画不出东西，
  // 而 schema 已给全字段默认值，丢掉展开与用默认值语义等价。
  // 因此协议新增 N4：`..BASE` 在进入语法闸门前剥除，不再报 E0。
  // 本用例从「必须被拒」改为「必须挂载且不报 fatal」，是规格先行变更 + 用例同步，不是放宽测试。
  let (node, ds) = check_line("Column { id: \"c\", ..DEFAULT_COLUMN }", 1, [], [])
  assert_eq(has_fatal(ds), false)
  match node {
    Some(n) => assert_eq(n.kind, "Column")
    None => panic()
  }
}

///|
test "T08 size 越界必须被拒（E1b）" {
  let (_, ds) = check_line("Text { id: \"t\", text: \"a\", size: 999 }", 1, [], [])
  assert_eq(first_code(ds), "E1b")
}

///|
test "T09 102 行语料 0 拒绝行（P1 = 100%）" {
  let files = corpus()
  let mut total = 0
  let mut bad = 0
  for it in files {
    total = total + it.1.length()
    let res = check_file(it.1)
    for d in res.diags {
      if d.code == "E0" || d.code == "E1a" || d.code == "E1b" || d.code == "E1c" {
        bad = bad + 1
      }
    }
    // 每屏至少要挂上 root 之后的第一个子节点
    assert_true(res.mounted > 0)
  }
  assert_eq(total, 102)
  // M2-J 之前这里是 `total == 101` + `bad <= 4`，注释写着「失败行数仍应停在 1
  // （E1a Text 无 padding）」——把 04_settings 天天掉的一行当成了设计（D33）。
  // 修完语料后必须 0 拒绝：任何一行被拒都要让本用例红。
  assert_eq(bad, 0)
}

///|
test "T10 坏行隔离：mounted >= 9（P4）" {
  let res = check_file(isolation())
  assert_true(res.mounted >= 9)
  // 级联探测：坏行（第 10 行 size 越界）之后的合法行必须仍挂载
  assert_true(res.rejected <= 3)
}

///|
test "T11 限定枚举 Fit::Cover 也应通过（N1 归一化）" {
  let (_, ds) = check_line("Image { id: \"a\", fit: Fit::Cover }", 1, [], [])
  assert_false(has_fatal(ds))
}

///|
test "T12 20 组件字段总数 >= 220" {
  let mut n = 0
  for ty in gen_components() {
    match fields_of(ty) {
      Some(s) => n = n + s.length()
      None => panic()
    }
  }
  assert_true(n >= 220)
}

///|
test "T13 组件名不重复（E2）" {
  let comps = gen_components()
  let mut i = 0
  while i < comps.length() {
    let mut j = i + 1
    while j < comps.length() {
      assert_false(comps[i] == comps[j])
      j = j + 1
    }
    i = i + 1
  }
  assert_eq(comps.length(), 21)
}

///|
test "T14 大小写不匹配的组件名必须被拒（E1c）" {
  let (_, ds) = check_line("column { id: \"c\" }", 1, [], [])
  assert_true(has_fatal(ds))
}

///|
test "T15 非法裸枚举值必须被拒（E1b）" {
  let (_, ds) = check_line("Image { id: \"a\", fit: Zoom }", 1, [], [])
  assert_eq(first_code(ds), "E1b")
}

///|
test "T16 缺右括号必须被拒（E0）" {
  let (_, ds) = check_line("Column { id: \"c\", spacing: 8", 1, [], [])
  assert_eq(first_code(ds), "E0")
}

///|
test "T17 缺 id 必须被拒（E1a）" {
  let (_, ds) = check_line("Column { spacing: 8 }", 1, [], [])
  assert_eq(first_code(ds), "E1a")
}

///|
test "T18 空行与注释被跳过且不产生诊断（E0）" {
  let (n1, d1) = check_line("", 1, [], [])
  let (n2, d2) = check_line("# 这是注释", 2, [], [])
  assert_true(n1 is None)
  assert_true(n2 is None)
  assert_eq(d1.length(), 0)
  assert_eq(d2.length(), 0)
}

///|
test "T19 20 个组件都必须有可用字段表（E2）" {
  for ty in gen_components() {
    match fields_of(ty) {
      Some(specs) => assert_true(specs.length() >= 11)
      None => panic()
    }
  }
}

///|
test "T20 布尔字段写数字必须被拒（E1b）" {
  let (_, ds) = check_line("Column { id: \"c\", visible: 1 }", 1, [], [])
  assert_eq(first_code(ds), "E1b")
}

///|
test "T21 动画枚举必须为 25 项（E2）" {
  assert_eq(anims().length(), 25)
}

///|
test "T22 容器判定：Card 是容器、Text 不是（E2）" {
  assert_true(is_container("Card"))
  assert_false(is_container("Text"))
  assert_true(is_component("Card"))
}

///|
/// ===== M0-B 布局核（L 组）Test List 见 docs/规格卡-M0-B-布局核.md =====
fn mk(kind : String, id : String, parent : String, fields : Array[(String, String)]) -> Node {
  { kind, id, parent, fields }
}

///|
fn find_box(boxes : Array[Box], id : String) -> Box {
  for b in boxes {
    if b.id == id {
      return b
    }
  }
  panic()
}

///|
test "L01 Column 纵向堆叠：padding + spacing" {
  let ns = [
    mk("Column", "root", "", [("width", "300"), ("height", "400"), ("spacing", "10"), ("padding", "20")]),
    mk("Text", "t1", "root", [("text", "\"A\"")]),
    mk("Text", "t2", "root", [("text", "\"B\"")]),
  ]
  let bs = layout_screen(ns)
  let r = find_box(bs, "root")
  assert_eq(r.x, 0)
  assert_eq(r.y, 0)
  assert_eq(r.w, 300)
  assert_eq(r.h, 400)
  let t1 = find_box(bs, "t1")
  assert_eq(t1.x, 20)
  assert_eq(t1.y, 20)
  assert_eq(t1.w, 260)
  let t2 = find_box(bs, "t2")
  assert_eq(t2.y, t1.y + t1.h + 10)
}

///|
test "L02 Row 横向排列：主轴累加 x" {
  let ns = [
    mk("Row", "root", "", [("width", "300"), ("height", "100"), ("spacing", "8")]),
    mk("Button", "b1", "root", [("label", "\"OK\"")]),
    mk("Button", "b2", "root", [("label", "\"NO\"")]),
  ]
  let bs = layout_screen(ns)
  let b1 = find_box(bs, "b1")
  let b2 = find_box(bs, "b2")
  assert_eq(b1.x, 0)
  assert_eq(b1.y, 0)
  assert_eq(b1.w, 120)
  assert_eq(b1.h, 44)
  assert_eq(b2.x, 128)
}

///|
test "L03 Stack 叠放：子节点同原点" {
  let ns = [
    mk("Stack", "root", "", [("width", "200"), ("height", "200")]),
    mk("Image", "i1", "root", [("src", "\"a.png\"")]),
    mk("Text", "t1", "root", [("text", "\"hi\"")]),
  ]
  let bs = layout_screen(ns)
  assert_eq(find_box(bs, "i1").x, 0)
  assert_eq(find_box(bs, "i1").y, 0)
  assert_eq(find_box(bs, "t1").x, 0)
  assert_eq(find_box(bs, "t1").y, 0)
  assert_eq(find_box(bs, "i1").w, 96)
}

///|
test "L04 交叉轴对齐 Center 居中" {
  let ns = [
    mk("Column", "root", "", [("width", "300"), ("height", "300"), ("align", "Center")]),
    mk("Image", "i1", "root", [("src", "\"a.png\"")]),
  ]
  let bs = layout_screen(ns)
  assert_eq(find_box(bs, "i1").x, 102)
}

///|
test "L05 叶子默认尺寸：Divider 宽度取内容区、厚度取 thickness" {
  let ns = [
    mk("Column", "root", "", [("width", "300"), ("height", "300"), ("padding", "10")]),
    mk("Divider", "d1", "root", [("thickness", "2")]),
  ]
  let bs = layout_screen(ns)
  let d = find_box(bs, "d1")
  assert_eq(d.x, 10)
  assert_eq(d.w, 280)
  assert_eq(d.h, 2)
}

///|
test "L06 offset_x / offset_y 叠加到最终位置" {
  let ns = [
    mk("Column", "root", "", [("width", "300"), ("height", "300")]),
    mk("Text", "t1", "root", [("text", "\"A\"")]),
    mk("Text", "t2", "root", [("text", "\"B\""), ("offset_y", "5"), ("offset_x", "7")]),
  ]
  let bs = layout_screen(ns)
  let t2 = find_box(bs, "t2")
  assert_eq(t2.x, 7)
  assert_eq(t2.y, find_box(bs, "t1").h + 5)
}

///|
test "L07 嵌套容器：Card 默认 padding 16，子内容在内容区内" {
  let ns = [
    mk("Column", "root", "", [("width", "360"), ("height", "640")]),
    mk("Card", "card", "root", [("title", "\"卡\"")]),
    mk("Text", "t1", "card", [("text", "\"内容\"")]),
  ]
  let bs = layout_screen(ns)
  let card = find_box(bs, "card")
  assert_eq(card.x, 0)
  assert_eq(card.w, 360)
  let t1 = find_box(bs, "t1")
  assert_eq(t1.x, 16)
  assert_eq(t1.y, card.y + 16)
  assert_eq(t1.w, 328)
}

///|
test "L08 输出 JSON：字段齐全、可解析为对象数组" {
  let ns = [
    mk("Column", "root", "", [("width", "300"), ("height", "300")]),
    mk("Text", "t1", "root", [("text", "\"登录\"")]),
  ]
  let js = layout_json(layout_screen(ns))
  assert_true(js.has_prefix("["))
  assert_true(js.contains("\"id\":\"root\""))
  assert_true(js.contains("\"kind\":\"Text\""))
  assert_true(js.contains("\"label\":\"登录\""))
  assert_true(js.contains("\"src\":\""))
}

///|
test "L09 深度序：父在子之前（便于按序绘制）" {
  let ns = [
    mk("Column", "root", "", [("width", "300"), ("height", "300")]),
    mk("Card", "card", "root", [("title", "\"卡\"")]),
    mk("Text", "t1", "card", [("text", "\"内容\"")]),
  ]
  let bs = layout_screen(ns)
  assert_eq(find_box(bs, "root").depth, 0)
  assert_eq(find_box(bs, "card").depth, 1)
  assert_eq(find_box(bs, "t1").depth, 2)
}

///|
test "L10 无根节点时不崩，返回空布局" {
  let bs = layout_screen([mk("Text", "t1", "ghost", [("text", "\"孤立\"")])])
  assert_eq(bs.length(), 0)
}

///|
test "L11 子节点 alignment 优先于容器 align（N3 就近）" {
  let ns = [
    mk("Column", "root", "", [("width", "300"), ("height", "300")]),
    mk("Image", "i1", "root", [("src", "\"a.png\""), ("alignment", "Center")]),
    mk("Image", "i2", "root", [("src", "\"b.png\""), ("alignment", "TopRight")]),
  ]
  let bs = layout_screen(ns)
  assert_eq(find_box(bs, "i1").x, 102)
  assert_eq(find_box(bs, "i2").x, 204)
}

///|
test "L12 自动高度：无 height 的 Column 按子节点累加" {
  let ns = [
    mk("Column", "root", "", [("width", "300"), ("spacing", "10"), ("padding", "20")]),
    mk("Button", "b1", "root", [("label", "\"A\"")]),
    mk("Button", "b2", "root", [("label", "\"B\"")]),
  ]
  let bs = layout_screen(ns)
  assert_eq(find_box(bs, "root").h, 20 + 44 + 10 + 44 + 20)
}

///|
test "L13 Row 内 Text 取内在宽度，不撑满（防画布溢出）" {
  let ns = [
    mk("Row", "root", "", [("width", "360"), ("height", "60")]),
    mk("Text", "t1", "root", [("text", "\"关注 12\""), ("size", "14")]),
  ]
  let bs = layout_screen(ns)
  let t = find_box(bs, "t1")
  assert_true(t.w < 360)
  assert_true(t.w >= 20)
}

///|
test "L14 展开基 ..DEFAULT_COLUMN（N4）不再被拒且行能挂载" {
  let (node, ds) = check_line("Column { id: \"root\", ..DEFAULT_COLUMN, spacing: 0 }", 1, [], [])
  assert_eq(has_fatal(ds), false)
  match node {
    Some(n) => assert_eq(n.kind, "Column")
    None => panic()
  }
}

///|
test "L15 08_profile 屏不溢出：所有盒在 360 宽内" {
  let screens = corpus()
  let mut idx = 0
  for s in screens {
    if s.0 == "08_profile" {
      idx = 1
      let bs = layout_screen(mount_nodes(s.1))
      for b in bs {
        assert_true(b.x + b.w <= 360)
      }
    }
  }
  assert_eq(idx, 1)
}

///|
test "L16 Row 主轴溢出保护：子宽夹到剩余宽度，画布不被撑出" {
  let ns = [
    mk("Row", "root", "", [("width", "300"), ("height", "60")]),
    mk("Text", "t1", "root", [("text", "\"手冲咖啡壶 500ml\""), ("size", "20")]),
    mk("Button", "b1", "root", [("label", "\"收藏\"")]),
  ]
  let bs = layout_screen(ns)
  for b in bs {
    assert_true(b.x + b.w <= 300)
  }
}

///|
test "L17 三屏（03_detail）在 360 宽内不再溢出" {
  let screens = corpus()
  for s in screens {
    if s.0 == "03_detail" {
      for b in layout_screen(mount_nodes(s.1)) {
        assert_true(b.x + b.w <= 360)
      }
    }
  }
}

///|
test "L18 Row 自动高度取最高子节点，不是宽度累加" {
  let ns = [
    mk("Row", "root", "", [("width", "300"), ("padding", "10")]),
    mk("Button", "b1", "root", [("label", "\"A\"")]),
    mk("Text", "t1", "root", [("text", "\"短\"")]),
  ]
  let bs = layout_screen(ns)
  assert_eq(find_box(bs, "root").h, 10 + 44 + 10)
}

///|
test "L19 Dialog 标题占位：子内容从标题下方开始" {
  let ns = [
    mk("Dialog", "dlg", "", [("title", "\"确认删除？\""), ("width", "300")]),
    mk("Row", "acts", "dlg", [("height", "44")]),
  ]
  let bs = layout_screen(ns)
  let d = find_box(bs, "dlg")
  let a = find_box(bs, "acts")
  assert_eq(a.y, d.y + 24 + 30)
  assert_eq(d.h, 24 + 30 + 44 + 24)
}

///|
/// B13：Dialog 是覆盖层——宽度受 max_width（缺省 320）约束，且在 Stack 内容区居中。
test "L20 Dialog 覆盖层：宽受 320 约束并居中" {
  let ns = [
    mk("Stack", "root", "", []),
    mk("Column", "bg", "root", []),
    mk("ListTile", "row1", "bg", [("title", "\"订单 #20261225\"")]),
    mk("Dialog", "confirm", "root", [("title", "\"确认删除？\""), ("closable", "true")]),
    mk("Row", "acts", "confirm", [("height", "44")]),
  ]
  let bs = layout_screen(ns)
  let root = find_box(bs, "root")
  let d = find_box(bs, "confirm")
  assert_eq(d.w, 320)
  assert_eq(d.x, root.x + (root.w - d.w) / 2)
  assert_eq(d.y, root.y + (root.h - d.h) / 2)
  // 太窄的父级不应把 Dialog 撑出去
  let ns2 = [
    mk("Stack", "root", "", []),
    mk("Dialog", "confirm", "root", [("title", "\"x\""), ("max_width", "600")]),
  ]
  let d2 = find_box(layout_screen(ns2), "confirm")
  assert_eq(d2.w, 360)
}

///|
/// M2-A：状态串 v2 的编解码必须往返一致，且空状态不留尾巴。
test "S01 状态串 v2 往返" {
  let st = parse_state("hidden=a,b;selected=x")
  assert_eq(st.hidden.length(), 2)
  assert_eq(st.selected.length(), 1)
  assert_eq(encode_state(st), "hidden=a,b;selected=x")
  assert_eq(encode_state(parse_state("")), "")
  assert_eq(encode_state(parse_state("selected=x")), "selected=x")
  // v1 仍要能读：老页面递进来的 hidden= 不能失效
  assert_eq(parse_hidden("hidden=a,b"), ["a", "b"])
  assert_eq(hidden_state(["a"]), "hidden=a")
}

///|
/// 选中互斥必须是「同父互斥」，不是全局互斥：
/// 不同容器里的选中态要能共存（比如左侧导航选中 + 右侧列表选中）。
test "S02 select 只跟同父兄弟互斥" {
  let lines = [
    "Column { id: \"root\" }",
    "Row { id: \"g1\", parent_id: \"root\" }",
    "Button { id: \"a1\", parent_id: \"g1\", label: \"甲\" }",
    "Button { id: \"a2\", parent_id: \"g1\", label: \"乙\" }",
    "Row { id: \"g2\", parent_id: \"root\" }",
    "Button { id: \"b1\", parent_id: \"g2\", label: \"丙\" }",
  ]
  let nodes = check_file(lines).nodes
  let st1 = parse_state("")
  let (_, s1) = apply_action(nodes, "select:a1", st1)
  let (_, s2) = apply_action(nodes, "select:a2", s1)
  assert_eq(encode_state(s2), "selected=a2")
  let (_, s3) = apply_action(nodes, "select:b1", s2)
  // 跨组不互斥：a2 与 b1 应当同时选中
  assert_eq(encode_state(s3), "selected=a2,b1")
}



///|
/// M2-B：状态串 v3 往返。scroll 段是第三段，偏移 0 不写（回顶等于这段消失）。
test "S03 状态串 v3 往返：scroll 段" {
  let st = parse_state("hidden=a;selected=x;scroll=feed:40,g2:12")
  assert_eq(st.scroll.length(), 2)
  assert_eq(encode_state(st), "hidden=a;selected=x;scroll=feed:40,g2:12")
  assert_eq(encode_state(parse_state("scroll=feed:0")), "")
  // v2 串（没有 scroll 段）照读，不许多出尾巴
  let st2 = parse_state("hidden=a,b;selected=x")
  assert_eq(st2.scroll.length(), 0)
  assert_eq(encode_state(st2), "hidden=a,b;selected=x")
  // 脏值不炸：非数字偏移与缺冒号的段一律忽略
  assert_eq(parse_state("scroll=feed:abc,zz").scroll.length(), 0)
}

///|
/// B08 layout_doc：无状态落盘也必须带 vis/clip（10_feed 首屏第 6 行就在视口外），
/// 屏号越界要如实报错而不是给半份 JSON。
test "B08 layout_doc 带 vis/clip 与越界报错" {
  let doc = layout_doc(10)
  assert_true(doc.contains("\"screen\":\"10_feed\""))
  assert_true(doc.contains("\"vis\":false"))
  assert_true(doc.contains("\"clip\":\"feed\""))
  assert_true(layout_doc(0).contains("out of range"))
  assert_true(layout_doc(99).contains("out of range"))
}

///|
/// B09 两个滚动容器互不干扰：滚 feed 时另一个容器的偏移必须原样留在状态里。
test "B09 多容器偏移互不干扰" {
  let lines = [
    "Column { id: \"root\" }",
    "ScrollView { id: \"s1\", parent_id: \"root\", height: 60 }",
    "ListTile { id: \"a1\", parent_id: \"s1\", title: \"甲\" }",
    "ListTile { id: \"a2\", parent_id: \"s1\", title: \"乙\" }",
    "ListTile { id: \"a3\", parent_id: \"s1\", title: \"丙\" }",
    "ScrollView { id: \"s2\", parent_id: \"root\", height: 60 }",
    "ListTile { id: \"b1\", parent_id: \"s2\", title: \"壹\" }",
    "ListTile { id: \"b2\", parent_id: \"s2\", title: \"贰\" }",
    "ListTile { id: \"b3\", parent_id: \"s2\", title: \"叁\" }",
    "Button { id: \"go\", parent_id: \"root\", label: \"下\", on_tap: \"scrollby:s2=10\" }",
  ]
  let nodes = check_file(lines).nodes
  // 无命中点（-9,-9）：只求把状态钳位后吐回来，另一容器不许被顺手删掉
  // 注意格式是 `scroll=s1:10,s2:5`（段内逗号），写成 `;` 会被当成两个键、第二个整段丢掉——这条用例第一版就是这么写错的
  let d = dispatch(nodes, "scroll=s1:10,s2:5", -9, -9)
  assert_true(d.state.contains("s1:"))
  assert_true(d.state.contains("s2:"))
  // 真去滚 s2：s1 的偏移必须原样留着（「只改被点的那个容器」的实测证据）
  let boxes = apply_scroll(layout_screen(nodes), [])
  let mut gx = 0
  let mut gy = 0
  for b in boxes {
    if b.id == "go" {
      gx = b.x + b.w / 2
      gy = b.y + b.h / 2
    }
  }
  let d2 = dispatch(nodes, "scroll=s1:10", gx, gy)
  assert_eq(d2.action, "scrollby:s2=10")
  assert_true(d2.state.contains("s1:10"))
  assert_true(d2.state.contains("s2:"))
}

// ===== M2-C 受控输入 =====

///|
/// S04 状态串 v4 往返：值里的 5 个分隔符必须转义，中文与 emoji 原样穿过去。
/// 转义用 `~` 而不是百分号，理由见规格卡 §5：state 整条会进 URL，`%3B` 会被解回 `;`。
test "S04 状态串 v4 往返：值内的分隔符" {
  let st : UiState = {
    hidden: [],
    selected: [],
    scroll: [],
    value: [("mail", "a;b,c:d=e~f")],
    checked: [],
    disabled: [],
    unknown: [],
    drag: [],
  }
  assert_eq(encode_state(st), "value=mail:a~1b~2c~3d~4e~0f")
  let back = parse_state(encode_state(st))
  assert_eq(back.value.length(), 1)
  assert_eq(back.value[0].0, "mail")
  assert_eq(back.value[0].1, "a;b,c:d=e~f")
  // v3 串照读，不许多出 value 尾巴
  let st2 : UiState = { hidden: ["a"], selected: ["x"], scroll: [("feed", 40)], value: [], checked: [], disabled: [], unknown: [],
    drag: [] }
  assert_eq(encode_state(st2), "hidden=a;selected=x;scroll=feed:40")
  // 多字节：冒号被转义，中文与 emoji 逐字穿过去
  let txt = "邮件: hi@例子.中国 👍"
  let st3 : UiState = { hidden: [], selected: [], scroll: [], value: [("m", txt)], checked: [], disabled: [], unknown: [],
    drag: [] }
  assert_eq(parse_state(encode_state(st3)).value[0].1, txt)
  // 空值不写：清空字段等于这一段消失
  let st4 : UiState = { hidden: [], selected: [], scroll: [], value: [("m", "")], checked: [], disabled: [], unknown: [],
    drag: [] }
  assert_eq(encode_state(st4), "")
}

///|
/// S05 转义容错：不认识的 `~X` 与结尾孤立 `~` 原样保留——脏输入既不炸也不吞字。
test "S05 转义容错：脏 ~ 不吞字" {
  assert_eq(parse_state("value=a:1~9").value[0].1, "1~9")
  assert_eq(parse_state("value=a:x~").value[0].1, "x~")
  assert_eq(parse_state("value=a:~4").value[0].1, "=")
  assert_eq(parse_state("value=a:~0~1~2~3~4").value[0].1, "~;,:=")
  // 缺冒号的段整条忽略，不是把 id 当值
  assert_eq(parse_state("value=nomail").value.length(), 0)
}

///|
/// S06 长度上限按码点截：MoonBit 的 String 是 UTF-16，按码元截会把 emoji 切出半个代理对。
test "S06 max_chars 按码点截断" {
  assert_eq(trunc_chars("abcdef", 3), "abc")
  assert_eq(trunc_chars("你好世界", 2), "你好")
  let e = trunc_chars("👍👍👍", 2)
  assert_eq(e.char_length().to_int(), 2)
  assert_eq(e.length(), 4)
  // 0 与超长都表示「不动」
  assert_eq(trunc_chars("abc", 0), "abc")
  assert_eq(trunc_chars("abc", 9), "abc")
  assert_eq(trunc_chars("", 3), "")
}

///|
/// 测试用：按 id 取节点（取不到直接失败，避免返回假节点让断言静默变绿）
fn node_of(nodes : Array[Node], id : String) -> Node {
  for n in nodes {
    if n.id == id {
      return n
    }
  }
  abort("节点不存在: " + id)
}

///|
/// S07 注入：状态值写进 TextField 的 value 字段，`text_from` 把值回显到 Text。
/// 注入发生在布局之前——布局核与绘制层都看不到「状态」这个概念。
test "S07 注入：值进 TextField，text_from 回显" {
  let lines = [
    "Column { id: \"root\" }",
    "TextField { id: \"mail\", parent_id: \"root\", value: \"init\", placeholder: \"邮箱\" }",
    "Text { id: \"echo\", parent_id: \"root\", text_from: \"mail\" }",
    "Text { id: \"bad\", parent_id: \"root\", text_from: \"nope\", text: \"兜底\" }",
  ]
  let nodes = check_file(lines).nodes
  let inj = with_values(nodes, [("mail", "next")])
  assert_eq(str_field(node_of(inj, "mail").fields, "value"), "next")
  assert_eq(str_field(node_of(inj, "echo").fields, "text"), "next")
  // 回显指向不存在的字段：保留声明文本，不炸
  assert_eq(str_field(node_of(inj, "bad").fields, "text"), "兜底")
  // 没注入时保持声明值；回显空值则文本为空串（不是占位符）
  let inj2 = with_values(nodes, [])
  assert_eq(str_field(node_of(inj2, "mail").fields, "value"), "init")
  assert_eq(str_field(node_of(inj2, "echo").fields, "text"), "")
}

///|
/// S08 同一个字段连输两次：替换而不是追加（脏状态里重复塞同一 id 时取第一条）。
/// 这条钉的是「输入是幂等的替换语义」——若写成追加，`value=mail:a,mail:b` 会让
/// 回显读到哪个全凭解码顺序，和「受控」直接矛盾。
test "S08 重复输入同一字段：替换不追加" {
  // set_val 吃的是「值表」而不是整个 state：这一层只认数组，state 的组装在调用方。
  let v0 : Array[(String, String)] = set_val([], "mail", "a")
  let v1 : Array[(String, String)] = set_val(v0, "mail", "bb")
  assert_eq(v1.length(), 1)
  assert_eq(v1[0].1, "bb")
  let st : UiState = { hidden: [], selected: [], scroll: [], value: v1 , checked: [], disabled: [], unknown: [],
    drag: [] }
  assert_eq(encode_state(st), "value=mail:bb")
  // 空值 = 清空字段，整条删掉（不是留一条空值）
  let v2 : Array[(String, String)] = set_val(v1, "mail", "")
  assert_eq(v2.length(), 0)
  // 查找取第一条；脏输入里重复同一个 id 时不许读到后一条
  assert_eq(lookup_val([("mail", "first"), ("mail", "second")], "mail"), Some("first"))
  assert_eq(lookup_val(v2, "mail"), None)
  // 解码侧同样去重：`value=mail:a,mail:b` 只留第一条，回显不会因为重复而抖
  let dup = parse_state("value=mail:a,mail:b")
  assert_eq(dup.value.length(), 1)
  assert_eq(dup.value[0].1, "a")
}

///|
/// S09 多字段同时有值：编码用逗号分段，顺序按插入序，往返逐字段相同。
test "S09 多字段同时有值：逗号分段可往返" {
  let v : Array[(String, String)] = set_val(set_val([], "mail", "a@lumen.dev"), "bio", "写代码")
  let a : UiState = { hidden: [], selected: [], scroll: [], value: v , checked: [], disabled: [], unknown: [],
    drag: [] }
  assert_eq(encode_state(a), "value=mail:a@lumen.dev,bio:写代码")
  let back = parse_state(encode_state(a))
  assert_eq(back.value.length(), 2)
  assert_eq(back.value[0].0, "mail")
  assert_eq(back.value[1].0, "bio")
  assert_eq(back.value[1].1, "写代码")
  // 前面还有视图段时，value 仍是最后一段（段序固定）
  let b : UiState = { hidden: [], selected: ["t1"], scroll: [], value: v , checked: [], disabled: [], unknown: [],
    drag: [] }
  assert_eq(encode_state(b), "selected=t1;value=mail:a@lumen.dev,bio:写代码")
}
