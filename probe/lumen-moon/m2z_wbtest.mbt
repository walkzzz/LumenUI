///|
/// M2-Z 白盒用例（lib）：`Tabs.count` → 第 30 字段 `tabs`、`Tabs.active` → 第 31 字段 `tab`；
/// 闸门新增 `E3` 跨字段约束（只对 `Tabs`）。
/// 规格卡 docs/规格卡-M2-Z-tabs.md §4.4；判据 E96（跨字段属闸门职责）。

///|
/// 一条 Tabs 屏：Column 里先一行 Text 再一条 Tabs
fn z_tabs_screen(extra : Array[(String, String)]) -> Array[Node] {
  let fields : Array[(String, String)] = []
  for p in extra {
    fields.push(p)
  }
  [
    mk("Column", "root", "", [("width", "360")]),
    mk("Text", "t", "root", [("text", "\"标签栏\"")]),
    mk("Tabs", "bar", "root", fields),
  ]
}

///|
/// A154：不写 `count` → `tabs == -1`、`tab == -1`（整条只有基线，1.27.0 像素零回归）。
test "A154 不写 count 两个哨兵" {
  let b = find_box(layout_screen(z_tabs_screen([])), "bar")
  assert_eq(b.tabs, -1)
  assert_eq(b.tab, -1)
}

///|
/// A155：`count: 4` → `tabs == 4`，且 `tab` **在布局核就解析成 0**（绘制层不兜底）。
/// 「有槽位就总得有一格亮」是语义，不是绘制层的缺省。
test "A155 count 写了 active 没写 → tab=0" {
  let b = find_box(layout_screen(z_tabs_screen([("count", "4")])), "bar")
  assert_eq(b.tabs, 4)
  assert_eq(b.tab, 0)
}

///|
/// A156：`count: 4, active: 2` → `4 / 2`。
test "A156 count + active 进盒" {
  let b = find_box(layout_screen(z_tabs_screen([("count", "4"), ("active", "2")])), "bar")
  assert_eq(b.tabs, 4)
  assert_eq(b.tab, 2)
}

///|
/// A157：非 `Tabs` 恒 `-1`——**绕过闸门直喂 `Node`**（同 A153 口径）。
/// 闸门会拒 `Text { count: 4 }`，所以这条只能从布局核这一层证明
/// 「`tabs_of` 真的判了 kind」，而不是靠闸门代劳。
test "A157 非 Tabs 直喂 count 仍是哨兵" {
  let ns = [
    mk("Column", "root", "", [("width", "360")]),
    mk("Text", "t", "root", [("text", "\"x\""), ("count", "4"), ("active", "2")]),
  ]
  let b = find_box(layout_screen(ns), "t")
  assert_eq(b.tabs, -1)
  assert_eq(b.tab, -1)
}

///|
/// A158：`count: 1` → `1 / 0`。下界那一格：没有分隔线（`count-1 = 0` 条），
/// 指示条盖满整条。与「不写」是两张不同的画，所以 `tabs` 不能给缺省 1。
test "A158 count=1 下界" {
  let b = find_box(layout_screen(z_tabs_screen([("count", "1")])), "bar")
  assert_eq(b.tabs, 1)
  assert_eq(b.tab, 0)
}

///|
/// A159：闸门 `E3` 第一条——**1.29.0 起撤销**（缺陷 D77）。
///
/// M2-Z 时这条是「写了 `active` 却没有 `count` → `E3`」。它错在拿**跨行事实**做
/// **单行判定**：单独一行 `Tabs { active: 0 }` 到底有没有段、有没有槽位，逐行阶段不知道。
/// 项目的 P8 铁律是「合法程序的每一行都必须能单行通过」——真实语料一写
/// `Tabs { active: 0 }`（段由子给出、不必写 `count`），这条就把合法程序拒掉了一行
/// （M2-AA 起点实测：逐行闸门 101/102）。规则本身是缺陷，不是语料的问题。
///
/// 现在 `active` 只跟**有效槽位数**比：有子 = 子数、无子 = `count`；
/// 两者都没有时 `active` 是无意义声明，不拒，盒表老实给 `-1`（没有槽位可指）。
test "A159 active 无 count 不拒（1.29.0 撤销，D77）" {
  let lines = ["Column { id: \"root\" }", "Tabs { id: \"bar\", parent_id: \"root\", active: 2 }"]
  let r = check_file(lines)
  assert_eq(r.rejected, 0)
  let mut has_e3 = false
  for d in r.diags {
    if d.code == "E3" {
      has_e3 = true
    }
  }
  assert_false(has_e3)
  // 不拒 ≠ 装作有槽位：两个字段仍是哨兵，绘制层据此只画底色与基线
  let b = find_box(layout_screen(r.nodes), "bar")
  assert_eq(b.tabs, -1)
  assert_eq(b.tab, -1)
}

///|
/// A160：闸门 `E3` 第二条——`active` 越界（`count: 2, active: 5`）。
/// 这是 1.27.0 的真缺口：两个值各自都在域内，闸门放过了（起点实测 §1.4）。
test "A160 active 越界 → E3" {
  let r = check_file([
    "Column { id: \"root\" }",
    "Tabs { id: \"bar\", parent_id: \"root\", count: 2, active: 5 }",
  ])
  assert_eq(r.rejected, 1)
  let mut hit = false
  for d in r.diags {
    if d.code == "E3" && d.msg.contains("越界") {
      hit = true
    }
  }
  assert_true(hit)
}

///|
/// A161：合法组合不被误伤（`count: 2, active: 1`），且非 Tabs 不受这条规则影响。
test "A161 合法组合不拒" {
  let ok = check_file([
    "Column { id: \"root\" }",
    "Tabs { id: \"bar\", parent_id: \"root\", count: 2, active: 1 }",
  ])
  assert_eq(ok.rejected, 0)
  // 边界：`active` 恰好等于 `count-1`（最后一格）也要过
  let edge = check_file([
    "Column { id: \"root\" }",
    "Tabs { id: \"bar\", parent_id: \"root\", count: 6, active: 5 }",
  ])
  assert_eq(edge.rejected, 0)
  // 值域错只报 E1b，不叠加 E3（一条坏值一个错）
  let bad = check_file([
    "Column { id: \"root\" }",
    "Tabs { id: \"bar\", parent_id: \"root\", count: 2, active: 33 }",
  ])
  assert_eq(bad.rejected, 1)
  let mut e3 = 0
  for d in bad.diags {
    if d.code == "E3" {
      e3 = e3 + 1
    }
  }
  assert_eq(e3, 0)
}
