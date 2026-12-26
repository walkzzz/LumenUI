///|
/// M2-V 语义色板与「未知名不再静默」。规格卡：docs/规格卡-M2-V-palette.md
///
/// 要钉的事实：① 色板是**一份**，解析与校验都读它；② `Named("primary")` 真出色；
/// ③ `Named("nope")` **被闸门拒**（不再静默等价于没写）。

///|
fn m2v_src(extra : String) -> Array[String] {
  [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Text { id: \"t\", parent_id: \"root\", text: \"示例\", size: 16" + extra + " }",
  ]
}

///|
fn m2v_ink(extra : String) -> String {
  for b in layout_screen(check_file(m2v_src(extra)).nodes) {
    if b.id == "t" {
      return b.ink
    }
  }
  abort("m2v_ink 找不到 t")
}

///|
fn m2v_diags(extra : String) -> Array[Diag] {
  check_file(m2v_src(extra)).diags
}

///|
/// A106 `Named("primary")` 必须出具体色（起点：静默空串 → 真断言红）。
test "A106 primary 出色" {
  assert_eq(m2v_ink(", color: Named(\"primary\")"), "#2563eb")
}

///|
/// A107 色板 12 个名字全部可解析、且都是 #rrggbb。
test "A107 色板完整" {
  let names = palette()
  assert_eq(names.length(), 12)
  for pair in names {
    let ink = m2v_ink(", color: Named(\"" + pair.0 + "\")")
    assert_eq(ink.length(), 7)
    assert_true(str_starts(ink, "#"))
  }
}

///|
/// A108 未知名**被拒**（改前：通过且静默）。
test "A108 未知名被拒" {
  let d = m2v_diags(", color: Named(\"nope\")")
  assert_true(d.length() > 0)
  let mut hit = false
  for s in d {
    if s.msg.contains("色板") && s.msg.contains("nope") {
      hit = true
    }
  }
  assert_true(hit)
}

///|
/// A109 `Named` 无引号被拒。
test "A109 Named 无引号被拒" {
  assert_true(m2v_diags(", color: Named").length() > 0)
}

///|
/// A110 盒里只有 #rrggbb，不出现声明名（E87 不变）。
test "A110 盒里无声明名" {
  let js = layout_json(layout_screen(check_file(m2v_src(", color: Named(\"error\")")).nodes), )
  assert_true(js.contains("#dc2626"))
  assert_true(not(js.contains("Named")))
}

///|
/// A111 函数级仍不猜：未知名字拿到空串（声明级已不可达，函数级是兜底）。
test "A111 函数级不猜" {
  assert_eq(ink_of_raw("Named(\"nope\")"), "")
  assert_eq(ink_of_raw("Named"), "")
}

///|
/// A113 `Named()` 空名字被拒。
/// 这条是 **E92 的活教材**：首轮覆盖率报 `check.mbt:194`（这一行的诊断）未覆盖，
/// 因为空名字只在 `check_api` 的 30e 里测过，而覆盖率只统计 `moon test`。
/// 缺口出现了，动作是**补用例**，不是把那行诊断删掉——删掉它就变成「写了空名字也没反馈」，
/// 与 M2-S 犯的是同一类错，只是更隐蔽。
test "A113 Named() 空名被拒" {
  let d = m2v_diags(", color: Named()")
  assert_true(d.length() > 0)
  let mut hit = false
  for s in d {
    if s.msg.contains("缺名字") {
      hit = true
    }
  }
  assert_true(hit)
}

///|
/// A112 反向：语料里所有 `Named(...)` 都不许被误伤。
test "A112 语料不误伤" {
  let all = corpus()
  assert_true(all.length() >= 11)
  for pair in all {
    assert_eq(check_file(pair.1).diags.length(), 0)
  }
}
