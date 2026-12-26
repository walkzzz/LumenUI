# -*- coding: utf-8 -*-
"""M2-T 第二批用例 A88–A97。"""
import io

ADD = r'''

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
/// A93 非 Image 恒哨兵：其它组件即使（非法地）写 fit/radius 也不带出来。
test "A93 非 Image 恒哨兵" {
  let b = m2t_box(
    m2t_boxes([
      "Column { id: \"root\", padding: 8 }",
      "ListTile { id: \"t\", parent_id: \"root\", title: \"主行\", fit: Contain, radius: 16 }",
    ]),
    "t",
  )
  assert_eq(b.fit, "")
  assert_eq(b.radius, -1)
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
'''

p = "probe/lumen-moon/m2t_wbtest.mbt"
s = io.open(p, encoding="utf-8").read()
if "A97" in s:
    print("已有")
else:
    io.open(p, "w", encoding="utf-8", newline="\n").write(s.rstrip("\n") + "\n" + ADD)
    print("已追加 A88–A97")
