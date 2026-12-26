///|
/// M2-F 显隐语义（API 层）。规格卡：docs/规格卡-M2-F-显隐语义.md
/// 库包侧已由 S14/S15 钉住；这里钉「宿主真正看到的回包」——handled 不许骗人、盒表要真的变。

///|
fn m2f_src() -> String {
  "Column { id: \"root\", spacing: 8, width: Pct(100) }\nCard { id: \"card\", parent_id: \"root\", height: 80 }\nText { id: \"title\", parent_id: \"card\", text: \"标题\" }\nText { id: \"body\", parent_id: \"card\", text: \"正文\" }\nButton { id: \"hideCard\", parent_id: \"root\", height: 40, label: \"藏卡\", on_tap: \"hide:card\" }\nButton { id: \"showBody\", parent_id: \"root\", height: 40, label: \"显正文\", on_tap: \"show:body\" }\nButton { id: \"showNowhere\", parent_id: \"root\", height: 40, label: \"显幽灵\", on_tap: \"show:nowhere\" }"
}

///|
/// 按**给定 hidden** 算中心点。center_of 用的是无状态布局；本组实验里点了 hide 之后
/// 版面会变（少一块），拿初态坐标去点必然点偏——M2-F 自己踩过一次。
fn m2f_center(src : String, hidden : Array[String], id : String) -> (Int, Int) {
  let lines : Array[String] = []
  for p in src.split("\n") {
    if p.length() > 0 {
      lines.push(p.to_string())
    }
  }
  let nodes = @lib.mount_nodes(lines)
  for b in @lib.layout_screen(@lib.filter_hidden(nodes, hidden)) {
    if b.id == id {
      return (b.x + b.w / 2, b.y + b.h / 2)
    }
  }
  (-1, -1)
}

///|
/// A13 父被藏时点「显正文」：必须真的看见正文。这条是 M2-F 的动机用例——
/// 现状 handled=true 而盒表一字未变，用户点了没反应。
test "A13 show 被祖先挡住时连带显示祖先" {
  let src = m2f_src()
  let (bx, by) = m2f_center(src, ["card"], "showBody")
  // 初始：card 被藏
  let r = lumen_dispatch(src, "hidden=card", bx, by)
  assert_true(count_of(r, "\"handled\":true") == 1)
  // 整棵子树回来了（card/title/body 都出现）
  assert_eq(count_of(r, "\"id\":\"card\""), 1)
  assert_eq(count_of(r, "\"id\":\"title\""), 1)
  assert_eq(count_of(r, "\"id\":\"body\""), 1)
  // 状态里不再有 card —— 可回读自证
  assert_eq(count_of(r, "\"state\":\"\""), 1)
}

///|
/// A14 目标不存在：handled 必须 false，且同一动作串里的其它步也不许执行（原子性）。
test "A14 show 不存在的目标算走不通" {
  let src = m2f_src()
  let (bx, by) = center_of(src, "showNowhere")
  let r = lumen_dispatch(src, "hidden=card", bx, by)
  assert_eq(count_of(r, "\"handled\":false"), 1)
  assert_eq(count_of(r, "\"handled\":true"), 0)
  // 状态原样，card 还在藏
  assert_eq(count_of(r, "\"state\":\"hidden=card\""), 1)
  assert_eq(count_of(r, "\"id\":\"title\""), 0)
  // 原子性：hide:title;show:nowhere 整串不执行，title 不许被藏
  let src2 = "Column { id: \"root\" }\nCard { id: \"card\", parent_id: \"root\", height: 80 }\nText { id: \"title\", parent_id: \"card\", text: \"标题\" }\nButton { id: \"b\", parent_id: \"root\", height: 40, label: \"混\", on_tap: \"hide:title;show:nowhere\" }"
  let (cx, cy) = center_of(src2, "b")
  let r2 = lumen_dispatch(src2, "", cx, cy)
  assert_eq(count_of(r2, "\"handled\":false"), 1)
  assert_eq(count_of(r2, "\"state\":\"\""), 1)
  assert_eq(count_of(r2, "\"id\":\"title\""), 1)
}
