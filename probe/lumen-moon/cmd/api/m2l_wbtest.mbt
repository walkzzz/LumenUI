///|
/// M2-L 跨边界：`checked` 段、自动翻转、未知段保留必须在 `lumen_dispatch` 的回包里看得见。
/// 判据口径（E55）：判字段要看「位置 + 上下文」，不数裸出现次数。

///|
/// A25 `state` 是唯一真相：不含 `checked` 段就是全部关，含就开。
test "A25 checked 段穿过边界" {
  let src = "Column { id: \"root\", spacing: 8 }\n" +
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"记住我\", checked: true }\n"
  // 递进 checked=cb：盒表里 cb 开
  let out = lumen_dispatch(src, "checked=cb", -1, -1)
  assert_true(out.contains("\"id\":\"cb\",\"kind\":\"Checkbox\""))
  assert_true(out.contains("\"tone\":\"\",\"en\":true,\"on\":true,\"prog\":0,\"frac\":0}"))
  // 递进不含 checked 的 state：同一个声明变成关（声明只是初值）
  let out2 = lumen_dispatch(src, "hidden=nope", -1, -1)
  assert_true(out2.contains("\"tone\":\"\",\"en\":true,\"on\":false,\"prog\":0,\"frac\":0}"))
  // 版本
  // E91：版本号只断言形状，不钉死具体值（真正防漂移的是 check_api 的版本一致性段）。
  assert_true(lumen_version().contains("."))
}

///|
/// A26 点 Checkbox 自动翻转：不需要写 `on_tap`，回包 state 里出现 `checked=cb`。
test "A26 点击自动翻转穿过边界" {
  let src = "Column { id: \"root\", spacing: 8, padding: 16 }\n" +
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"记住我\" }\n"
  let out = lumen_dispatch(src, "", 30, 30)
  assert_true(out.contains("\"hit\":true"))
  assert_true(out.contains("\"kind\":\"Checkbox\""))
  assert_true(out.contains("\"handled\":true"))
  assert_true(out.contains("\"state\":\"checked=cb\""))
  // 再点一次翻回去
  let back = lumen_dispatch(src, "checked=cb", 30, 30)
  assert_true(back.contains("\"handled\":true"))
  assert_true(back.contains("\"state\":\"\""))
}

///|
/// A27 未知段不许静默丢弃：宿主递进来的怪段原样回写。
test "A27 未知段原样保留" {
  let src = "Column { id: \"root\", spacing: 8 }\n" +
    "Text { id: \"t\", parent_id: \"root\", text: \"一句话\" }\n"
  let out = lumen_dispatch(src, "foo=bar", -1, -1)
  assert_true(out.contains("\"state\":\"foo=bar\""))
  // 与已知段混在一起也都在
  let out2 = lumen_dispatch(src, "hidden=nope;weird=1", -1, -1)
  assert_true(out2.contains("hidden=nope"))
  assert_true(out2.contains("weird=1"))
}

///|
/// A28 只有 Checkbox / Switch 会自动翻转：点 Button 不许偷偷塞 `checked` 段。
test "A28 非开关点击不产生 checked" {
  let src = "Column { id: \"root\", spacing: 8, padding: 16 }\n" +
    "Button { id: \"b\", parent_id: \"root\", label: \"提交\" }\n" +
    "Text { id: \"t\", parent_id: \"root\", text: \"一句话\" }\n"
  let out = lumen_dispatch(src, "hidden=x", 30, 30)
  // Button 没写 on_tap：既不算处理，也不许动 state
  assert_true(out.contains("\"handled\":false"))
  assert_true(out.contains("\"state\":\"hidden=x\""))
  assert_true(out.contains("checked=") == false)
}
