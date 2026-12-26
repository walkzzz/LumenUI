///|
/// M2-U `Row`/`Column` 的 `align` 两轴都生效。规格卡：docs/规格卡-M2-U-align-main-axis.md
///
/// 要钉的事实：`align` 是九宫格，**主轴**决定整排靠哪（本段之前一律等于「靠前」），
/// 而**交叉轴**不许被主轴带跑。

///|
fn m2u_boxes(lines : Array[String]) -> Array[Box] {
  layout_screen(check_file(lines).nodes)
}

///|
fn m2u_box(boxes : Array[Box], id : String) -> Box {
  for b in boxes {
    if b.id == id {
      return b
    }
  }
  abort("m2u_box 找不到 " + id + "；盒数 " + boxes.length().to_string())
}

///|
/// Row 300×120 + 两个 60×40 的子，spacing 0 → 整排 120，余 180。
fn m2u_row(align : String) -> Array[String] {
  [
    "Column { id: \"root\", padding: 0 }",
    "Row { id: \"r\", parent_id: \"root\", width: Px(300), height: Px(120), spacing: 0" +
    align +
    " }",
    "Image { id: \"a\", parent_id: \"r\", width: Px(60), height: Px(40), src: \"p\" }",
    "Image { id: \"b\", parent_id: \"r\", width: Px(60), height: Px(40), src: \"p\" }",
  ]
}

///|
/// Column 300×300 + 两个 60×40 的子，spacing 0 → 整排 80，余 220。
fn m2u_col(align : String) -> Array[String] {
  [
    "Column { id: \"root\", width: Px(300), height: Px(300), padding: 0" + align + " }",
    "Image { id: \"a\", parent_id: \"root\", width: Px(60), height: Px(40), src: \"p\" }",
    "Image { id: \"b\", parent_id: \"root\", width: Px(60), height: Px(40), src: \"p\" }",
  ]
}

///|
fn m2u_ax(align : String) -> Int {
  m2u_box(m2u_boxes(m2u_row(align)), "a").x
}

///|
fn m2u_ay(align : String) -> Int {
  m2u_box(m2u_boxes(m2u_row(align)), "a").y
}

///|
fn m2u_cy(align : String) -> Int {
  m2u_box(m2u_boxes(m2u_col(align)), "a").y
}

///|
fn m2u_cx(align : String) -> Int {
  m2u_box(m2u_boxes(m2u_col(align)), "a").x
}

///|
/// A98 `Row align: CenterRight` 的主轴必须把整排推到右侧：a.x 不可能是 0。
/// 起点实测：`x=0`（与 `CenterLeft` 完全一样）——真断言红。
test "A98 Row 主轴右对齐必须动 x" {
  assert_true(m2u_ax(", align: CenterRight") != 0)
}

///|
/// A99 `Column align: Center` 的主轴必须把整列往下推：a.y 不可能是 0。
test "A99 Column 主轴居中必须动 y" {
  assert_true(m2u_cy(", align: Center") != 0)
}

///|
/// A100 三档落点精确：left=0，center=90，right=180（余 180 的一半与全量）。
test "A100 Row 主轴三档落点" {
  assert_eq(m2u_ax(""), 0)
  assert_eq(m2u_ax(", align: CenterLeft"), 0)
  assert_eq(m2u_ax(", align: Center"), 90)
  assert_eq(m2u_ax(", align: CenterRight"), 180)
}

///|
/// A101 `CenterLeft` 与不写：主轴不动（反向判据——改对语义不许顺手把左对齐也推了）。
test "A101 CenterLeft 主轴不动" {
  assert_eq(m2u_ax(", align: CenterLeft"), m2u_ax(""))
}

///|
/// A102 交叉轴不被主轴带跑：三档的 y 完全相同（都是竖直居中 = 40）。
test "A102 主轴不污染交叉轴" {
  let yl = m2u_ay(", align: CenterLeft")
  assert_eq(m2u_ay(", align: Center"), yl)
  assert_eq(m2u_ay(", align: CenterRight"), yl)
  assert_eq(yl, 40)
}

///|
/// A103 溢出保护：子总宽 > 容器宽时偏移必须为 0（不许为负把整排推到画布外）。
test "A103 溢出时偏移为 0" {
  let lines = [
    "Column { id: \"root\", padding: 0 }",
    "Row { id: \"r\", parent_id: \"root\", width: Px(100), height: Px(60), spacing: 0, align: CenterRight }",
    "Image { id: \"a\", parent_id: \"r\", width: Px(60), height: Px(40), src: \"p\" }",
    "Image { id: \"b\", parent_id: \"r\", width: Px(60), height: Px(40), src: \"p\" }",
  ]
  assert_eq(m2u_box(m2u_boxes(lines), "a").x, 0)
}

///|
/// A104 九宫格 9 个值全部可用，且主轴只产生 3 种取值。
test "A104 九宫格词表全覆盖" {
  let xs = [
    m2u_ax(", align: TopLeft"), m2u_ax(", align: TopCenter"), m2u_ax(", align: TopRight"),
    m2u_ax(", align: CenterLeft"), m2u_ax(", align: Center"), m2u_ax(", align: CenterRight"),
    m2u_ax(", align: BottomLeft"), m2u_ax(", align: BottomCenter"), m2u_ax(", align: BottomRight"),
  ]
  assert_eq(xs[0], 0)
  assert_eq(xs[1], 90)
  assert_eq(xs[2], 180)
  assert_eq(xs[3], 0)
  assert_eq(xs[4], 90)
  assert_eq(xs[5], 180)
  assert_eq(xs[6], 0)
  assert_eq(xs[7], 90)
  assert_eq(xs[8], 180)
}

///|
/// A105 主轴偏移在**内容区**内算，不是在整个盒子里算。
/// `Column` 300×300 + `padding: 20` → 内容区 y ∈ [20, 280)、高 260；两个 40 的子 → 余 180 → off=90
/// → a.y 必须是 20 + 90 = 110（若在整盒里算会得 90）。
///
/// 注意：规格卡原设计是「带 title 的卡片」，实测**不可达**——`title` 只在 `Card`/`Dialog`/`ListTile` 上，
/// 而 `align` 只在 `Row`/`Column` 上，两者没有交集（`Card` 写 `align` 被闸门拒）。
/// 所以改测 `padding`，测的是同一件事：**偏移的基准是内容区**。
test "A105 主轴偏移在内容区内算" {
  let lines = [
    "Column { id: \"root\", width: Px(300), height: Px(300), padding: 20, align: Center }",
    "Image { id: \"a\", parent_id: \"root\", width: Px(60), height: Px(40), src: \"p\" }",
    "Image { id: \"b\", parent_id: \"root\", width: Px(60), height: Px(40), src: \"p\" }",
  ]
  let a = m2u_box(m2u_boxes(lines), "a")
  assert_eq(a.y, 110)
}
