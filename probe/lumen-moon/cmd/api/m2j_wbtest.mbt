///|
/// M2-J `Button.enabled`（API 层）。规格卡：docs/规格卡-M2-J-enabled.md
/// 要钉的事实：禁用这件事必须穿过语言边界后仍然成立——
/// 「库侧拦了但导出层漏了 `blocked`」等于宿主看不见这次拦截。

///|
/// A21 父容器可点 + 子按钮禁用：点子按钮 → `blocked=true`、父的动作**不许执行**。
/// 这是 §1 第四条事实的反向断言（现在 handler 会冒到 `card` 并真的执行）。
test "A21 禁用子按钮不触发父的 on_tap" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Card { id: \"card\", parent_id: \"root\", on_tap: \"hide:tip\" }",
    "Button { id: \"del\", parent_id: \"card\", label: \"删除\", enabled: false, variant: Danger }",
    "Text { id: \"tip\", parent_id: \"root\", text: \"父的提示\" }",
  ].join("\n")
  let g = lumen_render(src)
  // M2-M：Box.en 由 state 覆盖 → 必须先看 render 回包里的 state，再原样递回。
  // 这也顺手钉了「声明 enabled:false 真被折进 disabled 段」这条链（A29 会专门测）。
  assert_eq(count_of(g, "\"state\":\"disabled=del\""), 1)
  let (x, y) = center_of(src, "del")
  let d = lumen_dispatch(src, "disabled=del", x, y)
  assert_eq(count_of(d, "\"blocked\":true"), 1)
  assert_eq(count_of(d, "\"handled\":false"), 1)
  assert_eq(count_of(d, "\"handler\":\"\""), 1)
  // 父的动作一个字符都不许落地
  assert_eq(count_of(d, "\"state\":\"disabled=del\""), 1)
  assert_eq(count_of(d, "hidden=tip"), 0)
  // 点中的仍然是那个禁用按钮本身，宿主能据此显示「不可用」提示。
  // 注意：不能直接数 `"id":"del"`——它在 dispatch 的回包和盒表里各出现一次（2 != 1 红过）。
  // 带上 `hit` 前缀才是「这次点击点中了谁」（E55：判 id 必须带上下文，这是第四次踩）。
  assert_eq(count_of(d, "\"hit\":true,\"id\":\"del\""), 1)
  // 渲染回来的盒表里它自己是 en:false（绘制层要灰化）
  assert_eq(count_of(g, "\"en\":false"), 1)
}

///|
/// A22 不写 `enabled` 的按钮照旧可用，且 `blocked` 明确为 false。
/// 没有这一条，「把 blocked 恒 true」也能让 A21 绿。
test "A22 不写 enabled 的按钮照旧可用" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Button { id: \"ok\", parent_id: \"root\", label: \"确认\", on_tap: \"hide:tip\" }",
    "Text { id: \"tip\", parent_id: \"root\", text: \"提示\" }",
  ].join("\n")
  let (x, y) = center_of(src, "ok")
  let d = lumen_dispatch(src, "", x, y)
  assert_eq(count_of(d, "\"blocked\":false"), 1)
  assert_eq(count_of(d, "\"handled\":true"), 1)
  assert_eq(count_of(d, "hidden=tip"), 1)
  assert_eq(count_of(d, "\"en\":false"), 0)
}
