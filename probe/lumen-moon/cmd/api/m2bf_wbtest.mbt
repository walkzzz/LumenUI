///|
/// M2-BF：模态焦点圈 + Escape（API 层，跨 JSON 边界）。判据见 docs/准出判据.md E131。
fn m2bf_api_src() -> String {
  [
    "Stack { id: \"root\", padding: 0 }",
    "Column { id: \"bg\", parent_id: \"root\", spacing: 8, padding: 16 }",
    "Button { id: \"bg1\", parent_id: \"bg\", label: \"背景一\", on_tap: \"hide:hint\" }",
    "Button { id: \"bg2\", parent_id: \"bg\", label: \"背景二\", on_tap: \"hide:hint\" }",
    "Text { id: \"hint\", parent_id: \"bg\", text: \"提示\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"确认删除？\", closable: true, mask: true, on_close: \"hide:dlg\" }",
    "Row { id: \"acts\", parent_id: \"dlg\", spacing: 12, align: CenterRight }",
    "Button { id: \"cancel\", parent_id: \"acts\", label: \"取消\", on_tap: \"hide:dlg\" }",
    "Button { id: \"ok\", parent_id: \"acts\", label: \"删除\", variant: Danger, on_tap: \"hide:dlg\" }",
  ].join("\n")
}

///|
test "M2BF-1 模态焦点圈：Tab 只在 Dialog 子树环绕，背景按钮不可达" {
  let src = m2bf_api_src()
  assert_eq(lumen_version(), API_VERSION)
  assert_eq(lumen_version(), "1.40.0")
  let k1 = lumen_key(src, "", "Tab")
  assert_true(count_of(k1, "\"handled\":true") == 1)
  assert_true(count_of(k1, "\"focus\":\"cancel\"") == 1)
  assert_true(count_of(k1, "\"state\":\"focus=cancel\"") == 1)
  let k2 = lumen_key(src, "focus=cancel", "Tab")
  assert_true(count_of(k2, "\"focus\":\"ok\"") == 1)
  let k3 = lumen_key(src, "focus=ok", "Tab")
  assert_true(count_of(k3, "\"focus\":\"dlg__close\"") == 1)
  let k4 = lumen_key(src, "focus=dlg__close", "Tab")
  assert_true(count_of(k4, "\"focus\":\"cancel\"") == 1)
  // 背景按钮从不成为焦点
  assert_eq(count_of(k1 + k2 + k3 + k4, "\"focus\":\"bg1\""), 0)
  assert_eq(count_of(k1 + k2 + k3 + k4, "\"focus\":\"bg2\""), 0)
  // 作用域外焦点按无效清掉
  let kx = lumen_key(src, "focus=bg1", "Enter")
  assert_true(count_of(kx, "\"handled\":false") == 1)
  assert_true(count_of(kx, "\"focus\":\"\"") == 1)
  // 焦点环 fo 与焦点同源：focus=ok 的盒表里 ok 是唯一 fo=true
  assert_true(count_of(k2, "\"id\":\"ok\",\"kind\":\"Button\"") == 1)
  assert_eq(count_of(k2, "\"fo\":true"), 1)
  assert_true(count_of(k2, "\"barH\":0,\"fo\":true") == 1)
}

///|
test "M2BF-2 Escape：读 on_close 关闭 Dialog、状态/盒表/焦点正确" {
  let src = m2bf_api_src()
  let e = lumen_key(src, "focus=ok", "Escape")
  assert_true(count_of(e, "\"handled\":true") == 1)
  assert_true(count_of(e, "\"key\":\"Escape\"") == 1)
  assert_true(count_of(e, "\"focus\":\"\"") == 1)
  assert_true(count_of(e, "\"state\":\"hidden=dlg\"") == 1)
  // 关闭后 Dialog 子树与合成 Close 都不在盒表里
  assert_eq(count_of(e, "\"id\":\"dlg\""), 0)
  assert_eq(count_of(e, "\"id\":\"cancel\""), 0)
  assert_eq(count_of(e, "\"id\":\"ok\""), 0)
  assert_eq(count_of(e, "\"id\":\"dlg__close\""), 0)
  // 背景仍在、fo 全 false
  assert_true(count_of(e, "\"id\":\"bg1\"") == 1)
  assert_eq(count_of(e, "\"fo\":true"), 0)
  // 再按一次 Escape：没有模态 Dialog → handled=false
  let e2 = lumen_key(src, "hidden=dlg", "Escape")
  assert_true(count_of(e2, "\"handled\":false") == 1)
  assert_true(count_of(e2, "\"state\":\"hidden=dlg\"") == 1)
  // 无 on_close 的模态 Dialog：Escape handled=false 且不改焦点
  let no_close = [
    "Stack { id: \"root\" }",
    "Button { id: \"bg\", parent_id: \"root\", label: \"背景\", on_tap: \"hide:hint\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"只读\", mask: true }",
    "Button { id: \"inside\", parent_id: \"dlg\", label: \"里面\", on_tap: \"hide:hint\" }",
  ].join("\n")
  let ne = lumen_key(no_close, "focus=inside", "Escape")
  assert_true(count_of(ne, "\"handled\":false") == 1)
  assert_true(count_of(ne, "\"focus\":\"inside\"") == 1)
  assert_true(count_of(ne, "\"state\":\"focus=inside\"") == 1)
  // 作用域内无可聚焦：Tab handled=false、焦点空（背景按钮也不可达）
  let empty_scope = [
    "Stack { id: \"root\" }",
    "Button { id: \"bg\", parent_id: \"root\", label: \"背景\", on_tap: \"hide:hint\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"空\", mask: true }",
    "Text { id: \"note\", parent_id: \"dlg\", text: \"只有字\" }",
  ].join("\n")
  let es = lumen_key(empty_scope, "", "Tab")
  assert_true(count_of(es, "\"handled\":false") == 1)
  assert_true(count_of(es, "\"focus\":\"\"") == 1)
}

///|
test "M2BF-3 无模态回归：非 mask Dialog / 旧样本 Tab 与 Escape 不变" {
  let old = m2be_api_src()
  let k = lumen_key(old, "disabled=off", "Tab")
  assert_true(count_of(k, "\"focus\":\"go\"") == 1)
  let e = lumen_key(old, "disabled=off;focus=cb", "Escape")
  assert_true(count_of(e, "\"handled\":false") == 1)
  assert_true(count_of(e, "\"state\":\"disabled=off;focus=cb\"") == 1)
  // mask:false 的 Dialog 不圈：Tab 全表、跨过背景与 Dialog 子树
  let plain = [
    "Stack { id: \"root\" }",
    "Button { id: \"bg1\", parent_id: \"root\", label: \"背景\", on_tap: \"hide:hint\" }",
    "Dialog { id: \"dlg\", parent_id: \"root\", title: \"普通\", closable: true, on_close: \"hide:dlg\" }",
    "Button { id: \"inside\", parent_id: \"dlg\", label: \"里面\", on_tap: \"hide:hint\" }",
  ].join("\n")
  let p1 = lumen_key(plain, "", "Tab")
  assert_true(count_of(p1, "\"focus\":\"bg1\"") == 1)
  let p2 = lumen_key(plain, "focus=bg1", "Tab")
  assert_true(count_of(p2, "\"focus\":\"inside\"") == 1)
  let pe = lumen_key(plain, "focus=bg1", "Escape")
  assert_true(count_of(pe, "\"handled\":false") == 1)
  assert_true(count_of(pe, "\"state\":\"focus=bg1\"") == 1)
}
