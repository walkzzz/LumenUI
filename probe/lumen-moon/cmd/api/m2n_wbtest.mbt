///|
/// M2-N `ProgressBar.value` 真参与绘制（API 层）。规格卡：docs/规格卡-M2-N-progressbar-value.md
///
/// 要钉的事实：`value` 声明从「收了没人读」变成「盒表里有千分比」。
/// 它是**声明值不是运行态**，所以不进 state 段，只进盒——这是本段最容易被
/// 顺手做错的地方（把 prog 塞进 state 会让宿主每次点击都要回填一个静态值）。
///
/// 千分比的口径：`(value * 1000 + total / 2) / total`，四舍五入。
/// 用千分而不是百分，是为了 `value:1, total:3` 能表达成 `333`，
/// 否则两侧各自舍入，绘制与盒表就不是同一个数了。

///|
/// `t < 0` 表示**不写** `total`（验证缺省 100）。
fn m2n_src(v : Int, t : Int) -> String {
  let tp = if t < 0 { "" } else { ", total: " + t.to_string() }
  "Column { id: \"root\", spacing: 8, padding: 16 }\n" +
  "ProgressBar { id: \"p\", parent_id: \"root\", value: " +
  v.to_string() +
  tp +
  " }"
}

///|
/// A33 三态：0 / 50 / 100 分别给 0 / 500 / 1000。
test "A33 prog 三态" {
  // 用 box_field 定位到 `p` 那个盒再取值：数 `"prog":0}` 的个数会被 root（Column）
  // 干扰——它对每个盒都存在，且 `p` 为 0 时两者撞成同一个尾巴切片（这里踩过一次）。
  assert_eq(box_field(lumen_render(m2n_src(0, 100)), "p", "prog"), "0")
  assert_eq(box_field(lumen_render(m2n_src(50, 100)), "p", "prog"), "500")
  assert_eq(box_field(lumen_render(m2n_src(100, 100)), "p", "prog"), "1000")
  // root 恒 0（非 ProgressBar），顺带钉住「不是只有 p 才有这个字段」
  assert_eq(box_field(lumen_render(m2n_src(50, 100)), "root", "prog"), "0")
}

///|
/// A34 边界：`total` 缺省 100、`total:0` 给 0、越界钳 1000、四舍五入到 333/667。
test "A34 prog 边界" {
  // 不写 total = 「value 就是百分比」
  assert_eq(box_field(lumen_render(m2n_src(60, -1)), "p", "prog"), "600")
  // 显式 total:0 = 没有内容，画空槽（不是除零崩、也不是当成 100）
  assert_eq(box_field(lumen_render(m2n_src(60, 0)), "p", "prog"), "0")
  // value > total → 钳到 1000，不许溢出成 2500
  assert_eq(box_field(lumen_render(m2n_src(100, 40)), "p", "prog"), "1000")
  // 1/3 → 333（(1000+1)/3 = 333）、2/3 → 667（(2000+1)/3 = 667）
  assert_eq(box_field(lumen_render(m2n_src(1, 3)), "p", "prog"), "333")
  assert_eq(box_field(lumen_render(m2n_src(2, 3)), "p", "prog"), "667")
}

///|
/// A35 非 `ProgressBar` 恒 0，且 11 屏真语料一个非零都没有（零污染）。
test "A35 非 ProgressBar 恒 0 且真语料零污染" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Text { id: \"t\", parent_id: \"root\", text: \"说明\" }",
    "Button { id: \"b\", parent_id: \"root\", label: \"确定\" }",
    "Slider { id: \"s\", parent_id: \"root\", min: 0, max: 100, value: 50 }",
  ].join("\n")
  let g = lumen_render(src)
  // 四个盒（root/t/b/s）全部 prog 0——含 Slider：它可交互，值归 state 不归声明
  // M2-P：判定改成前缀 `"prog":0,`——Slider 现在有 `frac`（这里 value:50 → 500），
  //       它的 `prog` 仍是 0，但盒尾不再是 `"prog":0}`。断言的是 prog，不该被新字段连带。
  assert_eq(count_of(g, "\"prog\":0,"), 4)
  assert_eq(count_of(g, "\"prog\":5"), 0)
  // 11 屏：每个屏的每个盒都是 prog 0（屏名从语料里取，不硬编码）
  let mut screens = 0
  for pair in @lib.corpus() {
    let mut src2 = ""
    let mut head = true
    for line in pair.1 {
      if !head {
        src2 = src2 + "\n"
      }
      head = false
      src2 = src2 + line
    }
    let doc = lumen_render(src2)
    let boxes = count_of(doc, "\"kind\":\"")
    let zero = count_of(doc, "\"prog\":0,")
    assert_true(boxes > 0)
    assert_eq(zero, boxes)
    screens = screens + 1
  }
  assert_eq(screens, 12)
}
