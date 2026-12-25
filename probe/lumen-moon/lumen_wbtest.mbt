///|
/// 单元/契约测试（白盒）。Test List 见 docs/规格卡-M0-A-schema生成.md
/// 覆盖：E1c 未知组件 / N1 裸枚举与限定枚举 / E1a 多余字段 / E0 展开基 /
///       E1b 越界 / P1 首过率 / P4 坏行隔离 / E2 单一来源

///|
fn first_code(ds : Array[Diag]) -> String {
  if ds.length() == 0 {
    ""
  } else {
    ds[0].code
  }
}

///|
fn has_fatal(ds : Array[Diag]) -> Bool {
  let mut fatal = false
  for d in ds {
    if d.code == "E0" || d.code == "E1a" || d.code == "E1b" || d.code == "E1c" {
      fatal = true
    }
  }
  fatal
}

///|
test "T01 组件数 == 20" {
  assert_eq(gen_components().length(), 20)
}

///|
test "T02 每个组件都必须有 id 且为字符串" {
  for ty in gen_components() {
    let specs = match fields_of(ty) {
      Some(s) => s
      None => panic()
    }
    let id = match find_spec(specs, "id") {
      Some(s) => s
      None => panic()
    }
    assert_eq(id.k, KStr)
  }
}

///|
test "T03 容器集合必须落在组件集合内" {
  for c in gen_containers() {
    assert_true(gen_components().contains(c))
  }
}

///|
test "T04 未知组件返回 None（E1c）" {
  assert_true(fields_of("NotAComponent") is None)
  let (_, ds) = check_line("NotAComponent { id: \"x\" }", 1, [], [])
  assert_eq(first_code(ds), "E1c")
}

///|
test "T05 裸枚举可解析（N1）" {
  let (node, ds) = check_line("Image { id: \"a\", fit: Cover }", 1, [], [])
  assert_false(has_fatal(ds))
  assert_true(node is Some(_))
}

///|
test "T06 Text 上写 padding 必须被拒（E1a）" {
  let (_, ds) = check_line(
    "Text { id: \"t\", parent_id: \"root\", text: \"a\", padding: 8 }",
    1,
    ["root"],
    [],
  )
  assert_eq(first_code(ds), "E1a")
}

///|
test "T07 大写展开基必须被拒（E0）" {
  let (_, ds) = check_line("Column { id: \"c\", ..DEFAULT_COLUMN }", 1, [], [])
  assert_eq(first_code(ds), "E0")
}

///|
test "T08 size 越界必须被拒（E1b）" {
  let (_, ds) = check_line("Text { id: \"t\", text: \"a\", size: 999 }", 1, [], [])
  assert_eq(first_code(ds), "E1b")
}

///|
test "T09 63 行语料失败行 <= 3（P1 ≥ 95%）" {
  let files = corpus()
  let mut total = 0
  let mut bad = 0
  for it in files {
    total = total + it.1.length()
    let res = check_file(it.1)
    for d in res.diags {
      if d.code == "E0" || d.code == "E1a" || d.code == "E1b" || d.code == "E1c" {
        bad = bad + 1
      }
    }
    // 每屏至少要挂上 root 之后的第一个子节点
    assert_true(res.mounted > 0)
  }
  assert_eq(total, 63)
  assert_true(bad <= 3)
}

///|
test "T10 坏行隔离：mounted >= 9（P4）" {
  let res = check_file(isolation())
  assert_true(res.mounted >= 9)
  // 级联探测：坏行（第 10 行 size 越界）之后的合法行必须仍挂载
  assert_true(res.rejected <= 3)
}

///|
test "T11 限定枚举 Fit::Cover 也应通过（N1 归一化）" {
  let (_, ds) = check_line("Image { id: \"a\", fit: Fit::Cover }", 1, [], [])
  assert_false(has_fatal(ds))
}

///|
test "T12 20 组件字段总数 >= 220" {
  let mut n = 0
  for ty in gen_components() {
    match fields_of(ty) {
      Some(s) => n = n + s.length()
      None => panic()
    }
  }
  assert_true(n >= 220)
}

///|
test "T13 组件名不重复（E2）" {
  let comps = gen_components()
  let mut i = 0
  while i < comps.length() {
    let mut j = i + 1
    while j < comps.length() {
      assert_false(comps[i] == comps[j])
      j = j + 1
    }
    i = i + 1
  }
  assert_eq(comps.length(), 20)
}

///|
test "T14 大小写不匹配的组件名必须被拒（E1c）" {
  let (_, ds) = check_line("column { id: \"c\" }", 1, [], [])
  assert_true(has_fatal(ds))
}

///|
test "T15 非法裸枚举值必须被拒（E1b）" {
  let (_, ds) = check_line("Image { id: \"a\", fit: Zoom }", 1, [], [])
  assert_eq(first_code(ds), "E1b")
}

///|
test "T16 缺右括号必须被拒（E0）" {
  let (_, ds) = check_line("Column { id: \"c\", spacing: 8", 1, [], [])
  assert_eq(first_code(ds), "E0")
}

///|
test "T17 缺 id 必须被拒（E1a）" {
  let (_, ds) = check_line("Column { spacing: 8 }", 1, [], [])
  assert_eq(first_code(ds), "E1a")
}

///|
test "T18 空行与注释被跳过且不产生诊断（E0）" {
  let (n1, d1) = check_line("", 1, [], [])
  let (n2, d2) = check_line("# 这是注释", 2, [], [])
  assert_true(n1 is None)
  assert_true(n2 is None)
  assert_eq(d1.length(), 0)
  assert_eq(d2.length(), 0)
}

///|
test "T19 20 个组件都必须有可用字段表（E2）" {
  for ty in gen_components() {
    match fields_of(ty) {
      Some(specs) => assert_true(specs.length() >= 11)
      None => panic()
    }
  }
}

///|
test "T20 布尔字段写数字必须被拒（E1b）" {
  let (_, ds) = check_line("Column { id: \"c\", visible: 1 }", 1, [], [])
  assert_eq(first_code(ds), "E1b")
}

///|
test "T21 动画枚举必须为 25 项（E2）" {
  assert_eq(anims().length(), 25)
}

///|
test "T22 容器判定：Card 是容器、Text 不是（E2）" {
  assert_true(is_container("Card"))
  assert_false(is_container("Text"))
  assert_true(is_component("Card"))
}
