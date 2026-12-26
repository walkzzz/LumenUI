///|
/// M2-X 跨边界用例：`Dialog.closable` 的合成 `Close` 盒 + 点叉的动作链 + 命中顺序。

///|
/// 小数解析：只处理 `-?\d+`（盒表里的坐标就是这个形状）。
/// 为什么要它：叉的坐标必须**从盒表读**，不许硬编码——E91 的纪律，
/// 钉死一个坐标等于把「叉落在哪」变成不可验证的常量。
fn m2x_int(s : String) -> Int {
  let mut n = 0
  let mut i = 0
  let mut neg = false
  while i < s.length() {
    let c = s[i]
    if i == 0 && c == 45 {
      neg = true
    } else if c >= 48 && c <= 57 {
      n = n * 10 + (c.to_int() - 48)
    }
    i = i + 1
  }
  if neg {
    -n
  } else {
    n
  }
}

///|
/// 取回包**顶层**字段的原始值（`id`/`kind`/`handler`/`action`/`state` 都在 boxes 之前）。
fn m2x_top(json : String, key : String) -> String {
  let start = idx_after(json, "\"" + key + "\":", 0)
  if start < 0 {
    return ""
  }
  let v0 = start + key.length() + 3
  if v0 >= json.length() {
    return ""
  }
  if json[v0] == 34 {
    let mut j = v0 + 1
    while j < json.length() && json[j] != 34 {
      j = j + 1
    }
    return json[v0 + 1:j].to_owned()
  }
  let mut j = v0
  while j < json.length() && json[j] != 44 && json[j] != 125 {
    j = j + 1
  }
  json[v0:j].to_owned()
}

///|
/// 叉的中心：从盒表读矩形再取中点（不硬编码坐标）
fn m2x_close_center(lay : String) -> (Int, Int) {
  let x = m2x_int(box_field(lay, "d__close", "x"))
  let y = m2x_int(box_field(lay, "d__close", "y"))
  let w = m2x_int(box_field(lay, "d__close", "w"))
  let h = m2x_int(box_field(lay, "d__close", "h"))
  (x + w / 2, y + h / 2)
}

///|
/// A131 点叉中心：`id` 是叉自己、`kind=="Close"`、`action` 是 Dialog 的 `on_close`
test "A131 点叉取到 Dialog 的 on_close" {
  let src = "Column { id: \"root\", width: 360, height: 400 }\n" +
    "Dialog { id: \"d\", parent_id: \"root\", title: \"删？\", closable: true, on_close: \"hide:d\" }\n"
  let lay = lumen_render(src)
  let (cx, cy) = m2x_close_center(lay)
  let out = lumen_dispatch(src, "", cx, cy)
  assert_eq(m2x_top(out, "id"), "d__close")
  assert_eq(m2x_top(out, "kind"), "Close")
  assert_eq(m2x_top(out, "action"), "hide:d")
  assert_eq(m2x_top(out, "handler"), "d__close")
  assert_true(out.contains("\"handled\":true"))
}

///|
/// A132 点叉之后对话框真的没了：`state.hidden` 含 `d`，盒表里不再有 `d`
test "A132 点叉把对话框关掉" {
  let src = "Column { id: \"root\", width: 360, height: 400 }\n" +
    "Dialog { id: \"d\", parent_id: \"root\", title: \"删？\", closable: true, on_close: \"hide:d\" }\n"
  let lay = lumen_render(src)
  let (cx, cy) = m2x_close_center(lay)
  let out = lumen_dispatch(src, "", cx, cy)
  assert_true(out.contains("hidden=d"))
  // 只看 boxes 段：回包**顶层**的 `"id":"d__close"` 是「谁被点了」，不是盒
  let bx = boxes_part(out)
  assert_eq(count_of(bx, "\"id\":\"d\",\"kind\""), 0)
  assert_eq(count_of(bx, "\"id\":\"d__close\""), 0)
}

///|
/// A133 有叉没 on_close：命中如实回 `hit:true`，但没人处理（不是错误）
test "A133 有叉但没有 on_close" {
  let src = "Column { id: \"root\", width: 360, height: 400 }\n" +
    "Dialog { id: \"d\", parent_id: \"root\", title: \"删？\", closable: true }\n"
  let lay = lumen_render(src)
  let (cx, cy) = m2x_close_center(lay)
  let out = lumen_dispatch(src, "", cx, cy)
  assert_true(out.contains("\"hit\":true"))
  assert_eq(m2x_top(out, "handler"), "")
  assert_eq(m2x_top(out, "action"), "")
  assert_true(out.contains("\"handled\":false"))
}

///|
/// A134 `on_close` 的裸词与带引号两种写法取到同一条 action（KBind 两条词法都收）。
///
/// 顺带钉一条边界事实：**裸词不能含冒号**——`on_close: hide:d` 会在词法层 E0
/// （`Unexpected token ':'`），因为 KBind 的裸词是标识符。所以想写动作就必须加引号。
/// 这条不是本段发明的语法，是既有 KBind 的口径；写进用例是因为
/// 「语料里的 on_close 到底该怎么写」是本段最容易写错的地方，而写错的后果是**静默不生效**。
test "A134 on_close 两种词法等价" {
  let a = "Column { id: \"root\", width: 360, height: 400 }\n" +
    "Dialog { id: \"d\", parent_id: \"root\", title: \"删？\", closable: true, on_close: close_me }\n"
  let b = "Column { id: \"root\", width: 360, height: 400 }\n" +
    "Dialog { id: \"d\", parent_id: \"root\", title: \"删？\", closable: true, on_close: \"close_me\" }\n"
  let la = lumen_render(a)
  let (ax, ay) = m2x_close_center(la)
  let oa = lumen_dispatch(a, "", ax, ay)
  let lb = lumen_render(b)
  let (bx, by) = m2x_close_center(lb)
  let ob = lumen_dispatch(b, "", bx, by)
  assert_eq(m2x_top(oa, "action"), "close_me")
  assert_eq(m2x_top(ob, "action"), "close_me")
  assert_eq(m2x_top(oa, "state"), m2x_top(ob, "state"))
  // 裸词带冒号：词法层就拒，节点根本不进表
  let bad = lumen_check(
    "Column { id: \"root\" }\n" +
    "Dialog { id: \"d\", parent_id: \"root\", closable: true, on_close: hide:d }\n",
  )
  assert_true(bad.contains("E0"))
}

///|
/// A139 `Close` 盒穿过边界：`kind/label/parent` 三个字段都能按盒取到
test "A139 Close 盒穿过边界" {
  let out = lumen_render(
    "Column { id: \"root\", width: 360 }\n" +
    "Dialog { id: \"d1\", parent_id: \"root\", title: \"甲\", closable: true }\n" +
    "Dialog { id: \"d2\", parent_id: \"root\", title: \"乙\" }\n",
  )
  assert_eq(box_field(out, "d1__close", "kind"), "Close")
  assert_eq(box_field(out, "d1__close", "label"), "×")
  assert_eq(box_field(out, "d1__close", "parent"), "d1")
  assert_eq(count_of(out, "\"id\":\"d2__close\""), 0)
}

///|
/// A140 覆盖层：点被对话框盖住的区域，命中的必须是对话框（E94 的端到端）
test "A140 覆盖区命中给对话框" {
  let src = "Stack { id: \"root\", width: 360, height: 136 }\n" +
    "Column { id: \"bg\", parent_id: \"root\", width: 360, height: 136 }\n" +
    "ListTile { id: \"row1\", parent_id: \"bg\", title: \"订单 #1\", width: 328 }\n" +
    "Dialog { id: \"confirm\", parent_id: \"root\", title: \"确认删除？\", closable: true, mask: true, height: 200, on_close: \"hide:confirm\" }\n"
  let out = lumen_hittest(src, 30, 20)
  assert_eq(m2x_top(out, "id"), "confirm")
}
