///|
/// M2-BE：焦点环落地（第 38 盒字段 fo + 两侧绘制）。判据见 docs/准出判据.md E130。
fn m2be_api_src() -> String {
  [
    "Column { id: \"root\", spacing: 6, padding: 12 }",
    "Text { id: \"title\", parent_id: \"root\", text: \"表单\" }",
    "Button { id: \"go\", parent_id: \"root\", label: \"去\", variant: Ghost, on_tap: \"hide:hint\" }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同意\" }",
    "Button { id: \"off\", parent_id: \"root\", label: \"禁\", variant: Ghost, enabled: false, on_tap: \"hide:hint\" }",
    "TextField { id: \"name\", parent_id: \"root\", placeholder: \"姓名\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ].join("\n")
}

///|
test "M2BE-1 第 38 字段 fo：render 全 false；dispatch/key 聚焦盒 fo=true" {
  let src = m2be_api_src()
  assert_eq(lumen_version(), API_VERSION)
  assert_eq(lumen_version(), "1.42.0")
  let r = lumen_render(src)
  // render 初态无焦点：整屏 fo=false、无 true
  assert_true(count_of(r, "\"fo\":false") > 0)
  assert_eq(count_of(r, "\"fo\":true"), 0)
  // dispatch 带 focus=cb：cb fo=true，其余 false；fo 紧跟 barH 收尾
  let d = lumen_dispatch(src, "focus=cb", -9, -9)
  assert_eq(count_of(d, "\"fo\":true"), 1)
  assert_true(count_of(d, "\"barH\":0,\"fo\":true") == 1)
  assert_true(count_of(d, "\"id\":\"cb\",\"kind\":\"Checkbox\"") == 1)
  // key Tab：第一个可聚焦 go 拿到 fo
  let k = lumen_key(src, "disabled=off", "Tab")
  assert_true(count_of(k, "\"focus\":\"go\"") == 1)
  assert_eq(count_of(k, "\"fo\":true"), 1)
  assert_true(count_of(k, "\"barH\":0,\"fo\":true") == 1)
}

///|
test "M2BE-2 fo 与焦点同源：移焦搬走、无效焦点不标、input 保留、空源不崩" {
  let src = m2be_api_src()
  // Tab 两步：go → cb，fo 只在 cb
  let k1 = lumen_key(src, "disabled=off", "Tab")
  let k2 = lumen_key(src, "disabled=off;focus=go", "Tab")
  assert_true(count_of(k1, "\"focus\":\"go\"") == 1)
  assert_true(count_of(k2, "\"focus\":\"cb\"") == 1)
  assert_eq(count_of(k2, "\"fo\":true"), 1)
  assert_true(count_of(k2, "\"barH\":0,\"fo\":true") == 1)
  // 无效焦点（off 被禁）：不虚报 fo
  let d = lumen_dispatch(src, "disabled=off;focus=off", -9, -9)
  assert_eq(count_of(d, "\"fo\":true"), 0)
  // input 保留焦点：name 框 fo=true，其余 false
  let i = lumen_input(src, "disabled=off;focus=name", "name", "Ada")
  assert_eq(count_of(i, "\"fo\":true"), 1)
  assert_true(count_of(i, "\"id\":\"name\",\"kind\":\"TextField\"") == 1)
  assert_true(count_of(i, "value=name:Ada") == 1)
  // 语义 focused 与盒 fo 同口径：focus=cb 只有一个 focused=true
  let sem = lumen_semantics(src, "disabled=off;focus=cb")
  assert_eq(count_of(sem, "\"focused\":true"), 1)
  // 空源/坏源
  let e = lumen_key("", "", "Tab")
  assert_true(count_of(e, "\"boxes\":[]") == 1)
  let b = lumen_key("Frobnicate { id: \"x\" }", "", "Tab")
  assert_true(count_of(b, "\"handled\":false") == 1)
}
