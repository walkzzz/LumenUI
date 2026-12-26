///|
/// M2-J `Button.enabled`：禁用的按钮必须真的不能点。规格卡：docs/规格卡-M2-J-enabled.md
///
/// 要钉的事实：`enabled` 现在只是「闸门会校验的字段」，没有任何使用者——
/// 写 `false` 的按钮照样执行 on_tap，而且**冒泡还行**：父容器有 on_tap 时，
/// 点禁用子按钮会把父的动作执行掉（实验 `.csiv/exp_m2j.mjs` 第四条）。

///|
fn m2j_nodes() -> Array[Node] {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Button { id: \"dis\", parent_id: \"root\", label: \"禁用\", enabled: false, on_tap: \"hide:tip\" }",
    "Button { id: \"on\", parent_id: \"root\", label: \"可用\", enabled: true, on_tap: \"hide:tip\" }",
    "Button { id: \"dflt\", parent_id: \"root\", label: \"不写\", on_tap: \"hide:tip\" }",
    "Text { id: \"t\", parent_id: \"root\", text: \"文字\" }",
    "Column { id: \"c\", parent_id: \"root\" }",
    "Text { id: \"tip\", parent_id: \"root\", text: \"点过就藏\" }",
  ]
  check_file(src).nodes
}

///|
/// S23 `en` 派生三态 + 非 Button 恒 true + 复制路径不丢。
/// 这一条挡的是「只有 Button 才懂 enabled」被写成「谁都懂」或「谁都不懂」。
test "S23 en 三态与服务端默认值" {
  let boxes = layout_screen(m2j_nodes())
  let got : Array[(String, Bool)] = []
  for b in boxes {
    got.push((b.id, b.en))
  }
  // 只有 Button 读 enabled；Text/Column 恒 true（它们根本没有这个字段，闸门也不许写）
  let expect : Array[(String, Bool)] = [
    ("root", true), ("dis", false), ("on", true), ("dflt", true),
    ("t", true), ("c", true), ("tip", true),
  ]
  assert_eq(got.length(), expect.length())
  for i = 0; i < expect.length(); i = i + 1 {
    assert_eq(got[i].0, expect[i].0)
    assert_eq(got[i].1, expect[i].1)
  }
}

///|
/// S23b 滚动复制处不许把 `en` 丢掉（M2-H D28 的原样重演：真语料里一个禁用按钮都没有，
/// 必须用构造语料，且要让它真滚一次走到 `copy_box`）。
test "S23b 滚动复制保住 en" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "ScrollView { id: \"feed\", parent_id: \"root\", height: 160, padding: 0, direction: Vertical, scrollbar: Auto }",
    "ListTile { id: \"g1\", parent_id: \"feed\", title: \"1\" }",
    "ListTile { id: \"g2\", parent_id: \"feed\", title: \"2\" }",
    "ListTile { id: \"g3\", parent_id: \"feed\", title: \"3\" }",
    "Button { id: \"inner_dis\", parent_id: \"feed\", label: \"容器内禁用\", enabled: false }",
    "Button { id: \"pull\", parent_id: \"root\", label: \"滚\", on_tap: \"scrollby:feed=96\" }",
  ]
  let nodes = check_file(src).nodes
  let base = layout_screen(nodes)
  let pull = hit_test(base, 60, 300)
  ignore(pull)
  // 直接走 dispatch：点 pull 让它真滚，触发 copy_box 那条路径
  let mut px = 0
  let mut py = 0
  for b in base {
    if b.id == "pull" {
      px = b.x + b.w / 2
      py = b.y + b.h / 2
    }
  }
  // M2-M：Box.en 由 state 覆盖，声明只是初值 → 必须先取初态再递回
  let s0 = encode_state(init_state(nodes))
  assert_eq(s0, "disabled=inner_dis")
  let d = dispatch(nodes, s0, px, py)
  assert_eq(d.handled, true)
  let mut found = false
  let mut en_ok = false
  for b in d.boxes {
    if b.id == "inner_dis" {
      found = true
      en_ok = !b.en
    }
  }
  assert_true(found)
  assert_true(en_ok)
}

///|
/// S24 禁用按钮吞掉点击：不执行、不冒泡、`blocked=true`。
/// 四件事一起钉：谁被点中、有没有执行、有没有被拦、状态有没有变。
test "S24 en:false 吞掉点击且不冒泡" {
  let nodes = m2j_nodes()
  let base = layout_screen(nodes)
  let mut dx = 0
  let mut dy = 0
  for b in base {
    if b.id == "dis" {
      dx = b.x + b.w / 2
      dy = b.y + b.h / 2
    }
  }
  // M2-M：先取初态（声明 enabled:false 折进 disabled 段），再递回——口径见规格卡 §7
  let s0 = encode_state(init_state(nodes))
  assert_eq(s0, "disabled=dis")
  let d = dispatch(nodes, s0, dx, dy)
  assert_eq(d.hit, true)
  assert_eq(d.id, "dis")
  assert_eq(d.blocked, true)
  assert_eq(d.handled, false)
  assert_eq(d.handler, "")
  assert_eq(d.action, "")
  // 状态一个字都不许变：藏在其中的 `hide:tip` 没执行，disabled 段原样回来
  assert_eq(d.state, s0)
}

///|
/// S24b 可用按钮照旧：`blocked=false`、`handled=true`、动作真的执行了。
/// 没有这一条，「把所有点击都拦掉」也能让 S24 绿。
test "S24b en:true 与不写照旧执行" {
  let nodes = m2j_nodes()
  let base = layout_screen(nodes)
  let mut dx = 0
  let mut dy = 0
  for b in base {
    if b.id == "dflt" {
      dx = b.x + b.w / 2
      dy = b.y + b.h / 2
    }
  }
  let d = dispatch(nodes, "", dx, dy)
  assert_eq(d.hit, true)
  assert_eq(d.blocked, false)
  assert_eq(d.handled, true)
  assert_eq(d.handler, "dflt")
  assert_eq(d.state, "hidden=tip")
}

///|
/// S24c 父容器可点时，点禁用的子按钮不许把父的动作执行掉。
/// 这条是 §1 第四条事实的反向断言，也是最危险的那个结构（误触即删）。
test "S24c 禁用子不触发父的 on_tap" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Card { id: \"card\", parent_id: \"root\", on_tap: \"hide:tip\" }",
    "Button { id: \"del\", parent_id: \"card\", label: \"删除\", enabled: false, variant: Danger }",
    "Text { id: \"tip\", parent_id: \"root\", text: \"父的提示\" }",
  ]
  let nodes = check_file(src).nodes
  let base = layout_screen(nodes)
  let mut dx = 0
  let mut dy = 0
  for b in base {
    if b.id == "del" {
      dx = b.x + b.w / 2
      dy = b.y + b.h / 2
    }
  }
  let s0 = encode_state(init_state(nodes))
  assert_eq(s0, "disabled=del")
  let d = dispatch(nodes, s0, dx, dy)
  assert_eq(d.hit, true)
  assert_eq(d.id, "del")
  assert_eq(d.blocked, true)
  assert_eq(d.handler, "")
  assert_eq(d.handled, false)
  assert_eq(d.state, s0)
}
