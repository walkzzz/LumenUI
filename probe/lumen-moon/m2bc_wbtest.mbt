///|
/// M2-BC：语义树投影（借 CUI 的 SemanticsNode）。
/// 判据见 docs/规格卡-M2-BC-semantics.md 与 docs/准出判据.md E128。
fn sem_find(rows : Array[SemNode], id : String) -> SemNode? {
  for r in rows {
    if r.id == id {
      return Some(r)
    }
  }
  None
}

///|
test "S43 语义 role 表（有损投影：结构容器与 Divider 不进树）" {
  let rows = semantics_of(
    mount_nodes([
      "Column { id: \"root\", spacing: 8, padding: 12 }",
      "Text { id: \"title\", parent_id: \"root\", text: \"标题\", size: 18 }",
      "Image { id: \"img\", parent_id: \"root\", src: \"asset://a.png\", width: Px(40), height: Px(40) }",
      "Icon { id: \"ic\", parent_id: \"root\", name: \"star\" }",
      "Divider { id: \"dv\", parent_id: \"root\" }",
      "Card { id: \"card\", parent_id: \"root\", title: \"账户\", padding: 8 }",
      "Checkbox { id: \"cb\", parent_id: \"card\", label: \"同意\" }",
      "Switch { id: \"sw\", parent_id: \"card\", label: \"通知\" }",
      "Slider { id: \"sl\", parent_id: \"card\", min: 0, max: 100, value: 30 }",
      "ProgressBar { id: \"pb\", parent_id: \"card\", value: 1, total: 3 }",
      "Tabs { id: \"tabs\", parent_id: \"card\" }",
      "Button { id: \"t1\", parent_id: \"tabs\", label: \"全部\" }",
      "Button { id: \"t2\", parent_id: \"tabs\", label: \"已付\" }",
      "ListTile { id: \"li\", parent_id: \"root\", title: \"资料\", subtitle: \"已登录\" }",
      "Badge { id: \"bd\", parent_id: \"root\", text: \"新\" }",
      "Toast { id: \"ts\", parent_id: \"root\", text: \"已保存\" }",
    ]),
    "",
  )
  // 纯结构容器（Column/Card 里的 Card 例外）与 Divider 不进树
  assert_true(sem_find(rows, "root").is_none())
  assert_true(sem_find(rows, "dv").is_none())
  // role 表逐项
  assert_eq(sem_find(rows, "title").unwrap().role, "text")
  assert_eq(sem_find(rows, "img").unwrap().role, "img")
  assert_eq(sem_find(rows, "ic").unwrap().role, "img")
  assert_eq(sem_find(rows, "card").unwrap().role, "group")
  assert_eq(sem_find(rows, "cb").unwrap().role, "checkbox")
  assert_eq(sem_find(rows, "sw").unwrap().role, "switch")
  assert_eq(sem_find(rows, "sl").unwrap().role, "slider")
  assert_eq(sem_find(rows, "pb").unwrap().role, "progressbar")
  assert_eq(sem_find(rows, "tabs").unwrap().role, "tablist")
  // 父是 Tabs 的 Button 是 tab，不是 button
  assert_eq(sem_find(rows, "t1").unwrap().role, "tab")
  assert_eq(sem_find(rows, "t2").unwrap().role, "tab")
  assert_eq(sem_find(rows, "li").unwrap().role, "listitem")
  assert_eq(sem_find(rows, "bd").unwrap().role, "status")
  assert_eq(sem_find(rows, "ts").unwrap().role, "alert")
  assert_eq(rows.length(), 14)
}

///|
test "S44 有损父子链、visible:false 与滚动 vis 过滤" {
  // 09_tabs：root Column 与 panel_* 都不进树，段挂在 tabs 下；被藏面板整棵缺席
  let tabs_nodes = mount_nodes(corpus()[8].1)
  let st0 = encode_state(init_state(tabs_nodes))
  let rows = semantics_of(tabs_nodes, st0)
  assert_eq(sem_find(rows, "tabs").unwrap().role, "tablist")
  assert_eq(sem_find(rows, "tab_a").unwrap().parent, "tabs")
  assert_eq(sem_find(rows, "tab_b").unwrap().parent, "tabs")
  // panel_a 是纯结构容器 → pa_a 与 a1 折到空父（root 也不进树）
  assert_eq(sem_find(rows, "pa_a").unwrap().parent, "")
  assert_eq(sem_find(rows, "a1").unwrap().parent, "")
  assert_true(sem_find(rows, "panel_a").is_none())
  // 初态 hidden=panel_b,panel_c → 被藏面板里的节点不在语义树里
  assert_true(sem_find(rows, "pa_b").is_none())
  assert_true(sem_find(rows, "b1").is_none())
  assert_true(sem_find(rows, "pa_c").is_none())
  // 无隐藏段时它们回来
  let rows2 = semantics_of(tabs_nodes, "hidden=")
  assert_true(sem_find(rows2, "pa_b").is_some())
  assert_true(sem_find(rows2, "b1").is_some())
  // 10_feed：滚出视口的行 vis=false，不进树；滚下去后换一批
  let feed_nodes = mount_nodes(corpus()[9].1)
  let s0 = semantics_of(feed_nodes, encode_state(init_state(feed_nodes)))
  assert_true(sem_find(s0, "f1").is_some())
  assert_true(sem_find(s0, "f6").is_none())
  let s1 = semantics_of(feed_nodes, "scroll=feed:68")
  assert_true(sem_find(s1, "f1").is_none())
  assert_true(sem_find(s1, "f6").is_some())
  // ScrollView 自身是纯结构容器，不进树
  assert_true(sem_find(s1, "feed").is_none())
}

///|
test "S45 label/value 口径：TextField 两槽、secure 已掩码、千分比与副标题" {
  let rows = semantics_of(
    mount_nodes([
      "Column { id: \"root\", spacing: 4, padding: 12 }",
      "TextField { id: \"tf\", parent_id: \"root\", placeholder: \"邮箱\", max_chars: 32 }",
      "TextField { id: \"pw\", parent_id: \"root\", placeholder: \"密码\", secure: true, max_chars: 16, value: \"hunter2\" }",
      "ProgressBar { id: \"pb\", parent_id: \"root\", value: 1, total: 3 }",
      "Slider { id: \"sl\", parent_id: \"root\", min: 0, max: 100, value: 30 }",
      "ListTile { id: \"li\", parent_id: \"root\", title: \"资料\", subtitle: \"已登录\", trailing: \">\" }",
      "Image { id: \"img\", parent_id: \"root\", src: \"asset://a.png\", width: Px(40), height: Px(40) }",
    ]),
    "",
  )
  // 占位态：label=占位符、value=""；有值态反之，两槽相加 == 盒 label
  let tf = sem_find(rows, "tf").unwrap()
  assert_eq(tf.label, "邮箱")
  assert_eq(tf.value, "")
  let pw = sem_find(rows, "pw").unwrap()
  assert_eq(pw.label, "")
  assert_eq(pw.value, "•••••••")
  // secure 明文不进语义树（任何字段都不含）
  let js = semantics_json(
    mount_nodes([
      "Column { id: \"root\" }",
      "TextField { id: \"pw\", parent_id: \"root\", placeholder: \"密码\", secure: true, max_chars: 16, value: \"hunter2\" }",
    ]),
    "",
  )
  assert_true(count_sub(js, "hunter2") == 0)
  assert_true(count_sub(js, "•••••••") == 1)
  // 千分比是盒上的原始整数，不二次舍入
  assert_eq(sem_find(rows, "pb").unwrap().value, "333")
  assert_eq(sem_find(rows, "sl").unwrap().value, "300")
  // ListTile 的 value 是副标题；Image 的 value 是 src
  assert_eq(sem_find(rows, "li").unwrap().label, "资料")
  assert_eq(sem_find(rows, "li").unwrap().value, "已登录")
  assert_eq(sem_find(rows, "img").unwrap().label, "")
  assert_eq(sem_find(rows, "img").unwrap().value, "asset://a.png")
}

///|
fn count_sub(s : String, sub : String) -> Int {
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
test "S46 actions 与状态位：真能执行的才列，禁用/加载中为空" {
  let nodes = mount_nodes([
    "Column { id: \"root\", spacing: 6, padding: 12 }",
    "Button { id: \"go\", parent_id: \"root\", label: \"去\", on_tap: \"hide:hint\" }",
    "Button { id: \"dead\", parent_id: \"root\", label: \"空\" }",
    "Button { id: \"off\", parent_id: \"root\", label: \"禁\", enabled: false, on_tap: \"hide:hint\" }",
    "Button { id: \"busy\", parent_id: \"root\", label: \"忙\", loading: true, on_tap: \"hide:hint\" }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同意\", checked: true }",
    "Switch { id: \"sw\", parent_id: \"root\", label: \"通知\", on: true }",
    "Tabs { id: \"tabs\", parent_id: \"root\", active: 0 }",
    "Button { id: \"t1\", parent_id: \"tabs\", label: \"全部\" }",
    "Button { id: \"t2\", parent_id: \"tabs\", label: \"已付\", on_tap: \"show:hint\" }",
    "TextField { id: \"tf\", parent_id: \"root\", placeholder: \"姓名\", on_change: \"hide:hint\" }",
    "Slider { id: \"sl\", parent_id: \"root\", value: 40 }",
    "ListTile { id: \"li\", parent_id: \"root\", title: \"行\", on_tap: \"hide:hint\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"确认\", closable: true, on_close: \"hide:dlg\" }",
    "Dialog { id: \"dlg2\", parent_id: \"root\", title: \"只读\", closable: true }",
  ])
  let st = encode_state(init_state(nodes))
  let rows = semantics_of(nodes, st)
  assert_eq(sem_find(rows, "go").unwrap().actions.join(","), "tap")
  assert_eq(sem_find(rows, "dead").unwrap().actions.join(","), "")
  // 声明 enabled:false 折进初态 disabled=off → 无动作且 disabled=true
  let off = sem_find(rows, "off").unwrap()
  assert_true(off.disabled)
  assert_eq(off.actions.join(","), "")
  // loading:true → busy=true 且动作被拦（与 dispatch 的 !en || ld 同一出口）
  let busy = sem_find(rows, "busy").unwrap()
  assert_true(busy.busy)
  assert_true(!busy.disabled)
  assert_eq(busy.actions.join(","), "")
  let cb = sem_find(rows, "cb").unwrap()
  assert_true(cb.checked)
  assert_eq(cb.actions.join(","), "toggle")
  let sw = sem_find(rows, "sw").unwrap()
  assert_true(sw.checked)
  assert_eq(sw.actions.join(","), "toggle")
  assert_eq(sem_find(rows, "t1").unwrap().actions.join(","), "select")
  assert_eq(sem_find(rows, "t1").unwrap().selected, true)
  assert_eq(sem_find(rows, "t2").unwrap().actions.join(","), "select,tap")
  assert_eq(sem_find(rows, "tf").unwrap().actions.join(","), "input")
  // Slider 没有事件入口，不虚报动作
  assert_eq(sem_find(rows, "sl").unwrap().actions.join(","), "")
  assert_eq(sem_find(rows, "li").unwrap().actions.join(","), "tap")
  // Dialog 自己没有点击动作；合成 Close 读父的 on_close
  assert_eq(sem_find(rows, "dlg").unwrap().actions.join(","), "")
  assert_eq(sem_find(rows, "dlg__close").unwrap().role, "button")
  assert_eq(sem_find(rows, "dlg__close").unwrap().actions.join(","), "tap")
  // closable 但没写 on_close → 叉在树里但无动作（按了不起作用，不许虚报）
  assert_eq(sem_find(rows, "dlg2__close").unwrap().actions.join(","), "")
}
