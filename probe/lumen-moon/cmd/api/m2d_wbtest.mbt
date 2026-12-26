///|
/// 首屏语料取自库内 `corpus()`（按名字找 01_login），不另抄一份：
/// 若「真输入」只在手写的例子里成立，这里必须红。
fn login_src() -> String {
  let mut out = ""
  for s in @lib.corpus() {
    if s.0 == "01_login" {
      let mut head = true
      for line in s.1 {
        if !head {
          out = out + "\n"
        }
        head = false
        out = out + line
      }
    }
  }
  out
}

///|
/// A08 首屏输入生效：值进 state、回显跟着变，除回显行外几何一格不动。
test "A08 首屏输入：手机号进 state 并回显" {
  let src = login_src()
  let base = lumen_render(src)
  // 初始态：两个框都是占位符，回显是空串
  assert_eq(box_field(base, "phone", "ph"), "true")
  assert_eq(box_field(base, "pwd", "ph"), "true")
  assert_eq(box_field(base, "echo_phone", "label"), "")

  let r = lumen_input(src, "", "phone", "13800138000")
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"state\":\"value=phone:13800138000\"") == 1)
  assert_eq(box_field(r, "phone", "label"), "13800138000")
  assert_eq(box_field(r, "phone", "ph"), "false")
  assert_eq(box_field(r, "echo_phone", "label"), "13800138000")

  // 几何：输入框、标题、按钮、hint 全不许动（回显那一行自己会变宽）
  let mut same = 0
  for id in ["root", "logo", "title", "phone", "pwd", "submit", "hint"] {
    let mut a = ""
    let mut b = ""
    for k in ["x", "y", "w", "h"] {
      a = a + box_field(base, id, k) + ","
      b = b + box_field(r, id, k) + ","
    }
    if a == b {
      same = same + 1
    }
  }
  assert_eq(same, 7)
}

///|
/// A09 首屏的上限：手机号按 11 位截、密码按 32 位截（都按码点）。
test "A09 首屏 max_chars 生效：11 / 32" {
  let src = login_src()
  let long_phone = lumen_input(src, "", "phone", "1380013800013")
  assert_true(count_of(long_phone, "\"state\":\"value=phone:13800138000\"") == 1)
  let mut pw = ""
  for i in 0..<40 {
    pw = pw + "a"
  }
  let long_pwd = lumen_input(src, "", "pwd", pw)
  let want = "value=pwd:" + "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  assert_true(count_of(long_pwd, "\"state\":\"" + want + "\"") == 1)
}

///|
/// A10 首屏按钮可执行：点「登录」→ hidden=hint、10 盒变 9 盒，且再点一次仍是 9（幂等）。
test "A10 首屏登录按钮：hide:hint 可执行且幂等" {
  let src = login_src()
  let (bx, by) = center_of(src, "submit")
  let r = lumen_dispatch(src, "", bx, by)
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"state\":\"hidden=hint\"") == 1)
  assert_eq(count_of(boxes_part(r), "\"id\":"), 9)
  // 再点一次：状态不变，盒数不变（不是「每点一次少一个」）
  let r2 = lumen_dispatch(src, "hidden=hint", bx, by)
  assert_true(count_of(r2, "\"state\":\"hidden=hint\"") == 1)
  assert_eq(count_of(boxes_part(r2), "\"id\":"), 9)
}
