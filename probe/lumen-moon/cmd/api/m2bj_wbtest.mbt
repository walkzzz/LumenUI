///|
/// M2-BJ：按下态（press 段 v9 + 第 40 盒字段 pr）。判据见 docs/准出判据.md E135。
fn m2bj_api_src() -> String {
  [
    "Column { id: \"root\", spacing: 6, padding: 12 }",
    "Text { id: \"title\", parent_id: \"root\", text: \"表单\" }",
    "Button { id: \"go\", parent_id: \"root\", label: \"去\", variant: Ghost, on_tap: \"hide:hint\" }",
    "Button { id: \"dead\", parent_id: \"root\", label: \"哑\", variant: Ghost }",
    "Button { id: \"off\", parent_id: \"root\", label: \"禁\", variant: Ghost, enabled: false, on_tap: \"hide:hint\" }",
    "Button { id: \"busy\", parent_id: \"root\", label: \"忙\", variant: Ghost, loading: true, on_tap: \"hide:hint\" }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同意\" }",
    "TextField { id: \"name\", parent_id: \"root\", placeholder: \"姓名\" }",
    "Text { id: \"hint\", parent_id: \"root\", text: \"提示\" }",
  ].join("\n")
}

///|
test "M2BJ-1 契约 1.43.0：第 40 字段 pr 收尾；render 全 false；dispatch 按 press 段标 pr" {
  let src = m2bj_api_src()
  assert_eq(lumen_version(), API_VERSION)
  assert_eq(lumen_version(), "1.45.0")
  let r = lumen_render(src)
  // render 初态无 press：整屏 pr=false、无 true
  assert_true(count_of(r, "\"pr\":false") > 0)
  assert_eq(count_of(r, "\"pr\":true"), 0)
  assert_eq(count_of(r, "\"pr\":false"), count_of(r, "\"fo\":false"))
  // dispatch 带 press=cb：cb pr=true，其余 false；pr 紧跟 hv 收尾
  let d = lumen_dispatch(src, "disabled=off;press=cb", -9, -9)
  assert_eq(count_of(d, "\"pr\":true"), 1)
  assert_true(count_of(d, "\"barH\":0,\"fo\":false,\"hv\":false,\"pr\":true") == 1)
  assert_true(count_of(d, "\"id\":\"cb\",\"kind\":\"Checkbox\"") == 1)
  // 无命中路径：state 原样保留 press 段
  assert_true(count_of(d, "\"state\":\"disabled=off;press=cb\"") == 1)
}

///|
test "M2BJ-2 可按下==可悬停==可聚焦：禁用/加载/无动作/Text 不标；input/key 保留并投影；fo/hv/pr 并行" {
  let src = m2bj_api_src()
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;press=off", -9, -9), "\"pr\":true"), 0)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;press=busy", -9, -9), "\"pr\":true"), 0)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;press=dead", -9, -9), "\"pr\":true"), 0)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;press=title", -9, -9), "\"pr\":true"), 0)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;press=ghost", -9, -9), "\"pr\":true"), 0)
  // 可按下：Button(on_tap) / TextField
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;press=go", -9, -9), "\"pr\":true"), 1)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;press=name", -9, -9), "\"pr\":true"), 1)
  // input 保留 press 段并投影 pr；焦点照旧
  let i = lumen_input(src, "disabled=off;press=go;focus=name", "name", "Ada")
  assert_eq(count_of(i, "\"pr\":true"), 1)
  assert_eq(count_of(i, "\"fo\":true"), 1)
  assert_true(count_of(i, "press=go") == 1)
  assert_true(count_of(i, "value=name:Ada") == 1)
  // key：改焦点不改 hover/press；state 规范化后 hover → press → focus
  let k = lumen_key(src, "disabled=off;hover=go;press=go", "Tab")
  assert_true(count_of(k, "\"focus\":\"go\"") == 1)
  assert_eq(count_of(k, "\"hv\":true"), 1)
  assert_eq(count_of(k, "\"pr\":true"), 1)
  assert_true(count_of(k, "\"state\":\"disabled=off;hover=go;press=go;focus=go\"") == 1)
  // 焦点/悬停/按下同行：同一盒 fo=true 且 hv=true 且 pr=true
  let d = lumen_dispatch(src, "disabled=off;focus=go;hover=go;press=go", -9, -9)
  assert_eq(count_of(d, "\"fo\":true"), 1)
  assert_eq(count_of(d, "\"hv\":true"), 1)
  assert_eq(count_of(d, "\"pr\":true"), 1)
  assert_true(count_of(d, "\"barH\":0,\"fo\":true,\"hv\":true,\"pr\":true") == 1)
}

///|
test "M2BJ-3 pr 纯视图位：不改几何/语义；空源坏源不崩" {
  let src = m2bj_api_src()
  // press 与 focus 两种 state 的盒表除 fo/hv/pr 三个视图位外逐字节相同（同一条布局）
  let a = lumen_dispatch(src, "disabled=off;press=cb", -9, -9)
  let b = lumen_dispatch(src, "disabled=off;focus=cb", -9, -9)
  let norm = (s : String) => {
    s.replace(old="\"fo\":true", new="\"fo\":false")
     .replace(old="\"hv\":true", new="\"hv\":false")
     .replace(old="\"pr\":true", new="\"pr\":false")
  }
  let ab = match a.find("\"boxes\":") {
    Some(i) => a[i:].to_owned()
    None => a
  }
  let bb = match b.find("\"boxes\":") {
    Some(i) => b[i:].to_owned()
    None => b
  }
  assert_eq(norm(ab), norm(bb))
  // 语义 focused 只看焦点段，按下不新增也不能让节点变 focused
  let sem = lumen_semantics(src, "disabled=off;press=cb")
  assert_eq(count_of(sem, "\"focused\":true"), 0)
  // 空源 / 坏源不崩
  let e = lumen_dispatch("", "press=x", -9, -9)
  assert_true(count_of(e, "\"pr\":true") == 0)
  let bad = lumen_key("Frobnicate { id: \"x\" }", "press=x", "Tab")
  assert_true(count_of(bad, "\"handled\":false") == 1)
}
