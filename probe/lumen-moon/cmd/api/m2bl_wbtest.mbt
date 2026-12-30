///|
/// M2-BL：图形件颜色落地（Divider.color / Icon.color → Box.ink → 两侧绘制）。
/// 判据见 docs/准出判据.md E137。
fn m2bl_api_src() -> String {
  [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Divider { id: \"div\", parent_id: \"root\", thickness: 2, width: Px(120), color: Named(\"error\") }",
    "Icon { id: \"ic\", parent_id: \"root\", size: 24, color: Rgb(37, 99, 235) }",
    "Divider { id: \"plain\", parent_id: \"root\", thickness: 2, width: Px(120) }",
    "Icon { id: \"ic_plain\", parent_id: \"root\", size: 24 }",
  ].join("\n")
}

///|
test "M2BL-1 契约 1.44.0：Divider/Icon color 折 ink 进 render JSON；无 color 为空；坏源不崩" {
  assert_eq(lumen_version(), API_VERSION)
  assert_eq(lumen_version(), "1.44.0")
  let src = m2bl_api_src()
  let r = lumen_render(src)
  assert_true(count_of(r, "\"version\":\"1.44.0\"") == 1)
  assert_true(count_of(r, "\"ink\":\"#dc2626\"") == 1)
  assert_true(count_of(r, "\"ink\":\"#2563eb\"") == 1)
  assert_true(count_of(r, "\"id\":\"plain\",\"kind\":\"Divider\"") == 1)
  assert_true(r.contains("\"ink\":\"\",\"sel\":false"))
  // 空源 / 坏源不崩
  let e = lumen_render("")
  assert_true(count_of(e, "\"mounted\":0") == 1)
  let bad = lumen_render("Divider { id: \"d\", color: Named(\"nope\") }")
  assert_true(count_of(bad, "\"rejected\":1") == 1)
}
