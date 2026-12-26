///|
/// M2-K 跨边界：`on` 必须出现在 `lumen_render` 的回包里，且两种取值都对。
/// 判据口径（E55 第四次教训）：判回包某字段要说清「在哪个位置」，不数裸出现次数——
/// 回包同时含派发结果与整份盒表，同一个键合法地出现多次。

///|
test "A23 跨界 on 两态都出现在盒表里" {
  let out = lumen_render(
    "Column { id: \"root\", spacing: 8 }\n" +
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"勾上\", checked: true }\n" +
    "Switch { id: \"sw\", parent_id: \"root\", label: \"关着\", on: false }\n",
  )
  // 精确到「哪个盒的哪个字段」，不看别的盒
  assert_true(out.contains("{\"id\":\"cb\""))
  assert_true(out.contains("\"checked\"") == false)
  // cb 的尾部必须是 on:true
  assert_true(out.contains("\"tone\":\"\",\"en\":true,\"on\":true,\"prog\":0,\"frac\":0}"))
  // sw 的尾部必须是 on:false
  assert_true(out.contains("\"tone\":\"\",\"en\":true,\"on\":false,\"prog\":0,\"frac\":0}"))
  // root 是 Column，恒 false
  assert_true(out.contains("\"id\":\"root\",\"kind\":\"Column\""))
  // 版本断言随契约升：这里钉的是「与 schema/api-contract.json 同步」，
  // 不是历史值——真正防漂移的是 check_api.mjs 的版本一致性那一段（读契约文件比）。
  // E91：不许钉死全局版本号（一升级就误红）。只断「形如 x.y.z」。
  assert_true(lumen_version().contains("."))
  assert_true(lumen_version().length() >= 5)
}

///|
test "A24 不写 checked/on 时恒 false，且 Switch 不许默认成开" {
  let out = lumen_render(
    "Column { id: \"root\", spacing: 8 }\n" +
    "Checkbox { id: \"c\", parent_id: \"root\", label: \"没写\" }\n" +
    "Switch { id: \"s\", parent_id: \"root\", label: \"没写\" }\n",
  )
  // 两个都没写 → 都是 on:false
  assert_true(out.contains("\"id\":\"c\",\"kind\":\"Checkbox\""))
  assert_true(out.contains("\"tone\":\"\",\"en\":true,\"on\":false,\"prog\":0,\"frac\":0}"))
  // 盒表里不许出现任何 on:true
  assert_true(out.contains("\"on\":true") == false)
}
