set -u
cd /d/forMoonbit365/LumenUI/probe/lumen-moon
cat >> cmd/api/api_wbtest.mbt <<'MBT'

///|
/// M1-D：事件执行器。点下去要能改状态、状态要能重排出新几何。
/// 05_dialog 的「删除」按钮 `on_tap: "hide:confirm"`（隐藏对话框 = 关闭它）。
test "A08 lumen_dispatch 命中并执行 hide:confirm" {
  let src = "Stack { id: \"root\" }\nColumn { id: \"bg\", parent_id: \"root\" }\nDialog { id: \"confirm\", parent_id: \"root\", title: \"确认删除？\" }\nRow { id: \"acts\", parent_id: \"confirm\" }\nButton { id: \"ok\", parent_id: \"acts\", label: \"删除\", on_tap: \"hide:confirm\" }"
  assert_eq(lumen_version(), "1.3.0")
  let r = lumen_dispatch(src, "", 60, 70)
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"handler\":\"ok\"") == 1)
  assert_true(count_of(r, "\"action\":\"hide:confirm\"") == 1)
  // 状态串被写回：隐藏集合里必须有 confirm
  assert_true(count_of(r, "\"state\":\"hidden=confirm\"") == 1)
  // 新几何里 confirm 整棵子树都不该再出现
  assert_eq(count_of(r, "\"id\":\"ok\""), 0)
  assert_eq(count_of(r, "\"id\":\"confirm\""), 0)
}

///|
/// 点空白：不许凭空执行任何动作，状态必须原样吐回。
test "A09 lumen_dispatch 点空白与未知动作都不改状态" {
  let src = "Column { id: \"root\" }\nButton { id: \"ok\", parent_id: \"root\", label: \"确定\", on_tap: \"hide:root\" }"
  let miss = lumen_dispatch(src, "", 5000, 5000)
  assert_true(count_of(miss, "\"handled\":false") == 1)
  assert_true(count_of(miss, "\"state\":\"\"") == 1)
  let weird = "Column { id: \"root\" }\nButton { id: \"ok\", parent_id: \"root\", label: \"确定\", on_tap: \"frobnicate:root\" }"
  let bad = lumen_dispatch(weird, "", 20, 20)
  assert_true(count_of(bad, "\"handled\":false") == 1)
  assert_true(count_of(bad, "\"action\":\"frobnicate:root\"") == 1)
}

///|
/// 冒泡：命中的按钮没有 on_tap 时，沿 path 往上找第一个有 on_tap 的祖先。
test "A10 lumen_dispatch 沿命中链冒泡到祖先" {
  let src = "Column { id: \"root\" }\nRow { id: \"acts\", parent_id: \"root\", on_tap: \"hide:acts\" }\nButton { id: \"ok\", parent_id: \"acts\", label: \"删除\" }"
  let r = lumen_dispatch(src, "", 60, 70)
  assert_true(count_of(r, "\"id\":\"ok\"") == 1)
  assert_true(count_of(r, "\"handler\":\"acts\"") == 1)
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_eq(count_of(r, "\"id\":\"acts\""), 0)
}

///|
/// 开关往返：toggle 点两次必须回到原状（否则「关闭」不可逆，用户没法反悔）。
test "A11 lumen_dispatch toggle 两次回到原状" {
  let src = "Column { id: \"root\" }\nButton { id: \"ok\", parent_id: \"root\", label: \"开关\", on_tap: \"toggle:ok\" }"
  let s0 = lumen_render(src)
  let r1 = lumen_dispatch(src, "", 60, 30)
  assert_true(count_of(r1, "\"state\":\"hidden=ok\"") == 1)
  let r2 = lumen_dispatch(src, "hidden=ok", 60, 30)
  assert_true(count_of(r2, "\"state\":\"\"") == 1)
  // 回到原状后盒数应与初始一致
  assert_eq(count_of(r2, "\"id\":"), count_of(s0, "\"id\":"))
}
MBT
moon test 2>&1 | Select-String -Pattern "unbound|has no|Total tests|FAILED" | Select-Object -First 6 | ForEach-Object { $_.Line }