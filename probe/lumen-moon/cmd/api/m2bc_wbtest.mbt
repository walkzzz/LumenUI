///|
/// M2-BC：语义树投影（API 层，跨 JSON 边界）。判据见 docs/准出判据.md E128。
test "M2BC-1 语义树 JSON：版本、role、有损 parent 与 actions" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Text { id: \"title\", parent_id: \"root\", text: \"设置\", size: 18 }",
    "Tabs { id: \"tabs\", parent_id: \"root\" }",
    "Button { id: \"tab_a\", parent_id: \"tabs\", label: \"全部\" }",
    "Button { id: \"tab_b\", parent_id: \"tabs\", label: \"已付\", on_tap: \"hide:title\" }",
  ].join("\n")
  let js = lumen_semantics(src, "")
  assert_eq(lumen_version(), API_VERSION)
  assert_true(count_of(js, "\"version\":\"" + API_VERSION + "\"") == 1)
  assert_true(count_of(js, "\"role\":\"tablist\"") == 1)
  assert_true(count_of(js, "\"role\":\"tab\"") == 2)
  assert_true(count_of(js, "\"id\":\"root\"") == 0)
  assert_true(count_of(js, "\"id\":\"title\"") == 1)
  assert_true(count_of(js, "\"parent\":\"tabs\"") == 2)
  assert_true(count_of(js, "\"parent\":\"\"") == 2)
  assert_true(count_of(js, "\"actions\":[\"select\"]") == 1)
  assert_true(count_of(js, "\"actions\":[\"select\",\"tap\"]") == 1)
  assert_eq(count_of(js, "\"notes\":"), 0)
}

///|
/// M2BC-2 状态与安全：secure 明文不进语义树；checked/disabled/busy 与动作同源。
test "M2BC-2 语义树随 state：secure 掩码、checked/disabled/busy 与动作" {
  let src = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "TextField { id: \"pw\", parent_id: \"root\", placeholder: \"密码\", secure: true, max_chars: 16 }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"同意\", checked: true }",
    "Button { id: \"off\", parent_id: \"root\", label: \"禁\", enabled: false, on_tap: \"hide:pw\" }",
    "Button { id: \"busy\", parent_id: \"root\", label: \"忙\", loading: true, on_tap: \"hide:pw\" }",
  ].join("\n")
  let st = "checked=cb;disabled=off;value=pw:topsecret9"
  let js = lumen_semantics(src, st)
  // state 里是明文，语义树里只有掩码后的 10 个点；整串不许出现明文
  assert_true(count_of(js, "topsecret9") == 0)
  assert_true(count_of(js, "••••••••••") == 1)
  assert_true(count_of(js, "\"value\":\"\"") >= 2)
  assert_true(count_of(js, "\"checked\":true") == 1)
  assert_true(count_of(js, "\"disabled\":true") == 1)
  assert_true(count_of(js, "\"busy\":true") == 1)
  // off/busy 被拦 → actions 为空；cb 是 toggle；pw 是 input
  assert_true(count_of(js, "\"actions\":[]") == 2)
  assert_true(count_of(js, "\"actions\":[\"toggle\"]") == 1)
  assert_true(count_of(js, "\"actions\":[\"input\"]") == 1)
  assert_true(count_of(js, "\"role\":\"textbox\"") == 1)
  assert_true(count_of(js, "\"role\":\"checkbox\"") == 1)
}

///|
/// M2BC-3 坏源/空源：不崩、不产节点、版本照常（诊断归 lumen_check/render）。
test "M2BC-3 空源与坏行：nodes 为空且不产诊断字段" {
  let empty = lumen_semantics("", "")
  assert_true(count_of(empty, "\"nodes\":[]") == 1)
  let bad = lumen_semantics("Frobnicate { id: \"x\" }", "")
  assert_true(count_of(bad, "\"nodes\":[]") == 1)
  assert_eq(count_of(bad, "\"diags\""), 0)
  let mixed = lumen_semantics(
    "Column { id: \"root\" }\nText { id: \"t\", parent_id: \"root\", text: \"好\" }\nFrobnicate { id: \"x\", parent_id: \"root\" }",
    "",
  )
  assert_true(count_of(mixed, "\"id\":\"t\"") == 1)
  assert_true(count_of(mixed, "\"id\":\"x\"") == 0)
}
