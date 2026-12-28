///|
/// M2-BB：字数按扩展字素簇（API 层，跨边界）。判据见 docs/准出判据.md E127。
test "M2BB max_chars 按扩展字素簇（API）" {
  let src = "Column { id: \"root\" }\nTextField { id: \"a\", parent_id: \"root\", max_chars: 2 }"
  let fam = "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}\u{200D}\u{1F466}"
  let comb = "e\u{0301}"
  let r = lumen_input(src, "", "a", fam + fam + fam)
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"state\":\"value=a:" + fam + fam + "\"") == 1)
  assert_eq(box_field(r, "a", "label"), fam + fam)
  let r2 = lumen_input(src, "", "a", comb + comb + comb)
  assert_eq(box_field(r2, "a", "label"), comb + comb)
  let r3 = lumen_input(src, "", "a", "👍👍👍")
  assert_eq(box_field(r3, "a", "label"), "👍👍")
}

///|
test "M2BB secure 掩码按扩展字素簇（API）" {
  let src = "Column { id: \"root\" }\nTextField { id: \"a\", parent_id: \"root\", secure: true, max_chars: 10 }"
  let fam = "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}\u{200D}\u{1F466}"
  let comb = "e\u{0301}"
  let r = lumen_input(src, "", "a", fam + fam + fam)
  assert_eq(box_field(r, "a", "label"), "•••")
  assert_eq(box_field(r, "a", "sec"), "true")
  let r2 = lumen_input(src, "", "a", comb + comb + comb)
  assert_eq(box_field(r2, "a", "label"), "•••")
  let r3 = lumen_input(src, "", "a", "👍👍👍")
  assert_eq(box_field(r3, "a", "label"), "•••")
}
