///|
/// M2-I `selected` 的两个入口必须给同一个答案。规格卡：docs/规格卡-M2-I-selected分组.md
///
/// 要钉的事实：声明 `selected: true` 与动作 `select:` 是同一个概念的两个入口，
/// 必须同为「同父互斥」。此前声明侧完全不互斥：同父写两个，首帧两个都亮，
/// 点一下才自动收敛——所有交互用例都会绿，坏的只有首帧（与 D24 同型）。

///|
fn m2i_src(lines : Array[String]) -> CheckResult {
  check_file(lines)
}

///|
/// S20 同一父下只允许一个 `selected: true`：后出现的整行被拒 + 一条 E-SELGROUP。
/// 判据盯三件事：谁被拒、被拒的行号、diag 里有没有说清「谁先占了组」。
test "S20 同父两个 selected:true 后出现的被拒" {
  let r = m2i_src([
    "Column { id: \"root\", spacing: 0 }",
    "Row { id: \"tabs\", parent_id: \"root\" }",
    "Button { id: \"tab_first\", parent_id: \"tabs\", label: \"A\", selected: true }",
    "Button { id: \"tab_second\", parent_id: \"tabs\", label: \"B\", selected: true }",
  ])
  // 先写先赢：tab_first 留下、tab_second 被拒
  assert_eq(r.mounted, 3)
  assert_eq(r.rejected, 1)
  let ids : Array[String] = []
  for n in r.nodes {
    ids.push(n.id)
  }
  assert_true(in_list(ids, "tab_first"))
  assert_false(in_list(ids, "tab_second"))
  // 诊断必须指得出被拒的是谁、被谁挡住、哪一行。
  // 注意：这里不能用单字母 id 做子串断言——`"tabs"` 本身就含字母 a，
  // `msg.contains("a")` 恒真，MUT-3 曾因此存活（判据会骗人，第三次踩这个坑）。
  let mut has = false
  for d in r.diags {
    if d.code == "E-SELGROUP" {
      has = true
      assert_eq(d.line, 4)
      assert_true(d.msg.contains("tabs"))
      assert_true(d.msg.contains("tab_first"))
      assert_false(d.msg.contains("tab_second"))
    }
  }
  assert_true(has)
}

///|
/// S21 反向：不同父各一个不许误判，`selected: false` 不占组。
/// 这一条挡的是「为了收口而收过头」——跨组的选中本来就该各自独立。
test "S21 不同父不冲突且 selected:false 不占组" {
  let r = m2i_src([
    "Column { id: \"root\", spacing: 0 }",
    "Row { id: \"r1\", parent_id: \"root\" }",
    "Row { id: \"r2\", parent_id: \"root\" }",
    "Button { id: \"a\", parent_id: \"r1\", label: \"A\", selected: true }",
    "Button { id: \"b\", parent_id: \"r2\", label: \"B\", selected: true }",
    "Button { id: \"c\", parent_id: \"r1\", label: \"C\", selected: false }",
  ])
  assert_eq(r.rejected, 0)
  // root + r1 + r2 + a + b + c = 6 个（首版写 5，是我数错，不是实现错）
  assert_eq(r.mounted, 6)
  assert_eq(r.diags.length(), 0)
}

///|
/// S22 顶层不参与：`parent_id` 为空的多个节点即使都写 `selected: true` 也不判冲突。
/// 屏幕上没有「顶层选中组」这个概念；多个无父节点是另一类问题。
/// （首版给 `Row` 写了 `label`——Row 没有这个字段，被 E1a 拒掉才红的，是语料错。）
test "S22 顶层 selected:true 不判冲突" {
  let r = m2i_src([
    "Column { id: \"root\", spacing: 0 }",
    "Button { id: \"x\", parent_id: \"root\", label: \"X\", selected: true }",
    "Column { id: \"y\", selected: true }",
    "Column { id: \"z\", selected: true }",
  ])
  assert_eq(r.rejected, 0)
  assert_eq(r.mounted, 4)
}
