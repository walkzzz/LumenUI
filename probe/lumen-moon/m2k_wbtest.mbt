///|
/// M2-K `Checkbox.checked` / `Switch.on`：首帧的开关态。规格卡：docs/规格卡-M2-K-checked-on.md
///
/// 实验（.csiv/exp_m2k3.mjs）证过：控制变量下 `checked: true` 与 `false` 的盒**逐字节相同**，
/// 且绘制层把 `Switch` 永远画成「开着」——写 `on: false` 的人得到的是「开」，还没有任何视觉线索。
/// 那一条比「字段没被执行」更糟：错误看不出来，因为看不出区别。
///
/// 判据口径（E55）：判某个盒的某个字段一律取盒对象比布尔值，不在 JSON 文本里数出现次数。

///|
fn m2k_find(boxes : Array[Box], id : String) -> Box {
  for b in boxes {
    if b.id == id {
      return b
    }
  }
  abort("m2k_find 找不到盒 " + id)
}

///|
fn m2k_nodes() -> Array[Node] {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Checkbox { id: \"c_on\", parent_id: \"root\", label: \"勾上\", checked: true }",
    "Checkbox { id: \"c_off\", parent_id: \"root\", label: \"没勾\", checked: false }",
    "Checkbox { id: \"c_none\", parent_id: \"root\", label: \"没写\" }",
    "Switch { id: \"s_on\", parent_id: \"root\", label: \"开着\", on: true }",
    "Switch { id: \"s_off\", parent_id: \"root\", label: \"关着\", on: false }",
    "Text { id: \"plain\", parent_id: \"root\", text: \"文字\" }",
    "Button { id: \"btn\", parent_id: \"root\", label: \"按钮\" }",
  ]
  check_file(src).nodes
}

///|
/// S25 `on` 派生三态：Checkbox 读 checked、Switch 读 on、其余恒 **false**。
/// 注意方向与 `en` 相反：`en` 恒 true 表示「不拦」，`on` 恒 false 表示「没开」——
/// 默认值不对称是语义决定的，谁把它写成「恒 true」等于把所有开关默认打开。
test "S25 on 三态：Checkbox 读 checked、Switch 读 on、其余恒 false" {
  let boxes = layout_screen(m2k_nodes())
  let got : Array[(String, Bool)] = []
  for b in boxes {
    got.push((b.id, b.on))
  }
  let expect : Array[(String, Bool)] = [
    ("root", false), ("c_on", true), ("c_off", false), ("c_none", false),
    ("s_on", true), ("s_off", false), ("plain", false), ("btn", false),
  ]
  assert_eq(got.length(), expect.length())
  for i = 0; i < expect.length(); i = i + 1 {
    assert_eq(got[i].0, expect[i].0)
    assert_eq(got[i].1, expect[i].1)
  }
}

///|
/// S25b 滚动复制处不许把 `on` 丢掉（M2-H/M2-J 的原样重演：真语料零 `checked`，
/// 必须用构造语料，且要让它真滚一次走到 `copy_box`）。
test "S25b 滚动复制保住 on" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "ScrollView { id: \"feed\", parent_id: \"root\", height: 160, padding: 0, direction: Vertical, scrollbar: Auto }",
    "ListTile { id: \"g1\", parent_id: \"feed\", title: \"1\" }",
    "ListTile { id: \"g2\", parent_id: \"feed\", title: \"2\" }",
    "ListTile { id: \"g3\", parent_id: \"feed\", title: \"3\" }",
    "Checkbox { id: \"agree\", parent_id: \"feed\", label: \"我已阅读\", checked: true }",
    "Button { id: \"pull\", parent_id: \"root\", label: \"滚\", on_tap: \"scrollby:feed=96\" }",
  ]
  let nodes = check_file(src).nodes
  let base = layout_screen(nodes)
  let mut px = 0
  let mut py = 0
  for b in base {
    if b.id == "pull" {
      px = b.x + b.w / 2
      py = b.y + b.h / 2
    }
  }
  // M2-L 起 `state` 是唯一真相：空串等于「一个都没勾」。
  // 真实链路是 render 先回一份 `state`（里面折了声明），宿主再把它递回 dispatch。
  let first = encode_state(init_state(nodes))
  let d = dispatch(nodes, first, px, py)
  assert_eq(d.handled, true)
  let mut found = false
  let mut on_ok = false
  for b in d.boxes {
    if b.id == "agree" {
      found = true
      on_ok = b.on
    }
  }
  assert_true(found)
  assert_true(on_ok)
}

///|
/// S25c 控制变量：同 label、只改 `checked` 的两个盒，**只有 `on` 不同**。
/// 这条挡的是「差异来自别的字段」——实验里我第一次就把它判错了：
/// 两个 checkbox 的 label 不同，盒当然不同，但那差异不是 checked 的功劳。
test "S25c 控制变量：只改 checked 时两盒差异只在 on" {
  let a = m2k_find(layout_screen(check_file([
    "Column { id: \"root\", spacing: 8 }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同一句话\", checked: true }",
  ]).nodes), "cb")
  let b = m2k_find(layout_screen(check_file([
    "Column { id: \"root\", spacing: 8 }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同一句话\", checked: false }",
  ]).nodes), "cb")
  // ① 必须不同（on 生效了）
  assert_true(a.on != b.on)
  assert_true(a.on)
  // ② 差异必须只在 on：把其他每个字段逐个比，全都要等
  assert_eq(a.id, b.id)
  assert_eq(a.kind, b.kind)
  assert_eq(a.parent, b.parent)
  assert_eq(a.x, b.x)
  assert_eq(a.y, b.y)
  assert_eq(a.w, b.w)
  assert_eq(a.h, b.h)
  assert_eq(a.depth, b.depth)
  assert_eq(a.label, b.label)
  assert_eq(a.sel, b.sel)
  assert_eq(a.vis, b.vis)
  assert_eq(a.tone, b.tone)
  assert_eq(a.en, b.en)
}

///|
/// S25d `checked` 与 `selected` 是两件事：同父两个 `checked: true` 合法（开关可以全开），
/// 不许被 M2-I 的 `selected` 分组规则误伤。
test "S25d 两个 checked 同时成立，不与 selected 分组冲突" {
  let res = check_file([
    "Column { id: \"root\", spacing: 8 }",
    "Checkbox { id: \"a\", parent_id: \"root\", label: \"A\", checked: true }",
    "Checkbox { id: \"b\", parent_id: \"root\", label: \"B\", checked: true }",
  ])
  assert_eq(res.rejected, 0)
  let boxes = layout_screen(res.nodes)
  assert_true(m2k_find(boxes, "a").on)
  assert_true(m2k_find(boxes, "b").on)
}
