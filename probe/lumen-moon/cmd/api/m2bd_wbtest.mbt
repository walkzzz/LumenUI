///|
/// M2-BD：焦点片段与键盘路由（API 层，跨 JSON 边界）。判据见 docs/准出判据.md E129。
fn m2bd_api_src() -> String {
  [
    "Column { id: \"root\", spacing: 6, padding: 12 }",
    "Text { id: \"title\", parent_id: \"root\", text: \"表单\" }",
    "Button { id: \"go\", parent_id: \"root\", label: \"去\", on_tap: \"hide:hint\" }",
    "Button { id: \"dead\", parent_id: \"root\", label: \"哑\" }",
    "Button { id: \"off\", parent_id: \"root\", label: \"禁\", enabled: false, on_tap: \"hide:hint\" }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同意\" }",
    "Tabs { id: \"tabs\", parent_id: \"root\" }",
    "Button { id: \"t1\", parent_id: \"tabs\", label: \"甲\" }",
    "Button { id: \"t2\", parent_id: \"tabs\", label: \"乙\" }",
    "TextField { id: \"name\", parent_id: \"root\", placeholder: \"姓名\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ].join("\n")
}

///|
test "M2BD-1 lumen_key：版本/形状/Tab 顺序/焦点状态段" {
  let src = m2bd_api_src()
  assert_eq(lumen_version(), API_VERSION)
  let st0 = "disabled=off"
  let js = lumen_key(src, st0, "Tab")
  assert_true(count_of(js, "\"version\"") == 0)
  assert_true(count_of(js, "\"handled\":true") == 1)
  assert_true(count_of(js, "\"key\":\"Tab\"") == 1)
  assert_true(count_of(js, "\"focus\":\"go\"") == 1)
  assert_true(count_of(js, "\"state\":\"disabled=off;focus=go\"") == 1)
  assert_true(count_of(js, "\"boxes\":[") == 1)
  let k2 = lumen_key(src, "disabled=off;focus=go", "Tab")
  assert_true(count_of(k2, "\"focus\":\"cb\"") == 1)
  let k0 = lumen_key(src, st0, "Shift+Tab")
  // 最后一个可聚焦是 name（末尾 hint 是 Text 不可聚焦）
  assert_true(count_of(k0, "\"focus\":\"name\"") == 1)
  // 无效焦点被清：off 被 disabled 禁掉 → 不在顺序里
  let kx = lumen_key(src, "disabled=off;focus=off", "Enter")
  assert_true(count_of(kx, "\"handled\":false") == 1)
  assert_true(count_of(kx, "\"focus\":\"\"") == 1)
}

///|
test "M2BD-2 Enter/Space 跨边界：toggle/select/on_tap 与焦点保持或清空" {
  let src = m2bd_api_src()
  // Checkbox toggle：state 归一为 checked=cb;focus=cb（known 段在前、focus 在后）
  let a = lumen_key(src, "focus=cb", "Enter")
  assert_true(count_of(a, "\"handled\":true") == 1)
  assert_true(count_of(a, "\"state\":\"checked=cb;focus=cb\"") == 1)
  assert_true(count_of(a, "\"focus\":\"cb\"") == 1)
  // Tabs 段 select
  let b = lumen_key(src, "focus=t2", "Enter")
  assert_true(count_of(b, "\"handled\":true") == 1)
  assert_true(count_of(b, "\"state\":\"selected=t2;focus=t2\"") == 1)
  // Button on_tap hide:hint：Enter 与 Space 等价（去掉 hint 盒，焦点保持）
  let c1 = lumen_key(src, "focus=go", "Enter")
  let c2 = lumen_key(src, "focus=go", "Space")
  assert_true(count_of(c1, "\"state\":\"hidden=hint;focus=go\"") == 1)
  assert_true(count_of(c2, "\"state\":\"hidden=hint;focus=go\"") == 1)
  assert_true(count_of(c1, "\"id\":\"hint\"") == 0)
  // TextField：Enter 不激活，焦点保持
  let f = lumen_key(src, "focus=name", "Enter")
  assert_true(count_of(f, "\"handled\":false") == 1)
  assert_true(count_of(f, "\"state\":\"focus=name\"") == 1)
  // 未知键不改焦点
  let u = lumen_key(src, "focus=cb", "Escape")
  assert_true(count_of(u, "\"handled\":false") == 1)
  assert_true(count_of(u, "\"state\":\"focus=cb\"") == 1)
}

///|
test "M2BD-3 焦点与既有入口共存：dispatch/input 保留 focus；语义树 focused 字段" {
  let src = m2bd_api_src()
  // dispatch 原样保留 focus 段
  let d = lumen_dispatch(src, "focus=cb", -9, -9)
  assert_true(count_of(d, "\"state\":\"focus=cb\"") == 1)
  assert_true(count_of(d, "\"id\":\"cb\"") == 1)
  // input 保留 focus 段并写入值
  let i = lumen_input(src, "focus=name", "name", "Ada")
  assert_true(count_of(i, "focus=name") == 1)
  assert_true(count_of(i, "value=name:Ada") == 1)
  // 语义树第 15 字段 focused：只对可聚焦且等于焦点 id 的节点为真
  let sem = lumen_semantics(src, "focus=cb")
  assert_true(count_of(sem, "\"focused\":true") == 1)
  assert_true(count_of(sem, "\"id\":\"cb\",\"role\":\"checkbox\"") == 1)
  let sem_off = lumen_semantics(src, "disabled=off;focus=off")
  assert_true(count_of(sem_off, "\"focused\":true") == 0)
  // 空源/坏源：不崩、handled=false、boxes 为空
  let e = lumen_key("", "", "Tab")
  assert_true(count_of(e, "\"handled\":false") == 1)
  assert_true(count_of(e, "\"boxes\":[]") == 1)
  let bad = lumen_key("Frobnicate { id: \"x\" }", "", "Enter")
  assert_true(count_of(bad, "\"handled\":false") == 1)
}
