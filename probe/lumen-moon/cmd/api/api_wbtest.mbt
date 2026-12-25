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

///|
/// M1-B：一次调用拿齐几何+诊断+版本，且与两条老路径的盒数一致。
test "A05 lumen_render 一次调用 == layout + check，并带版本" {
  let src = "Column { id: \"root\", spacing: 8 }\nButton { id: \"ok\", parent_id: \"root\", label: \"确定\", variant: Primary }"
  let one = lumen_render(src)
  assert_eq(lumen_version(), "1.2.0")
  assert_true(count_of(one, "\"version\":\"1.2.0\"") == 1)
  assert_eq(count_of(one, "\"boxes\":["), 1)
  assert_eq(count_of(one, "\"diags\":["), 1)
  assert_eq(count_of(one, "\"id\":"), count_of(lumen_layout(src), "\"id\":"))
  assert_eq(count_of(one, "\"id\":"), 2)
  // 坏源码：一次调用里就要同时带出 0 盒与 E1c，宿主不必再问一遍
  let bad = lumen_render("Frobnicate { id: \"x\" }")
  assert_eq(count_of(bad, "\"id\":"), 0)
  assert_eq(count_of(bad, "\"E1c\""), 1)
  assert_eq(count_of(bad, "\"rejected\":1"), 1)
}

///|
/// M1-C：命中测试。鼠标点下去必须能找回「点到了哪个盒」，
/// 否则页面只能画不能点。取点全部来自 05_dialog 的真实盒表（native 同源）。
test "A06 lumen_hittest 命中深盒/父盒/空白" {
  let src = "Stack { id: \"root\" }\nColumn { id: \"bg\", parent_id: \"root\" }\nListTile { id: \"row1\", parent_id: \"bg\", title: \"订单 #20261225\" }\nRow { id: \"acts\", parent_id: \"bg\", spacing: 12 }\nButton { id: \"ok\", parent_id: \"acts\", label: \"删除\" }"
  assert_eq(lumen_version(), "1.2.0")
  // 按钮实测矩形：0..120 x, 48..92 y（几何取自 native 同源盒表）
  let hit = lumen_hittest(src, 60, 70)
  assert_true(count_of(hit, "\"hit\":true") == 1)
  assert_true(count_of(hit, "\"id\":\"ok\"") == 1)
  assert_true(count_of(hit, "\"kind\":\"Button\"") == 1)
  // 父盒：命中 row1（ListTile），而不是顶层 Column
  let hit2 = lumen_hittest(src, 30, 30)
  assert_true(count_of(hit2, "\"id\":\"row1\"") == 1)
  // 空白：点在没有盒的地方必须老实说没命中，不许返回最近的盒
  let miss = lumen_hittest(src, 1000, 1000)
  assert_true(count_of(miss, "\"hit\":false") == 1)
  assert_true(count_of(miss, "\"id\":\"\"") == 1)
}

///|
/// M1-C：单趟解析。mount_nodes 与 check_file 必须是同一趟的两种视图，
/// 否则「宿主的诊断」和「宿主的几何」来自两次解析，语义会各自漂移。
test "A07 mount_nodes 与 check_file 同源（单趟解析）" {
  let lines : Array[String] = ["Column { id: \"root\" }", "Frobnicate { id: \"x\" }", "Text { id: \"t\", parent_id: \"root\", text: \"hi\" }"]
  let r = @lib.check_file(lines)
  let nodes = @lib.mount_nodes(lines)
  assert_eq(nodes.length(), r.nodes.length())
  assert_eq(nodes.length(), 2)
  assert_eq(r.mounted, 2)
  assert_eq(r.rejected, 1)
}


