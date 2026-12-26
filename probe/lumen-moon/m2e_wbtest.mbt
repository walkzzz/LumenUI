///|
/// M2-E 密码掩码。规格卡：docs/规格卡-M2-E-密码掩码.md
/// 口径三条：按码点、先截断后掩码、空值不掩码（仍显示灰占位符）。

///|
fn m2e_login() -> Array[String] {
  let mut s : Array[String] = []
  for it in corpus() {
    if it.0 == "01_login" {
      s = it.1
    }
  }
  s
}

///|
fn m2e_box(boxes : Array[Box], id : String) -> Box raise {
  let out : Array[Box] = []
  for b in boxes {
    if b.id == id {
      out.push(b)
    }
  }
  assert_true(out.length() == 1)
  out[0]
}

///|
/// S12 首屏密码框：`pwd` 声明了 secure，空值时仍显示占位符（不画点），`phone` 不受影响。
test "S12 首屏 pwd 是 secure 且空值不掩码" {
  let nodes = check_file(m2e_login()).nodes
  assert_eq(str_field(node_of(nodes, "pwd").fields, "secure"), "true")
  assert_eq(str_field(node_of(nodes, "phone").fields, "secure"), "")
  let boxes = layout_screen(nodes)
  let pwd = m2e_box(boxes, "pwd")
  assert_true(pwd.sec)
  assert_true(pwd.ph)
  assert_eq(pwd.label, "密码（至少 8 位）")
  assert_false(m2e_box(boxes, "phone").sec)
}

///|
/// S13 掩码按码点、先截断后掩码：emoji 4 码点 → 4 个点；max_chars 10 装 13 码点 → 10 个点。
test "S13 掩码按码点且先截断" {
  let src : Array[String] = [
    "Column { id: \"root\" }",
    "TextField { id: \"a\", parent_id: \"root\", secure: true, max_chars: 11 }",
    "TextField { id: \"b\", parent_id: \"root\", secure: true, max_chars: 10 }",
  ]
  let nodes = check_file(src).nodes
  let four = layout_screen(with_values(nodes, [("a", "🔐🔒🔑🗝")]))
  assert_eq(m2e_box(four, "a").label, "••••")
  assert_false(m2e_box(four, "a").ph)
  let long = layout_screen(with_values(nodes, [("b", "abcde~;中文字:多")]))
  assert_eq(m2e_box(long, "b").label, "••••••••••")
}
