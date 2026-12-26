///|
/// M2-F 显隐语义。规格卡：docs/规格卡-M2-F-显隐语义.md
/// 两条要钉的事实：`show` 目标不存在 → handled=false；`show` 被祖先挡住 → 连带清祖先（对称于 hide 连带子树）。

///|
fn m2f_nodes() -> Array[Node] {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, width: Pct(100) }",
    "Card { id: \"card\", parent_id: \"root\", height: 80 }",
    "Text { id: \"title\", parent_id: \"card\", text: \"标题\" }",
    "Text { id: \"body\", parent_id: \"card\", text: \"正文\" }",
    "Text { id: \"other\", parent_id: \"root\", text: \"别的\" }",
  ]
  check_file(src).nodes
}

///|
fn m2f_state(hidden : Array[String]) -> UiState {
  { hidden, selected: [], scroll: [], value: [], checked: [], disabled: [], unknown: [],
    drag: [] }
}

///|
/// S14 `show` 的两条语义：目标不存在不许装成功；目标被祖先挡住时要把挡路的祖先清掉。
test "S14 show：不存在算失败，被祖先挡住要连带显示" {
  let nodes = m2f_nodes()
  // 1) 目标不存在 → 失败且状态一字不动
  let st0 = m2f_state(["card"])
  let (ok1, st1) = apply_action(nodes, "show:nowhere", st0)
  assert_false(ok1)
  assert_eq(encode_state(st1), "hidden=card")
  // 2) 目标被祖先挡住 → 成功，且 hidden 里不再有 card
  let (ok2, st2) = apply_action(nodes, "show:body", st0)
  assert_true(ok2)
  assert_eq(encode_state(st2), "")
}

///|
/// S15 连带只清挡路的祖先：别的 hidden 条目不许被顺手清掉（否则就是「清空 hidden」而不是「显示它」）。
test "S15 show 连带祖先但不越界" {
  let nodes = m2f_nodes()
  let st = m2f_state(["card", "other"])
  let (ok, out) = apply_action(nodes, "show:body", st)
  assert_true(ok)
  // other 自己仍被藏（它的祖先 root 没被藏，所以它确实是「明确隐藏」的）
  assert_eq(encode_state(out), "hidden=other")
  // 幂等：已经可见的再 show 一次，state 不变
  let (ok2, out2) = apply_action(nodes, "show:body", out)
  assert_true(ok2)
  assert_eq(encode_state(out2), "hidden=other")
}
