#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-C 绿灯阶段：修用例口径（不放松断言）+ 基线数字随契约变更更新。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "probe" / "lumen-moon"

# ---- api_wbtest.mbt ----
p = ROOT / "cmd" / "api" / "api_wbtest.mbt"
s = p.read_text(encoding="utf-8")


def sub(a, b, cnt=1):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b, cnt)


# 版本基线：API 1.6.0（4 条旧的 1.5.0 断言）
s = s.replace('"1.5.0"', '"1.6.0"')

# I02 原断言比的是整段盒表 JSON，但值改了 label 是**应该**的；
# 不变式只关几何：x/y/w/h/vis/clip 逐字段相同，label 必须不同（否则输入没生效）。
sub('''test "I02 无回显不重排：盒表逐字段不变" {
  let src = form_plain_src()
  let a = lumen_input(src, "", "bio", "")
  let b = lumen_input(src, "", "bio", "hello")
  assert_eq(boxes_part(a), boxes_part(b))
  assert_true(count_of(b, "\\"state\\":\\"value=bio:hello\\"") == 1)
}''', '''test "I02 无回显不重排：几何逐字段不变、label 变" {
  let src = form_plain_src()
  let a = lumen_input(src, "", "bio", "")
  let b = lumen_input(src, "", "bio", "hello")
  assert_true(count_of(b, "\\"state\\":\\"value=bio:hello\\"") == 1)
  // 几何是「输入不是布局输入」的证据：一个格子都不许动
  for id in ["root", "bio", "note"] {
    for k in ["x", "y", "w", "h", "vis", "clip"] {
      assert_eq(box_field(a, id, k), box_field(b, id, k))
    }
  }
  // 而 label 必须换（否则就是「值没进盒」，与 I01 重复却互相矛盾）
  assert_eq(box_field(a, "bio", "label"), "简介")
  assert_eq(box_field(b, "bio", "label"), "hello")
  assert_eq(box_field(a, "bio", "ph"), "true")
  assert_eq(box_field(b, "bio", "ph"), "false")
}''')

# I04：先把调试断言换回真断言，并修正文串（原文 10 字已是上限，根本没触发截断）
sub('''  let r = lumen_input(form_src(), "", "bio", "abcdefghijklmn")
  assert_eq(r, "DBG")''', '''  let r = lumen_input(form_src(), "", "bio", "abcdefghijklmn")
  assert_true(count_of(r, "\\"state\\":\\"value=bio:abcdefghij\\"") == 1)''')
sub('''  let r2 = lumen_input(form_src(), "", "bio", "你好世界你好世界你好")
  assert_eq(r2, "DBG2")''', '''  let r2 = lumen_input(form_src(), "", "bio", "你好世界你好世界你好世界")
  assert_true(count_of(r2, "\\"state\\":\\"value=bio:你好世界你好世界你好\\"") == 1)
  // 14 个汉字截到 10 个：尾巴必须真的没了，不是「本来就是 10 个」
  assert_true(count_of(r2, "你好世界你好世界你好世") == 0)''')

# emoji 期望值写成 10 个（原来写了 12 个）
sub('"\\"state\\":\\"value=bio:👍👍👍👍👍👍👍👍👍👍👍👍\\""',
    '"\\"state\\":\\"value=bio:👍👍👍👍👍👍👍👍👍👍\\""')

p.write_text(s, encoding="utf-8", newline="\n")

# ---- lumen_wbtest.mbt ----
q = ROOT / "lumen_wbtest.mbt"
t = q.read_text(encoding="utf-8")
t = t.replace('test "T01 组件数 == 20"', 'test "T01 组件数 == 21"')
t = t.replace("assert_eq(components.length(), 20)", "assert_eq(components.length(), 21)")
t = t.replace("assert_eq(gen_components().length(), 20)", "assert_eq(gen_components().length(), 21)")
q.write_text(t, encoding="utf-8", newline="\n")
print("tests patched")
