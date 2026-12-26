# -*- coding: utf-8 -*-
"""A81 改成函数级：`color: Named`（无引号）在**闸门**就该被拒，造不出这种声明；
该分支仍要钉住，所以直接打 `ink_of_raw`。"""
import io

p = "probe/lumen-moon/m2s_wbtest.mbt"
s = io.open(p, encoding="utf-8").read()
old_start = s.find("///|\n/// A81 ")
old_end = s.find("///|\n/// A82 ")
assert old_start > 0 and old_end > old_start, "定位失败"

NEW = r'''///|
/// A81 `Named` 不带引号 —— 解不出名字就不猜。
/// 这种写法**闸门会拒**，所以造不出声明，只能在函数级钉（`color: Named` 是格式错误输入，
/// 库侧仍不许崩、不许编一个颜色出来）。
test "A81 Named 无引号回落" {
  assert_eq(ink_of_raw("Named"), "")
  assert_eq(ink_of_raw("Named()"), "")
  assert_eq(ink_of_raw("Rgb("), "")
}

'''

io.open(p, "w", encoding="utf-8", newline="\n").write(s[:old_start] + NEW + s[old_end:])
print("A81 已改为函数级")
