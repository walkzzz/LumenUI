///|
/// M2-I `selected` 分组（API 层）。规格卡：docs/规格卡-M2-I-selected分组.md
/// 一条要钉的事实：`selected` 的两个入口跨语言边界也必须给同一个答案——
/// 声明侧同父只容一个（后出现的整行被拒），而动作侧 `select:` 本来就是同父互斥。

///|
/// A19 撞车语料经 `lumen_render` 出来：`rejected=1`、`E-SELGROUP` 出现在 `diags` 里、
/// state 只带先写的那个 id。这一条守的是「库侧改好了但导出层不漏」。
test "A19 同父撞车在 API 层同样被拒" {
  let src = [
    "Column { id: \"root\", spacing: 0 }",
    "Row { id: \"tabs\", parent_id: \"root\" }",
    "Button { id: \"a\", parent_id: \"tabs\", label: \"A\", selected: true, on_tap: \"select:a\" }",
    "Button { id: \"b\", parent_id: \"tabs\", label: \"B\", selected: true, on_tap: \"select:b\" }",
  ].join("\n")
  let g = lumen_render(src)
  assert_eq(count_of(g, "\"rejected\":1"), 1)
  assert_eq(count_of(g, "E-SELGROUP"), 1)
  assert_eq(count_of(g, "\"state\":\"selected=a\""), 1)
  // 被拒的那一行不进盒表：b 没有任何 box
  assert_eq(count_of(g, "\"id\":\"b\""), 0)
}

///|
/// A20 声明侧与动作侧同答案：同一屏，把 `selected: true` 换成点一下的 `select:b`，
/// 两者收敛到的 state 必须都是只留一个——若有一侧不同源，这条立刻红。
test "A20 声明侧与动作侧收敛到同一个 state" {
  let src = [
    "Column { id: \"root\", spacing: 0 }",
    "Row { id: \"tabs\", parent_id: \"root\" }",
    "Button { id: \"a\", parent_id: \"tabs\", label: \"A\", on_tap: \"select:a\" }",
    "Button { id: \"b\", parent_id: \"tabs\", label: \"B\", on_tap: \"select:b\" }",
  ].join("\n")
  let g = lumen_render(src)
  assert_eq(count_of(g, "\"state\":\"\""), 1)
  // 点 b（坐标按无状态布局取中心，与 A14 同一套辅助）
  let (bx, by) = center_of(src, "b")
  let d = lumen_dispatch(src, "", bx, by)
  assert_eq(count_of(d, "\"state\":\"selected=b\""), 1)
}
