///|
/// M2-N `prog` 单元层。规格卡：docs/规格卡-M2-N-progressbar-value.md
///
/// 这一族钉的是 `prog_of` 的口径，不是布局。要防的具体事故是「用百分算」——
/// 百分下 `1/3` 只能是 `33`，绘制层再乘回去就有 1% 的系统偏差，而 1% 在 300px
/// 宽的槽上是 3px，肉眼看不出来、像素断言却会莫名其妙地飘。

///|
fn m2n_find(boxes : Array[Box], id : String) -> Box {
  let mut out = boxes[0]
  for b in boxes {
    if b.id == id {
      out = b
    }
  }
  out
}

///|
/// `v` 与 `t` 都是声明原文；`t < 0` 表示不写 `total`。
fn m2n_prog(v : Int, t : Int) -> Int {
  let tp = if t < 0 { "" } else { ", total: " + t.to_string() }
  let boxes = layout_screen(
    mount_nodes([
      "Column { id: \"root\", spacing: 8, padding: 16 }",
      "ProgressBar { id: \"p\", value: " + v.to_string() + tp + " }",
    ]),
  )
  m2n_find(boxes, "p").prog
}

///|
/// S28 三态：0 / 50 / 100 → 0 / 500 / 1000。千分比是「值与总量」的直接换算。
test "S28 prog 三态" {
  assert_eq(m2n_prog(0, 100), 0)
  assert_eq(m2n_prog(50, 100), 500)
  assert_eq(m2n_prog(100, 100), 1000)
}

///|
/// S28b `total` 不写按 100：最直觉的写法（只给 value）必须就是百分比。
test "S28b total 缺省 100" {
  assert_eq(m2n_prog(60, -1), 600)
}

///|
/// S28c `total:0` 给 0（除零保护），不是把 total 当 100、也不是崩。
test "S28c total 为 0 时 prog 为 0" {
  assert_eq(m2n_prog(60, 0), 0)
}

///|
/// S28d `value > total` 钳到 1000：只能表达「满了」，不许溢出槽外。
test "S28d 越界钳到 1000" {
  assert_eq(m2n_prog(100, 40), 1000)
}

///|
/// S28e 四舍五入到千分：1/3 → 333、2/3 → 667、3/8 → 375。
test "S28e 四舍五入" {
  assert_eq(m2n_prog(1, 3), 333)
  assert_eq(m2n_prog(2, 3), 667)
  assert_eq(m2n_prog(3, 8), 375)
}

///|
/// S28f 非 `ProgressBar` 恒 0，**含 `Slider`**：滑块可交互，值归 state 不归声明。
/// 若哪天给 Slider 也算了 prog，等于宣布「声明值就是滑块的真相」，那是拖动段才敢说的话。
test "S28f 非 ProgressBar 恒 0" {
  let boxes = layout_screen(
    mount_nodes([
      "Column { id: \"root\", spacing: 8, padding: 16 }",
      "Text { id: \"t\", text: \"说明\" }",
      "Button { id: \"b\", label: \"确定\" }",
      "Slider { id: \"s\", min: 0, max: 100, value: 50 }",
      "Checkbox { id: \"c\", label: \"同意\" }",
    ]),
  )
  for id in ["root", "t", "b", "s", "c"] {
    assert_eq(m2n_find(boxes, id).prog, 0)
  }
}
