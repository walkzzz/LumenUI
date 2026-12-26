///|
/// M2-S `Text.weight` 与 `Text.color`。规格卡：docs/规格卡-M2-S-text-weight-color.md
///
/// 要钉的事实：字重与色**是盒表的事实**（`wt` / `ink` 进盒），不是绘制层自己去声明里翻。
/// 第一批只用「比较两屏盒 JSON」的行为断言（不引用新字段），先红是真断言失败。

///|
fn m2s_boxes(lines : Array[String]) -> Array[Box] {
  layout_screen(check_file(lines).nodes)
}

///|
fn m2s_box(boxes : Array[Box], id : String) -> Box {
  for b in boxes {
    if b.id == id {
      return b
    }
  }
  abort("m2s_box 找不到 " + id + "；盒数 " + boxes.length().to_string())
}

///|
fn m2s_src(extra : String) -> Array[String] {
  [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Text { id: \"t\", parent_id: \"root\", text: \"文字\", size: 16" + extra + " }",
  ]
}

///|
fn m2s_doc(extra : String) -> String {
  layout_json(m2s_boxes(m2s_src(extra)), )
}

///|
/// A68 `color` 必须进盒：写了色的盒与没写的盒不可能逐字节相同。
test "A68 color 必须进盒" {
  let base = m2s_doc("")
  assert_true(base != m2s_doc(", color: Rgb(214, 48, 49)"))
  assert_true(base != m2s_doc(", color: Named(\"error\")"))
}

///|
/// A69 `weight` 必须进盒：700 与不写必须可区分。
test "A69 weight 必须进盒" {
  assert_true(m2s_doc("") != m2s_doc(", weight: 700"))
}

///|
/// A70 不写 = 哨兵：`wt=0`、`ink=""`（绘制层据此回落 400 / 缺省墨色）。
test "A70 没写就是哨兵值" {
  let b = m2s_box(m2s_boxes(m2s_src("")), "t")
  assert_eq(b.wt, 0)
  assert_eq(b.ink, "")
}

///|
/// A71 字重原样进盒：`700` 是 700，`400` 是 400——两者都与「没写」（0）可区分。
test "A71 weight 原样进盒" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", weight: 700")), "t").wt, 700)
  assert_eq(m2s_box(m2s_boxes(m2s_src(", weight: 400")), "t").wt, 400)
  assert_true(m2s_doc(", weight: 400") != m2s_doc(""))
}

///|
/// A72 named 色在库侧解析成具体值（E87）：盒里只出现 `#rrggbb`，不出现声明名。
test "A72 Named 解析成十六进制" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Named(\"error\")")), "t").ink, "#dc2626")
  assert_eq(
    m2s_box(m2s_boxes(m2s_src(", color: Named(\"on_surface_variant\")")), "t").ink,
    "#6b7280",
  )
}

///|
/// A73 未知 named：**M2-V 起被闸门拒**（改前是「静默回落空串」）。
/// 为什么改：静默回落等于「支持这个颜色」的承诺被悄悄撤回——声明照旧通过、照旧不生效、
/// 照旧不报错，那正是本项目最贵的一类缺陷（闸门认、链路不认），而且这一条是我们自己造的。
/// 函数级仍不猜（`ink_of_raw` 返回空串），那是「拿到一个字符串怎么解析」，与「这个声明合不合法」两层。
test "A73 未知 named 被闸门拒" {
  let d = check_file(m2s_src(", color: Named(\"nope\")")).diags
  assert_true(d.length() > 0)
  let mut hit = false
  for x in d {
    if x.msg.contains("色板") {
      hit = true
    }
  }
  assert_true(hit)
}

///|
/// A74 Rgb 通道顺序与补零：`Rgb(214, 48, 49)` → `#d63031`（48 = 0x30 要补前导零）。
test "A74 Rgb 解析" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgb(214, 48, 49)")), "t").ink, "#d63031")
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgb(0, 0, 0)")), "t").ink, "#000000")
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgb(255, 255, 255)")), "t").ink, "#ffffff")
}

///|
/// A75 Rgba 取前三通道（透明度不进盒：盒只描述「什么色」，不描述叠色）。
test "A75 Rgba 取前三通道" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgba(214, 48, 49, 0.5)")), "t").ink, "#d63031")
}

///|
/// A76 带引号的色值：合法 `#rrggbb` 原样，其它形态一律空串（不猜）。
test "A76 引号色值" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: \"#d63031\"")), "t").ink, "#d63031")
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: \"red\"")), "t").ink, "")
}

///|
/// A77 颜色与字重都不改几何：只影响绘制。
test "A77 颜色与字重不改几何" {
  let a = m2s_box(m2s_boxes(m2s_src(", color: Rgb(1, 2, 3), weight: 700")), "t")
  let b = m2s_box(m2s_boxes(m2s_src("")), "t")
  assert_eq(a.x, b.x)
  assert_eq(a.y, b.y)
  assert_eq(a.w, b.w)
  assert_eq(a.h, b.h)
}

///|
/// A78 盒 JSON 键序：size → wt → ink（三者相邻，都是「这行字长什么样」）。
test "A78 盒 JSON 键序 size→wt→ink" {
  let js = m2s_doc(", weight: 700, color: Rgb(214, 48, 49)")
  assert_true(js.contains("\"size\":16,\"wt\":700,\"ink\":\"#d63031\",\"sel\":"))
}

///|
/// A79 非 Text 组件恒哨兵：`ListTile` 即使（非法地）带 color/weight 也不会带出来。
/// 闸门本会拒非法字段，这里用合法声明确认「其它组件不吃这两个字段」。
test "A79 非 Text 恒哨兵" {
  let b = m2s_box(
    m2s_boxes([
      "Column { id: \"root\", padding: 16 }",
      "ListTile { id: \"t\", parent_id: \"root\", title: \"主行\" }",
    ]),
    "t",
  )
  assert_eq(b.wt, 0)
  assert_eq(b.ink, "")
}


///|
/// A80 `color: ""` —— 空串按「没写」处理，不是「涂成黑色」。
test "A80 空串 color 回落" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: \"\"")), "t").ink, "")
}

///|
/// A81 `Named` 不带引号 —— 解不出名字就不猜。
/// 这种写法**闸门会拒**，所以造不出声明，只能在函数级钉（`color: Named` 是格式错误输入，
/// 库侧仍不许崩、不许编一个颜色出来）。
test "A81 Named 无引号回落" {
  assert_eq(ink_of_raw("Named"), "")
  assert_eq(ink_of_raw("Named()"), "")
  assert_eq(ink_of_raw("Rgb("), "")
}

///|
/// A82 引号里但长度不对（`"#fff"` 三位）—— 只认 `#rrggbb`，不做三位展开。
test "A82 三位色值不展开" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: \"#fff\"")), "t").ink, "")
}

///|
/// A83 `Rgb(1, 2)` 通道不足 —— 回落空串，不拿缺的通道当 0 补。
test "A83 Rgb 通道不足回落" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgb(1, 2)")), "t").ink, "")
}

///|
/// A84 `Rgb(x, y, z)` 非整数 —— 解不出就不猜。
test "A84 Rgb 非整数回落" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgb(x, y, z)")), "t").ink, "")
}

///|
/// A85 越界通道钳到 0..255 —— 这是 DEFECT 而不是报错：宿主传越界值也要出一张能看的图。
/// `-8 → 00`、`300 → ff`、`42 → 2a`。
test "A85 越界通道钳位" {
  assert_eq(m2s_box(m2s_boxes(m2s_src(", color: Rgb(-8, 300, 42)")), "t").ink, "#00ff2a")
}
