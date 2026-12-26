///|
/// M2-M `on_change` 执行 + `enabled` 变成状态（API 层）。规格卡：docs/规格卡-M2-M-onchange-enabled.md
///
/// 要钉的事实：`disabled` 是**穿过语言边界仍然是状态**的东西——
/// 宿主拿到 render 回包里的 state 原样递回，禁用与 on_change 副作用都还在；
/// 不递回则两者都失效（A31 把这件事显式断言下来，不许它成为没人知道的坑）。

///|
/// A29 `render` 首帧 state 折进 `enabled:false`：声明只是初值，state 才是真相。
/// 同时钉段序：`disabled` 排在 `checked` 之类「id 集合」段之后、`scroll/value` 之前。
test "A29 首帧 state 折进 enabled:false" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Checkbox { id: \"agree\", parent_id: \"root\", label: \"同意\", checked: true }",
    "Button { id: \"submit\", parent_id: \"root\", label: \"提交\", enabled: false }",
    "Button { id: \"cancel\", parent_id: \"root\", label: \"取消\" }",
  ].join("\n")
  let g = lumen_render(src)
  // 声明被折进 state：两个开着的段 + 一个禁用段，顺序 checked → disabled
  assert_eq(count_of(g, "\"state\":\"checked=agree;disabled=submit\""), 1)
  // 盒表里它自己是 en:false（绘制层要灰化）；**en 对每个盒都存在**，
  // 所以 en:true 的计数是 root + agree + cancel = 3（不是「按钮数 - 1」，这里踩过一次）
  assert_eq(count_of(g, "\"en\":false"), 1)
  assert_eq(count_of(g, "\"en\":true"), 3)
}

///|
/// A30 点 Checkbox 的 `on_change` 跨边界生效：勾一下就把别的按钮打开。
/// 这是本段唯一的「业务价值」断言——前面所有段都没有「一个控件改另一个控件」的能力。
test "A30 on_change 跨边界打开按钮" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Checkbox { id: \"agree\", parent_id: \"root\", label: \"我同意\", on_change: \"enable:submit\" }",
    "Button { id: \"submit\", parent_id: \"root\", label: \"提交\", enabled: false }",
  ].join("\n")
  let g = lumen_render(src)
  // 初始：提交是禁用的
  assert_eq(count_of(g, "\"state\":\"disabled=submit\""), 1)
  let st0 = "disabled=submit"
  let (x, y) = center_of(src, "agree")
  let d = lumen_dispatch(src, st0, x, y)
  // 翻转 + 副作用都落地：checked=agree 与 disabled 清空
  assert_eq(count_of(d, "\"state\":\"checked=agree\""), 1)
  assert_eq(count_of(d, "\"handled\":true"), 1)
  // 回包盒表里提交按钮已可用
  // en 对每个盒都存在：root + agree + submit = 3 个 true，没有 false
  assert_eq(count_of(d, "\"en\":false"), 0)
  assert_eq(count_of(d, "\"en\":true"), 3)
}

///|
/// A31 **危险的默认**：宿主不把 state 递回来，`enabled:false` 就失效。
///
/// 这条不是「证明有 bug」，而是把契约要求钉死在门禁里：
/// `en` 的真相在 state，空 state = 没人被禁用 = 全可用。
/// 两条对照只差 state 一个变量（E55：控制变量）。
test "A31 不递回 state 时禁用失效" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Button { id: \"del\", parent_id: \"root\", label: \"删除\", enabled: false, on_tap: \"hide:tip\" }",
    "Text { id: \"tip\", parent_id: \"root\", text: \"提示\" }",
  ].join("\n")
  let (x, y) = center_of(src, "del")
  // ① 照契约递回 state → 拦住
  let with_state = lumen_dispatch(src, "disabled=del", x, y)
  assert_eq(count_of(with_state, "\"blocked\":true"), 1)
  assert_eq(count_of(with_state, "\"handled\":false"), 1)
  // ② 不递回（空 state）→ 拦不住，动作真的执行了
  let no_state = lumen_dispatch(src, "", x, y)
  assert_eq(count_of(no_state, "\"blocked\":false"), 1)
  assert_eq(count_of(no_state, "\"handled\":true"), 1)
  assert_eq(count_of(no_state, "\"state\":\"hidden=tip\""), 1)
}

///|
/// A32 点禁用按钮仍 `blocked=true`、`state` 一字不动（M2-J 不回归）。
/// 与 A21 的区别：这里用的是**开关**的同款链路，且显式断言回包 state 原样。
test "A32 点禁用按钮 blocked 且 state 不动" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Button { id: \"del\", parent_id: \"root\", label: \"删除\", enabled: false, on_tap: \"hide:tip\" }",
    "Text { id: \"tip\", parent_id: \"root\", text: \"提示\" }",
  ].join("\n")
  let st0 = "disabled=del"
  let (x, y) = center_of(src, "del")
  let d = lumen_dispatch(src, st0, x, y)
  assert_eq(count_of(d, "\"hit\":true,\"id\":\"del\""), 1)
  assert_eq(count_of(d, "\"blocked\":true"), 1)
  assert_eq(count_of(d, "\"handled\":false"), 1)
  assert_eq(count_of(d, "\"handler\":\"\""), 1)
  assert_eq(count_of(d, "\"action\":\"\""), 1)
  // state 原样回来：`hide:tip` 一个字符都没落地
  assert_eq(count_of(d, "\"state\":\"disabled=del\""), 1)
  assert_eq(count_of(d, "hidden=tip"), 0)
}
