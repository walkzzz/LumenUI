///|
/// M2-T `Image.fit` 与 `Image.radius`。规格卡：docs/规格卡-M2-T-image-fit-radius.md
///
/// 要钉的事实：fit 与 radius **是盒表的事实**，而且**不许动几何**（它们只决定内容怎么填）。

///|
fn m2t_boxes(lines : Array[String]) -> Array[Box] {
  layout_screen(check_file(lines).nodes)
}

///|
fn m2t_box(boxes : Array[Box], id : String) -> Box {
  for b in boxes {
    if b.id == id {
      return b
    }
  }
  abort("m2t_box 找不到 " + id + "；盒数 " + boxes.length().to_string())
}

///|
fn m2t_src(extra : String) -> Array[String] {
  [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Image { id: \"i\", parent_id: \"root\", src: \"a.png\", width: Px(200), height: Px(120)" +
    extra +
    " }",
  ]
}

///|
fn m2t_doc(extra : String) -> String {
  layout_json(m2t_boxes(m2t_src(extra)), )
}

///|
/// A86 `fit` 必须进盒：写 `Contain` 的盒与不写的盒不可能逐字节相同。
/// 起点实测：两者逐字节相同（`rejected=0`，盒表无差异）——这是真断言红。
test "A86 fit 必须进盒" {
  let base = m2t_doc("")
  assert_true(base != m2t_doc(", fit: Contain"))
  assert_true(base != m2t_doc(", fit: Fill"))
}

///|
/// A87 `radius` 必须进盒：`16` 与不写必须可区分。
test "A87 radius 必须进盒" {
  assert_true(m2t_doc("") != m2t_doc(", radius: 16"))
  assert_true(m2t_doc(", radius: 0") != m2t_doc(", radius: 16"))
}


///|
/// A88 不写 = 哨兵：`fit=""`、`radius=-1`（绘制层据此回落「铺满 + 10px 圆角」）。
test "A88 没写就是哨兵值" {
  let b = m2t_box(m2t_boxes(m2t_src("")), "i")
  assert_eq(b.fit, "")
  assert_eq(b.radius, -1)
}

///|
/// A89 `radius: 0` 是**合法值**（直角），不是哨兵 —— E89 的核心：
/// 哨兵必须落在合法域之外，否则「没写」与「要直角」不可区分。
test "A89 radius 0 不是哨兵" {
  assert_eq(m2t_box(m2t_boxes(m2t_src(", radius: 0")), "i").radius, 0)
  assert_eq(m2t_box(m2t_boxes(m2t_src(", radius: 128")), "i").radius, 128)
}

///|
/// A90 声明枚举在库侧规范化成小写值。
test "A90 fit 规范化成小写" {
  assert_eq(m2t_box(m2t_boxes(m2t_src(", fit: Cover")), "i").fit, "cover")
  assert_eq(m2t_box(m2t_boxes(m2t_src(", fit: Contain")), "i").fit, "contain")
  assert_eq(m2t_box(m2t_boxes(m2t_src(", fit: Fill")), "i").fit, "fill")
}

///|
/// A91 绘制属性不改几何：8 种写法下 `w`/`h` 全等（E85 的分工另一面）。
test "A91 fit/radius 不改几何" {
  let base = m2t_box(m2t_boxes(m2t_src("")), "i")
  for extra in [
    ", fit: Cover", ", fit: Contain", ", fit: Fill", ", radius: 0", ", radius: 64",
    ", fit: Contain, radius: 16",
  ] {
    let b = m2t_box(m2t_boxes(m2t_src(extra)), "i")
    assert_eq(b.w, base.w)
    assert_eq(b.h, base.h)
  }
}

///|
/// A92 盒 JSON 键序 `src→fit→radius→size`（同组件字段相邻，契约模板同序）。
test "A92 盒 JSON 键序 src→fit→radius" {
  let js = m2t_doc(", fit: Contain, radius: 16")
  assert_true(js.contains("\"src\":\"a.png\",\"fit\":\"contain\",\"radius\":16,\"size\":"))
}

///|
/// A94 盒里只出现规范化小写值，**不出现声明名**（绘制层不许持有 `Cover`/`Contain` 这类枚举）。
test "A94 盒里没有声明名" {
  let js = m2t_doc(", fit: Contain")
  assert_false(js.contains("Contain"))
  assert_true(js.contains("contain"))
}

///|
/// A95 `cover` 与 `fill` 在**盒里**可区分（声明事实不同），虽然纯占位块下画出来一样——
/// 这条把「盒里可辨、画面同档」这个边界钉住，避免后面有人拿像素断言去要求两者不同。
test "A95 cover 与 fill 盒里可区分" {
  assert_true(m2t_doc(", fit: Cover") != m2t_doc(", fit: Fill"))
  assert_eq(m2t_box(m2t_boxes(m2t_src(", fit: Cover")), "i").fit, "cover")
  assert_eq(m2t_box(m2t_boxes(m2t_src(", fit: Fill")), "i").fit, "fill")
}

///|
/// A96 `radius` 上界原样进盒：**钳位是绘制层的事**（`min(w,h)/2`），盒里保留声明值。
test "A96 radius 上界原样进盒" {
  let b = m2t_box(m2t_boxes(m2t_src(", radius: 128")), "i")
  assert_eq(b.radius, 128)
  assert_eq(b.w, 200)
}

///|
/// A97 两个字段可以同时写，互不吞掉（同一组件相邻字段的常见回归）。
test "A97 fit 与 radius 同时进盒" {
  let b = m2t_box(m2t_boxes(m2t_src(", fit: Contain, radius: 16")), "i")
  assert_eq(b.fit, "contain")
  assert_eq(b.radius, 16)
}
