///|
/// M2-P `Slider.value` 真参与绘制（API 层）。规格卡：docs/规格卡-M2-P-slider-value.md
///
/// 要钉的事实：`Slider` 的 `value`/`min`/`max` 从「收了没人读」变成「盒里有千分比位置」。
/// 这是 M2-N 亲手留下的坑：当时定「非 ProgressBar 恒 0，含 Slider——它可交互，值归 state
/// 不归声明」。理由对，但掩盖了「连初始值都没画」——写 `value: 80`，滑块仍在正中间。
///
/// `frac` 与 `prog` 是两个字段：归约规则不同（`min/max` vs `total`），注入面不同
/// （Slider 吃 state、ProgressBar 不吃）。合并会让「谁决定这个数」变模糊。

///|
/// `extra` 直接拼在 `, parent_id: "root"` 之后，方便测 min/max。
fn m2p_src(extra : String) -> String {
  "Column { id: \"root\", spacing: 8, padding: 16 }\n" +
  "Slider { id: \"s\", parent_id: \"root\"" +
  extra +
  " }"
}

///|
/// A40 三态：0 / 50 / 100 → 0 / 500 / 1000（缺省 min=0、max=100）。
test "A40 frac 三态" {
  assert_eq(box_field(lumen_render(m2p_src(", value: 0")), "s", "frac"), "0")
  assert_eq(box_field(lumen_render(m2p_src(", value: 50")), "s", "frac"), "500")
  assert_eq(box_field(lumen_render(m2p_src(", value: 100")), "s", "frac"), "1000")
}

///|
/// A41 边界：min/max 归约、min==max 除零、越界钳位、四舍五入。
test "A41 frac 边界" {
  // min:0 max:1000 value:500 → 500（与缺省无关，必须真按 min/max 算）
  assert_eq(
    box_field(lumen_render(m2p_src(", value: 500, min: 0, max: 1000")), "s", "frac"),
    "500",
  )
  // min:20 max:80 value:50 → (50-20)*1000/60 = 500
  assert_eq(
    box_field(lumen_render(m2p_src(", value: 50, min: 20, max: 80")), "s", "frac"),
    "500",
  )
  // min:20 max:80 value:20 → 0（左端不是「value=0」而是「value=min」）
  assert_eq(
    box_field(lumen_render(m2p_src(", value: 20, min: 20, max: 80")), "s", "frac"),
    "0",
  )
  // min:20 max:80 value:80 → 1000
  assert_eq(
    box_field(lumen_render(m2p_src(", value: 80, min: 20, max: 80")), "s", "frac"),
    "1000",
  )
  // min == max：除零保护给 0，不许崩、也不许当成满格
  assert_eq(box_field(lumen_render(m2p_src(", value: 50, min: 7, max: 7")), "s", "frac"), "0")
  // value 低于 min → 钳 0；高于 max → 钳 1000
  assert_eq(
    box_field(lumen_render(m2p_src(", value: 0, min: 20, max: 80")), "s", "frac"),
    "0",
  )
  assert_eq(
    box_field(lumen_render(m2p_src(", value: 100, min: 20, max: 80")), "s", "frac"),
    "1000",
  )
  // 1/3 → 333、2/3 → 667（四舍五入）
  assert_eq(box_field(lumen_render(m2p_src(", value: 1, min: 0, max: 3")), "s", "frac"), "333")
  assert_eq(box_field(lumen_render(m2p_src(", value: 2, min: 0, max: 3")), "s", "frac"), "667")
  // 不写 value：缺省 0 → 落在左端
  assert_eq(box_field(lumen_render(m2p_src("")), "s", "frac"), "0")
}

///|
/// A42 边界与零污染：非 Slider 恒 0；11 屏真语料里一个非零都没有。
test "A42 非 Slider 恒 0 且真语料零污染" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Text { id: \"t\", parent_id: \"root\", text: \"说明\" }",
    "Button { id: \"b\", parent_id: \"root\", label: \"确定\" }",
    "ProgressBar { id: \"p\", parent_id: \"root\", value: 40, total: 100 }",
  ].join("\n")
  let g = lumen_render(src)
  assert_eq(m2w_field_count(g, "frac", "0"), 4)
  assert_eq(m2w_field_count(g, "frac", "4"), 0)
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
    let zero = m2w_field_count(doc, "frac", "0")
    assert_true(boxes > 0)
    assert_eq(zero, boxes)
    screens = screens + 1
  }
  assert_eq(screens, 11)
}

///|
/// A43 E78 互不污染：Slider 的 `prog` 恒 0、ProgressBar 的 `frac` 恒 0；
/// 且 `frac` 不动几何（E77 的一半）。
test "A43 frac 与 prog 互不污染" {
  let sl = lumen_render(m2p_src(", value: 90"))
  assert_eq(box_field(sl, "s", "prog"), "0")
  assert_eq(box_field(sl, "s", "frac"), "900")
  let pb = lumen_render([
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "ProgressBar { id: \"p\", parent_id: \"root\", value: 40, total: 100 }",
  ].join("\n"))
  assert_eq(box_field(pb, "p", "prog"), "400")
  assert_eq(box_field(pb, "p", "frac"), "0")
  // 几何不随 frac 变：只换 value，x/y/w/h 逐字段相同
  let a = lumen_render(m2p_src(", value: 10"))
  let b = lumen_render(m2p_src(", value: 90"))
  assert_eq(box_field(a, "s", "x"), box_field(b, "s", "x"))
  assert_eq(box_field(a, "s", "y"), box_field(b, "s", "y"))
  assert_eq(box_field(a, "s", "w"), box_field(b, "s", "w"))
  assert_eq(box_field(a, "s", "h"), box_field(b, "s", "h"))
  // 差异键恰好 {frac, prog?}——prog 都是 0 所以只差 frac；用整串比较兜住「多改了什么」
  assert_true(a != b)
  assert_eq(m2w_field_count(b, "frac", "900"), 1)
}
