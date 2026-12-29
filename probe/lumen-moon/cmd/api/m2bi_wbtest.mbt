///|
/// M2-BI：悬停态（hover 段 v8 + 第 39 盒字段 hv）。判据见 docs/准出判据.md E134。
fn m2bi_api_src() -> String {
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
test "M2BI-1 契约 1.42.0：第 39 字段 hv 收尾；render 全 false；dispatch 按 hover 段标 hv" {
  let src = m2bi_api_src()
  assert_eq(lumen_version(), API_VERSION)
  assert_eq(lumen_version(), "1.42.0")
  let r = lumen_render(src)
  // render 初态无 hover：整屏 hv=false、无 true
  assert_true(count_of(r, "\"hv\":false") > 0)
  assert_eq(count_of(r, "\"hv\":true"), 0)
  assert_eq(count_of(r, "\"hv\":false"), count_of(r, "\"fo\":false"))
  // dispatch 带 hover=cb：cb hv=true，其余 false；hv 紧跟 fo 收尾
  let d = lumen_dispatch(src, "disabled=off;hover=cb", -9, -9)
  assert_eq(count_of(d, "\"hv\":true"), 1)
  assert_true(count_of(d, "\"barH\":0,\"fo\":false,\"hv\":true") == 1)
  assert_true(count_of(d, "\"id\":\"cb\",\"kind\":\"Checkbox\"") == 1)
  // 无命中路径：state 原样保留 hover 段
  assert_true(count_of(d, "\"state\":\"disabled=off;hover=cb\"") == 1)
}

///|
test "M2BI-2 可悬停==可聚焦：禁用/加载/无动作/Text 不标；input/key 保留并投影；fo 与 hv 并行" {
  let src = m2bi_api_src()
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;hover=off", -9, -9), "\"hv\":true"), 0)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;hover=busy", -9, -9), "\"hv\":true"), 0)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;hover=dead", -9, -9), "\"hv\":true"), 0)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;hover=title", -9, -9), "\"hv\":true"), 0)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;hover=ghost", -9, -9), "\"hv\":true"), 0)
  // 可悬停：Button(on_tap) / TextField
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;hover=go", -9, -9), "\"hv\":true"), 1)
  assert_eq(count_of(lumen_dispatch(src, "disabled=off;hover=name", -9, -9), "\"hv\":true"), 1)
  // input 保留 hover 段并投影 hv；焦点照旧
  let i = lumen_input(src, "disabled=off;hover=go;focus=name", "name", "Ada")
  assert_eq(count_of(i, "\"hv\":true"), 1)
  assert_eq(count_of(i, "\"fo\":true"), 1)
  assert_true(count_of(i, "hover=go") == 1)
  assert_true(count_of(i, "value=name:Ada") == 1)
  // key：改焦点不改 hover；state 规范化后 hover 在 focus 之前
  let k = lumen_key(src, "disabled=off;hover=go", "Tab")
  assert_true(count_of(k, "\"focus\":\"go\"") == 1)
  assert_eq(count_of(k, "\"hv\":true"), 1)
  assert_true(count_of(k, "\"state\":\"disabled=off;hover=go;focus=go\"") == 1)
  // 焦点与悬停同行：同一盒 fo=true 且 hv=true
  let d = lumen_dispatch(src, "disabled=off;focus=go;hover=go", -9, -9)
  assert_eq(count_of(d, "\"fo\":true"), 1)
  assert_eq(count_of(d, "\"hv\":true"), 1)
  assert_true(count_of(d, "\"barH\":0,\"fo\":true,\"hv\":true") == 1)
}

///|
test "M2BI-3 hv 纯视图位：不改几何/语义；空源坏源不崩" {
  let src = m2bi_api_src()
  // hover 与 focus 两种 state 的盒表除 fo/hv 两个视图位外逐字节相同（同一条布局）
  let a = lumen_dispatch(src, "disabled=off;hover=cb", -9, -9)
  let b = lumen_dispatch(src, "disabled=off;focus=cb", -9, -9)
  let norm = (s : String) => {
    s.replace(old="\"fo\":true", new="\"fo\":false")
     .replace(old="\"hv\":true", new="\"hv\":false")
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
  // 语义 focused 只看焦点段，悬停不新增也不能让节点变 focused
  let sem = lumen_semantics(src, "disabled=off;hover=cb")
  assert_eq(count_of(sem, "\"focused\":true"), 0)
  // 空源 / 坏源不崩
  let e = lumen_dispatch("", "hover=x", -9, -9)
  assert_true(count_of(e, "\"hv\":true") == 0)
  let bad = lumen_key("Frobnicate { id: \"x\" }", "hover=x", "Tab")
  assert_true(count_of(bad, "\"handled\":false") == 1)
}
