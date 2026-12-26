# -*- coding: utf-8 -*-
"""M2-N：修 ① A33/A34 判据（用 box_field 定位到具体盒，不再数尾巴切片）
② A35 遍历真语料而非硬编码屏名
③ 三条旧用例的盒尾切片（prog 追加在末尾，口径变更）"""
import io

API = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2n_wbtest.mbt"
s = io.open(API, encoding="utf-8").read()

# ① A33
OLD33 = """test "A33 prog 三态" {
  assert_eq(count_of(lumen_render(m2n_src(0, 100)), "\\"prog\\":0}"), 1)
  assert_eq(count_of(lumen_render(m2n_src(50, 100)), "\\"prog\\":500}"), 1)
  assert_eq(count_of(lumen_render(m2n_src(100, 100)), "\\"prog\\":1000}"), 1)
}"""
NEW33 = """test "A33 prog 三态" {
  // 用 box_field 定位到 `p` 那个盒再取值：数 `"prog":0}` 的个数会被 root（Column）
  // 干扰——它对每个盒都存在，且 `p` 为 0 时两者撞成同一个尾巴切片（这里踩过一次）。
  assert_eq(box_field(lumen_render(m2n_src(0, 100)), "p", "prog"), "0")
  assert_eq(box_field(lumen_render(m2n_src(50, 100)), "p", "prog"), "500")
  assert_eq(box_field(lumen_render(m2n_src(100, 100)), "p", "prog"), "1000")
  // root 恒 0（非 ProgressBar），顺带钉住「不是只有 p 才有这个字段」
  assert_eq(box_field(lumen_render(m2n_src(50, 100)), "root", "prog"), "0")
}"""
assert OLD33 in s
s = s.replace(OLD33, NEW33, 1)

# ② A34
OLD34 = """  // 不写 total = 「value 就是百分比」
  assert_eq(count_of(lumen_render(m2n_src(60, -1)), "\\"prog\\":600}"), 1)
  // 显式 total:0 = 没有内容，画空槽（不是除零崩、也不是当成 100）
  assert_eq(count_of(lumen_render(m2n_src(60, 0)), "\\"prog\\":0}"), 1)
  // value > total → 钳到 1000，不许溢出成 2500
  assert_eq(count_of(lumen_render(m2n_src(100, 40)), "\\"prog\\":1000}"), 1)
  // 1/3 → 333（(1000+1)/3 = 333）、2/3 → 667（(2000+1)/3 = 667）
  assert_eq(count_of(lumen_render(m2n_src(1, 3)), "\\"prog\\":333}"), 1)
  assert_eq(count_of(lumen_render(m2n_src(2, 3)), "\\"prog\\":667}"), 1)"""
NEW34 = """  // 不写 total = 「value 就是百分比」
  assert_eq(box_field(lumen_render(m2n_src(60, -1)), "p", "prog"), "600")
  // 显式 total:0 = 没有内容，画空槽（不是除零崩、也不是当成 100）
  assert_eq(box_field(lumen_render(m2n_src(60, 0)), "p", "prog"), "0")
  // value > total → 钳到 1000，不许溢出成 2500
  assert_eq(box_field(lumen_render(m2n_src(100, 40)), "p", "prog"), "1000")
  // 1/3 → 333（(1000+1)/3 = 333）、2/3 → 667（(2000+1)/3 = 667）
  assert_eq(box_field(lumen_render(m2n_src(1, 3)), "p", "prog"), "333")
  assert_eq(box_field(lumen_render(m2n_src(2, 3)), "p", "prog"), "667")"""
assert OLD34 in s
s = s.replace(OLD34, NEW34, 1)

# ③ A35 遍历真语料
OLD35 = """  // 11 屏：每个屏的每个盒都是 prog 0
  let names = [
    "01_login", "02_product_list", "03_detail", "04_cart", "05_checkout", "06_profile",
    "07_settings", "08_orders", "09_search", "10_feed", "11_onboarding",
  ]
  for name in names {
    let doc = lumen_render(m2n_screen(name))
    let boxes = count_of(doc, "\\"kind\\":\\"")
    let zero = count_of(doc, "\\"prog\\":0}")
    assert_true(boxes > 0)
    assert_eq(zero, boxes)
  }"""
NEW35 = """  // 11 屏：每个屏的每个盒都是 prog 0（屏名从语料里取，不硬编码）
  let mut screens = 0
  for pair in @lib.corpus() {
    let mut src2 = ""
    let mut head = true
    for line in pair.1 {
      if !head {
        src2 = src2 + "\\n"
      }
      head = false
      src2 = src2 + line
    }
    let doc = lumen_render(src2)
    let boxes = count_of(doc, "\\"kind\\":\\"")
    let zero = count_of(doc, "\\"prog\\":0}")
    assert_true(boxes > 0)
    assert_eq(zero, boxes)
    screens = screens + 1
  }
  assert_eq(screens, 11)"""
assert OLD35 in s
s = s.replace(OLD35, NEW35, 1)

# m2n_screen 不再被用 → 删掉（避免未使用告警）
OLD_HELP = """///|
/// 一个屏的源码（按名字从库内语料取，不另抄一份）。
fn m2n_screen(name : String) -> String {
  let mut out = ""
  for s in @lib.corpus() {
    if s.0 == name {
      let mut head = true
      for line in s.1 {
        if !head {
          out = out + "\\n"
        }
        head = false
        out = out + line
      }
    }
  }
  out
}

"""
assert OLD_HELP in s
s = s.replace(OLD_HELP, "", 1)
io.open(API, "w", encoding="utf-8", newline="\n").write(s)
print("m2n_wbtest.mbt 修完")

# ④ 旧用例的盒尾切片：prog 追加在末尾
for path, pairs in {
    r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2l_wbtest.mbt": [
        ('"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":true}"', '"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":true,\\"prog\\":0}"'),
        ('"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":false}"', '"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":false,\\"prog\\":0}"'),
    ],
    r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2k_wbtest.mbt": [
        ('"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":true}"', '"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":true,\\"prog\\":0}"'),
        ('"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":false}"', '"\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":false,\\"prog\\":0}"'),
    ],
}.items():
    t = io.open(path, encoding="utf-8").read()
    c = 0
    for a, b in pairs:
        c += t.count(a)
        t = t.replace(a, b)
    io.open(path, "w", encoding="utf-8", newline="\n").write(t)
    print(path.split("\\")[-1], "替换", c, "处")
