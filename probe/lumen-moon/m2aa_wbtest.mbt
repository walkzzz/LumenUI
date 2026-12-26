///|
/// M2-AA 白盒用例（lib）：`Tabs` 从叶子变容器，段 = 真子节点。
/// 规格卡 docs/规格卡-M2-AA-tabs-segments.md §4（P1–P6）、§5（布局口径）。
///
/// 这一组的关键不是「多了一个盒」，而是**段第一次可以被指着说**：
/// 段宽、段位、段选中、段的命中、段的裁剪，全部有了盒。

///|
/// 一条 Tabs 屏：Column(pad 12, w 360) 里一条 Tabs，Tabs 下挂 n 个 Ghost Button。
fn aa_tabs_screen(n : Int, extra : Array[(String, String)]) -> Array[Node] {
  let tabs_fields : Array[(String, String)] = []
  for p in extra {
    tabs_fields.push(p)
  }
  let ns : Array[Node] = [
    mk("Column", "root", "", [("width", "360"), ("padding", "12")]),
    mk("Tabs", "bar", "root", tabs_fields),
  ]
  let labels = ["\"全部\"", "\"已支付\"", "\"已取消\""]
  let mut i = 0
  while i < n && i < 3 {
    ns.push(mk("Button", "t\{i}", "bar", [("label", labels[i]), ("variant", "Ghost")]))
    i = i + 1
  }
  ns
}

///|
/// A165（P1）：挂 3 个子 → 盒表 5 盒，**三个子真的在里面**。
/// 起点实测（1.28.0）：`rej=0` 而盒表只有 2 盒，子被静默吞掉（第十三例）。
test "A165 Tabs 的子必须进盒表" {
  let boxes = layout_screen(aa_tabs_screen(3, []))
  assert_eq(boxes.length(), 5)
  // 三个子各取一次宽度（find_box 找不到会 panic，取到就说明在里面）
  assert_eq(find_box(boxes, "t0").w, 112)
  assert_eq(find_box(boxes, "t1").w, 112)
  assert_eq(find_box(boxes, "t2").w, 112)
}

///|
/// A166（P1）：三段**边界式**等分（E97）。w=360、pad=12 → inner=336、n=3：
/// `L(i) = 12 + 336*i/3` → 12 / 124 / 236 / 348，每段 112。
/// 这条同时钉「首尾相接」与「总和 = 内宽」：少一个像素都不行。
test "A166 三段等分（边界式）" {
  let boxes = layout_screen(aa_tabs_screen(3, []))
  let t0 = find_box(boxes, "t0")
  let t1 = find_box(boxes, "t1")
  let t2 = find_box(boxes, "t2")
  assert_eq(t0.x, 12)
  assert_eq(t0.w, 112)
  assert_eq(t1.x, 124)
  assert_eq(t1.w, 112)
  assert_eq(t2.x, 236)
  assert_eq(t2.w, 112)
  assert_eq(t1.x, t0.x + t0.w)
  assert_eq(t2.x, t1.x + t1.w)
  assert_eq(t2.x + t2.w, 348)
}

///|
/// A167（P2）：`active: 1` → 第 1 个子 `sel=true`、其余 `false`。
/// 段的高亮由**布局核**一次决定（E99），`mark_selected` 之后可以覆盖它，
/// 但布局核必须给得出初值——否则首帧就是「一格都不亮」。
test "A167 active 派生 sel" {
  let boxes = layout_screen(aa_tabs_screen(3, [("active", "1")]))
  assert_false(find_box(boxes, "t0").sel)
  assert_true(find_box(boxes, "t1").sel)
  assert_false(find_box(boxes, "t2").sel)
}

///|
/// A168（P3）：`count: 2` 而实际 3 个子 → `E3` 拒，诊断码必须是 `E3`。
/// 有子实体的那天起，`count` 就不再是「随便写个数字先画槽」，而是一条**必须对得上**的断言。
test "A168 count 与子数不一致 → E3" {
  let r = check_file([
    "Column { id: \"root\", width: 360 }",
    "Tabs { id: \"bar\", parent_id: \"root\", count: 2 }",
    "Button { id: \"t0\", parent_id: \"bar\", label: \"全部\", variant: Ghost }",
    "Button { id: \"t1\", parent_id: \"bar\", label: \"已支付\", variant: Ghost }",
    "Button { id: \"t2\", parent_id: \"bar\", label: \"已取消\", variant: Ghost }",
  ])
  assert_eq(r.rejected, 1)
  assert_eq(r.diags[0].code, "E3")
}

///|
/// A169（回归）：**无子** + `count: 4` → `tabs=4 / tab=0`，与 1.28.0 **逐字段相同**。
/// 这是兼容的那一半：「没有段实体时按声明画 N 个空槽」的能力不许因为容器化而丢。
test "A169 无子 + count 仍是 1.28.0 的口径" {
  let b = find_box(layout_screen(aa_tabs_screen(0, [("count", "4")])), "bar")
  assert_eq(b.tabs, 4)
  assert_eq(b.tab, 0)
  assert_eq(b.w, 336)
  assert_eq(b.h, 40)
}

///|
/// A170（回归）：无子、不写 `count` → 两个哨兵 `-1`（E89）。
test "A170 无子且不写 count 两个哨兵" {
  let b = find_box(layout_screen(aa_tabs_screen(0, [])), "bar")
  assert_eq(b.tabs, -1)
  assert_eq(b.tab, -1)
}

///|
/// A171（§5.2）：子高 = 40 − 4（底部 4px 留给基线与指示条），子顶与父顶对齐。
/// 不留这 4px，指示条就会被子的底色盖掉（绘制顺序的最后一步等于白做）。
test "A171 子高 36，子顶对齐父顶" {
  let boxes = layout_screen(aa_tabs_screen(3, []))
  let bar = find_box(boxes, "bar")
  let t0 = find_box(boxes, "t0")
  assert_eq(bar.h, 40)
  assert_eq(bar.y, 12)
  assert_eq(t0.y, 12)
  assert_eq(t0.h, 36)
}

///|
/// A172（不变量，防过度）：`count: 3` 与 3 个子一致 → **不许拒**。
/// 把「校验」做成「有 count 就报错」是最容易犯的过度修正。
test "A172 count 与子数一致不拒" {
  let r = check_file([
    "Column { id: \"root\", width: 360 }",
    "Tabs { id: \"bar\", parent_id: \"root\", count: 3 }",
    "Button { id: \"t0\", parent_id: \"bar\", label: \"全部\", variant: Ghost }",
    "Button { id: \"t1\", parent_id: \"bar\", label: \"已支付\", variant: Ghost }",
    "Button { id: \"t2\", parent_id: \"bar\", label: \"已取消\", variant: Ghost }",
  ])
  assert_eq(r.rejected, 0)
}

///|
/// A173（E97 的正题）：**除不尽**的等分。
/// inner=336、n=5：边界式给出 `L = 12/79/146/213/280/348`
/// → 段宽 `67,67,67,67,68`。
/// **累加式会给出 67,67,67,67,67，最后一段右边界停在 347**——少 1 像素，
/// 这正是 E97 要钉的那一类：只有 `inner % n ≠ 0` 时才暴露。
test "A173 除不尽的等分：最后一段吃掉余数" {
  let ns : Array[Node] = [
    mk("Column", "root", "", [("width", "360"), ("padding", "12")]),
    mk("Tabs", "bar", "root", []),
  ]
  let mut i = 0
  while i < 5 {
    ns.push(mk("Button", "t\{i}", "bar", [("label", "\"x\""), ("variant", "Ghost")]))
    i = i + 1
  }
  let boxes = layout_screen(ns)
  let b0 = find_box(boxes, "t0")
  let b4 = find_box(boxes, "t4")
  assert_eq(b0.x, 12)
  assert_eq(b0.w, 67)
  assert_eq(b4.x, 280)
  assert_eq(b4.w, 68)
  assert_eq(b4.x + b4.w, 348)
}

///|
/// A174（补覆盖）：有段实体时 `active` 跟**子数**比，不是跟 `count` 比。
/// 3 个子、`active: 3`（下标只到 2）→ `E3`，被拒的 Tabs 连同它的段一起不进盒表。
/// 这一条是覆盖率读数逼出来的：`c = 57/58`，唯一没走到的就是 `check.mbt` 里
/// `active >= kids` 的那个 `diags.push`——**判据写了、测试没走**，等于没有。
test "A174 有子时 active 越界拒" {
  let r = check_file([
    "Column { id: \"root\", width: 360 }",
    "Tabs { id: \"bar\", parent_id: \"root\", active: 3 }",
    "Button { id: \"t0\", parent_id: \"bar\", label: \"a\", variant: Ghost }",
    "Button { id: \"t1\", parent_id: \"bar\", label: \"b\", variant: Ghost }",
    "Button { id: \"t2\", parent_id: \"bar\", label: \"c\", variant: Ghost }",
  ])
  assert_eq(r.rejected, 1)
  assert_eq(r.diags.length(), 1)
  assert_eq(r.diags[0].code, "E3")
  assert_eq(r.nodes.length(), 4)
}
