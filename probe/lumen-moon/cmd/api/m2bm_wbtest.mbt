///|
/// M2-BM：`Avatar.shape` 落地（Circle/Rounded/Square → 盒字段 shape）。
/// 判据见 docs/准出判据.md E138。
fn m2bm_api_src() -> String {
  [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Avatar { id: \"av_default\", parent_id: \"root\", src: \"a.png\", size: 64 }",
    "Avatar { id: \"av_round\", parent_id: \"root\", src: \"b.png\", size: 64, shape: Rounded }",
    "Avatar { id: \"av_square\", parent_id: \"root\", src: \"c.png\", size: 64, shape: Square }",
  ].join("\n")
}

///|
test "M2BM-1 契约 1.45.0：Avatar.shape 折 shape 进 render JSON；不在时为空；坏源不崩" {
  assert_eq(lumen_version(), API_VERSION)
  assert_eq(lumen_version(), "1.45.0")
  let src = m2bm_api_src()
  let r = lumen_render(src)
  assert_true(count_of(r, "\"version\":\"1.45.0\"") == 1)
  assert_true(count_of(r, "\"shape\":\"rounded\"") == 1)
  assert_true(count_of(r, "\"shape\":\"square\"") == 1)
  // 不写的 Avatar 与 root 都带空串；shape 在盒尾紧跟 pr
  assert_true(count_of(r, "\"shape\":\"\"") == 2)
  assert_true(count_of(r, "\"barH\":0,\"fo\":false,\"hv\":false,\"pr\":false,\"shape\":\"rounded\"") == 1)
  assert_true(count_of(r, "\"barH\":0,\"fo\":false,\"hv\":false,\"pr\":false,\"shape\":\"square\"") == 1)
  assert_true(count_of(r, "\"barH\":0,\"fo\":false,\"hv\":false,\"pr\":false,\"shape\":\"\"") == 2)
  // 空源 / 坏源不崩
  let e = lumen_render("")
  assert_true(count_of(e, "\"mounted\":0") == 1)
  let bad = lumen_render("Avatar { id: \"a\", shape: Circle2 }")
  assert_true(count_of(bad, "\"rejected\":1") == 1)
}
