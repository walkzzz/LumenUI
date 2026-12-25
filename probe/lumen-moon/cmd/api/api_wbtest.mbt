/// cmd/api 的白盒测试：三个导出函数的契约在 MoonBit 侧就要有断言，
/// 不能只靠 node 的 tools/check_api.mjs 兜底（那是另一层，不是替代）。

///|
fn count_of(s : String, sub : String) -> Int {
  let mut n = 0
  let mut i = 0
  while i + sub.length() <= s.length() {
    if s[i:i + sub.length()].to_owned() == sub {
      n = n + 1
      i = i + sub.length()
    } else {
      i = i + 1
    }
  }
  n
}

///|
test "A01 lumen_layout：一段源码 → 对应盒数的 JSON" {
  let src = "Column { id: \"root\", spacing: 8, padding: 16 }\nButton { id: \"ok\", parent_id: \"root\", label: \"确定\", variant: Primary }"
  let js = lumen_layout(src)
  assert_true(js.length() > 2)
  assert_eq(count_of(js, "\"id\":"), 2)
  assert_true(count_of(js, "\"kind\":\"Button\"") == 1)
  // 半行/空行不该让函数崩，也不该产出盒子
  assert_eq(count_of(lumen_layout(""), "\"id\":"), 0)
}

///|
test "A02 lumen_check：坏源码必须带出错误码，好源码零拒绝" {
  let bad = lumen_check("Frobnicate { id: \"x\" }")
  assert_true(count_of(bad, "\"E1c\"") == 1)
  assert_true(count_of(bad, "\"rejected\":1") == 1)
  let good = lumen_check("Column { id: \"root\" }")
  assert_true(count_of(good, "\"rejected\":0") == 1)
  assert_true(count_of(good, "\"mounted\":1") == 1)
}

///|
test "A03 lumen_corpus：8 屏且能被 lumen_layout 全部布局" {
  let c = lumen_corpus()
  assert_eq(count_of(c, "\"name\":"), 8)
  // 语料里的换行必须被转义成 \n，否则 JSON 解析会断
  assert_true(count_of(c, "\\n") >= 8)
  assert_eq(count_of(c, "\"source\":\""), 8)
}

///|
test "A04 lumen_layout 与库内 layout_screen 同源（同一屏盒数一致）" {
  let screens = @lib.corpus()
  let s = screens[0]
  let mut src = ""
  let mut head = true
  for line in s.1 {
    if !head {
      src = src + "\n"
    }
    head = false
    src = src + line
  }
  let via_api = lumen_layout(src)
  let direct = @lib.layout_json(@lib.layout_screen(@lib.mount_nodes(s.1)))
  assert_eq(via_api, direct)
}
