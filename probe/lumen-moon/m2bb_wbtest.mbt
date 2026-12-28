///|
/// M2-BB：字数按扩展字素簇（常用子集：组合音标/变体选择符/肤色修饰/ZWJ 序列/国旗对/CRLF）。
/// 判据见 docs/规格卡-M2-BB-grapheme-clusters.md 与 docs/准出判据.md E127。
test "S40 扩展字素簇切分（组合/国旗/肤色/键帽/ZWJ/CRLF）" {
  let comb = "e\u{0301}"
  let fam = "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}\u{200D}\u{1F466}"
  let cn = "\u{1F1E8}\u{1F1F3}"
  let us = "\u{1F1FA}\u{1F1F8}"
  let skin = "\u{1F44D}\u{1F3FD}"
  let keycap = "1\u{FE0F}\u{20E3}"
  assert_eq(grapheme_clusters(comb).length(), 1)
  assert_eq(grapheme_clusters(fam).length(), 1)
  assert_eq(grapheme_clusters(cn).length(), 1)
  assert_eq(grapheme_clusters(cn + us).length(), 2)
  // 三个区域指示符 = 国旗对 + 单字（GB12/13：两两成对）
  assert_eq(grapheme_clusters(cn + "\u{1F1FA}").length(), 2)
  assert_eq(grapheme_clusters(skin).length(), 1)
  assert_eq(grapheme_clusters(keycap).length(), 1)
  assert_eq(grapheme_clusters("a\r\nb").length(), 3)
}

///|
test "S41 trunc_chars 按扩展字素簇截断（不拆组合）" {
  let comb = "e\u{0301}"
  let fam = "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}\u{200D}\u{1F466}"
  let cn = "\u{1F1E8}\u{1F1F3}"
  let us = "\u{1F1FA}\u{1F1F8}"
  // 1 个簇也不许被切半：返回原串
  assert_eq(trunc_chars(fam, 1), fam)
  assert_eq(trunc_chars(fam + fam + fam, 2), fam + fam)
  assert_eq(trunc_chars(comb + comb + comb, 2), comb + comb)
  assert_eq(trunc_chars(cn + us, 1), cn)
  // 单码点簇与旧行为逐字节相同
  assert_eq(trunc_chars("👍👍👍", 2), "👍👍")
  assert_eq(trunc_chars("abc", 3), "abc")
  assert_eq(trunc_chars(fam + fam, 9), fam + fam)
}

///|
test "S42 mask_cps 按扩展字素簇掩码（一个簇一个点）" {
  let comb = "e\u{0301}"
  let fam = "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}\u{200D}\u{1F466}"
  assert_eq(mask_cps(fam + fam), "••")
  assert_eq(mask_cps(comb + comb + comb), "•••")
  assert_eq(mask_cps("abc"), "•••")
}
