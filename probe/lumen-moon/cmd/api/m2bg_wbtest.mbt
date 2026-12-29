///|
/// M2-BG：方向键焦点导航（API 层，跨 JSON 边界）。判据见 docs/准出判据.md E132。
fn m2bg_api_src() -> String {
  [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Row { id: \"r1\", parent_id: \"root\", spacing: 12 }",
    "Button { id: \"a1\", parent_id: \"r1\", label: \"1\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Button { id: \"a2\", parent_id: \"r1\", label: \"2\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Button { id: \"a3\", parent_id: \"r1\", label: \"3\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Row { id: \"r2\", parent_id: \"root\", spacing: 12 }",
    "Button { id: \"b1\", parent_id: \"r2\", label: \"4\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Button { id: \"b2\", parent_id: \"r2\", label: \"5\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Button { id: \"b3\", parent_id: \"r2\", label: \"6\", width: Px(80), height: Px(40), on_tap: \"hide:hint\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ].join("\n")
}

///|
test "M2BG-1 方向键跨 JSON：右移/下移改焦点、state 归一、fo 唯一" {
  let src = m2bg_api_src()
  assert_eq(lumen_version(), API_VERSION)
  assert_eq(lumen_version(), "1.42.0")
  let t = lumen_key(src, "", "Tab")
  assert_true(count_of(t, "\"focus\":\"a1\"") == 1)
  let r = lumen_key(src, "focus=a1", "ArrowRight")
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"key\":\"ArrowRight\"") == 1)
  assert_true(count_of(r, "\"focus\":\"a2\"") == 1)
  assert_true(count_of(r, "\"state\":\"focus=a2\"") == 1)
  assert_eq(count_of(r, "\"fo\":true"), 1)
  assert_true(count_of(r, "\"id\":\"a2\",\"kind\":\"Button\"") == 1)
  let r2 = lumen_key(src, "focus=a2", "ArrowRight")
  assert_true(count_of(r2, "\"focus\":\"a3\"") == 1)
  let d = lumen_key(src, "focus=a2", "ArrowDown")
  assert_true(count_of(d, "\"focus\":\"b2\"") == 1)
  let u = lumen_key(src, "focus=b2", "ArrowUp")
  assert_true(count_of(u, "\"focus\":\"a2\"") == 1)
  let l = lumen_key(src, "focus=b3", "ArrowLeft")
  assert_true(count_of(l, "\"focus\":\"b2\"") == 1)
}

///|
test "M2BG-2 方向键边界：无焦点/无效焦点不接管、边界不环绕、不改几何" {
  let src = m2bg_api_src()
  let nf = lumen_key(src, "", "ArrowDown")
  assert_true(count_of(nf, "\"handled\":false") == 1)
  assert_true(count_of(nf, "\"focus\":\"\"") == 1)
  let inv = lumen_key(src, "focus=ghost", "ArrowRight")
  assert_true(count_of(inv, "\"handled\":false") == 1)
  assert_true(count_of(inv, "\"focus\":\"\"") == 1)
  assert_true(count_of(inv, "\"state\":\"\"") == 1)
  let edge = lumen_key(src, "focus=a3", "ArrowRight")
  assert_true(count_of(edge, "\"handled\":false") == 1)
  assert_true(count_of(edge, "\"focus\":\"a3\"") == 1)
  assert_true(count_of(edge, "\"state\":\"focus=a3\"") == 1)
  // 几何不改：带箭头的盒表与同 state 的 render 盒表剥 fo 后相同（用 boxes 数 + 唯一 fo 验证）
  assert_eq(count_of(edge, "\"fo\":true"), 1)
  assert_eq(count_of(edge, "\"id\":\"a1\""), 1)
  assert_eq(count_of(edge, "\"id\":\"b3\""), 1)
}

///|
test "M2BG-3 模态作用域内方向键不越界到背景；Escape/Tab 回归" {
  let src = [
    "Stack { id: \"root\", padding: 0 }",
    "Column { id: \"bg\", parent_id: \"root\", spacing: 8, padding: 16 }",
    "Button { id: \"bg1\", parent_id: \"bg\", label: \"背景一\", on_tap: \"hide:hint\" }",
    "Button { id: \"bg2\", parent_id: \"bg\", label: \"背景二\", on_tap: \"hide:hint\" }",
    "Text { id: \"hint\", parent_id: \"bg\", text: \"提示\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"确认\", closable: true, mask: true, on_close: \"hide:dlg\" }",
    "Row { id: \"acts\", parent_id: \"dlg\", spacing: 12 }",
    "Button { id: \"cancel\", parent_id: \"acts\", label: \"取消\", on_tap: \"hide:dlg\" }",
    "Button { id: \"ok\", parent_id: \"acts\", label: \"删除\", on_tap: \"hide:dlg\" }",
  ].join("\n")
  let r = lumen_key(src, "focus=cancel", "ArrowRight")
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"focus\":\"ok\"") == 1)
  // 左移：作用域内无候选 → handled=false（背景 bg1/bg2 在作用域外）
  let l = lumen_key(src, "focus=cancel", "ArrowLeft")
  assert_true(count_of(l, "\"handled\":false") == 1)
  assert_true(count_of(l, "\"focus\":\"cancel\"") == 1)
  // 旧入口回归：Tab 仍在作用域内（cancel→ok→dlg__close）、Escape 仍关模态
  let t = lumen_key(src, "", "Tab")
  assert_true(count_of(t, "\"focus\":\"cancel\"") == 1)
  let e = lumen_key(src, "focus=ok", "Escape")
  assert_true(count_of(e, "\"state\":\"hidden=dlg\"") == 1)
  assert_true(count_of(e, "\"focus\":\"\"") == 1)
}
