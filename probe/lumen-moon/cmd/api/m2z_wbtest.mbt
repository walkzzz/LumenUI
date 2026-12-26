///|
/// M2-Z 白盒用例（cmd/api 侧）：`tabs` / `tab` 确实进了导出 JSON，且 `E3` 走到 API 层。

///|
/// 一条 Tabs 屏的源码
fn z_api_screen(extra : String) -> String {
  "Column { id: \"root\", width: 360 }\n" +
  "Text { id: \"t\", parent_id: \"root\", text: \"标签栏\" }\n" +
  "Tabs { id: \"bar\", parent_id: \"root\"" + extra + " }\n"
}

///|
/// A162：导出 JSON 里有 `tabs` 与 `tab` 两个键，值随声明变。
test "A162 JSON 带 tabs/tab" {
  let j = lumen_render(z_api_screen(", count: 4, active: 2"))
  assert_eq(m2x_int(box_field(j, "bar", "tabs")), 4)
  assert_eq(m2x_int(box_field(j, "bar", "tab")), 2)
}

///|
/// A163：不写 `count` → 两个 `-1`（不是 0）。
test "A163 JSON 哨兵" {
  let j = lumen_render(z_api_screen(""))
  assert_eq(m2x_int(box_field(j, "bar", "tabs")), -1)
  assert_eq(m2x_int(box_field(j, "bar", "tab")), -1)
}

///|
/// A164：`E3` 到得了 API 层——`rejected == 1` 且 `diags` 里出现 `E3`。
/// 这条防「闸门拒了但 API 把行当成软失败挂上去」。
test "A164 E3 穿透到 API" {
  let out = lumen_render(z_api_screen(", count: 2, active: 5"))
  assert_true(out.contains("\"rejected\":1"))
  assert_true(out.contains("\"E3\""))
  assert_true(!out.contains("\"id\":\"bar\""))
}
