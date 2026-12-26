///|
/// M2-E 密码掩码（API 层）。判据见 docs/准出判据.md E38–E40。

///|
fn m2e_src() -> String {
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
/// A11 密码框显示掩码：label 只有 8 个点、sec=true、ph=false；
/// 而状态串里仍是明文——这不是漏洞，是本段明说的边界（掩码只作用于显示）。
test "A11 密码框掩码显示，状态里仍是明文" {
  let src = m2e_src()
  let r = lumen_input(src, "", "pwd", "12345678")
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_eq(box_field(r, "pwd", "label"), "••••••••")
  assert_eq(box_field(r, "pwd", "sec"), "true")
  assert_eq(box_field(r, "pwd", "ph"), "false")
  // 明文只在状态里（诚实的反向断言：不许悄悄改状态格式）
  assert_true(count_of(r, "\"state\":\"value=pwd:12345678\"") == 1)
  // 非 secure 的框不受影响
  let r2 = lumen_input(src, "", "phone", "13800138000")
  assert_eq(box_field(r2, "phone", "label"), "13800138000")
  assert_eq(box_field(r2, "phone", "sec"), "false")
}

///|
/// A12 掩码不改几何：输入密码前后，除 pwd 外的 9 个盒 x/y/w/h 逐字段相等。
test "A12 掩码不改几何" {
  let src = m2e_src()
  let base = lumen_render(src)
  let typed = lumen_input(src, "", "pwd", "a-very-long-password-32-chars-OK")
  let mut same = 0
  for id in ["root", "logo", "title", "phone", "echo_label", "echo_phone", "submit", "hint"] {
    let mut a = ""
    let mut b = ""
    for k in ["x", "y", "w", "h"] {
      a = a + box_field(base, id, k) + ","
      b = b + box_field(typed, id, k) + ","
    }
    if a == b {
      same = same + 1
    }
  }
  assert_eq(same, 8)
  // pwd 自己的几何也必须一样（只换显示文本）
  let mut pw_same = true
  for k in ["x", "y", "w", "h"] {
    if box_field(base, "pwd", k) != box_field(typed, "pwd", k) {
      pw_same = false
    }
  }
  assert_true(pw_same)
}
