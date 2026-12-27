///|
/// M2-AR：**滚动条**在库侧的判据（S14–S18）。
///
/// 为什么单独一组：M2-AP/M2-AQ 判的是「内容在视口里怎么移、怎么被裁」，
/// 这一组判的是**视口自己的装饰**——条不是布局节点（规格卡 D1），它不进布局树、
/// 不参与 sizeof/命中/clip 链，只以三个字段 `bar`/`barY`/`barH` 挂在 ScrollView 盒上。
/// 盒层（本文件）证明「几何算对了」，像素层（`check_paint` P128/P129）证明「两个后端都照几何画了」。
/// 缺任一面都是 M2-AR 开头那个状态：契约里 37 个字段、屏幕上一条都没有。
///
/// 样本内联，不进 `corpus()`（理由与 M2-AQ 一字不差：加第 13 屏会让 297 项 api
/// 与 136 项 paint 的基线全漂）。屏形与 `check_paint.BAR_SRC` 逐字一致：
/// `Column padding 12` + `ScrollView h=120` + 12 行 `Text size 14`，
/// 内容 228、max 108、thumbH = 120²/(120+108) = 63.16 → half-up 63。
fn bar_src(bar : String) -> Array[String] {
  // 一行必须是一个数组元素：`mount_nodes` 按行解析，拆成两个元素就等于把 `}` 挪到下一行。
  let tail = if bar == "" { "" } else { ", scrollbar: " + bar }
  let v : Array[String] = [
    "Column { id: \"root\", spacing: 0, padding: 12 }",
    "ScrollView { id: \"bar\", parent_id: \"root\", height: 120, padding: 0, direction: Vertical" +
    tail +
    " }",
  ]
  let mut i = 1
  while i <= 12 {
    v.push("Text { id: \"b" + i.to_string() + "\", parent_id: \"bar\", text: \"行 " + i.to_string() + "\", size: 14 }")
    i = i + 1
  }
  v
}

///|
/// 取一个盒（样本里 id 唯一；找不到就退回第一个，让断言报真实值而不是崩）。
fn bar_box(bs : Array[Box], id : String) -> Box {
  let mut r = bs[0]
  for b in bs {
    if b.id == id {
      r = b
    }
  }
  r
}

///|
/// S14 缺省即 auto，且几何按比例：不写 `scrollbar` 与写 `Auto` 的盒表逐字节相同。
/// 防的假绿：把「不写」当成不画（那条声明在 schema 里本来就不存在，默认必须是 auto）。
test "S14 缺省即 auto（barY 0 / barH 63）" {
  let d = layout_screen(mount_nodes(bar_src("")))
  let a = layout_screen(mount_nodes(bar_src("Auto")))
  let bd = bar_box(apply_scroll(d, []), "bar")
  let ba = bar_box(apply_scroll(a, []), "bar")
  assert_eq(bd.bar, "auto")
  assert_eq(ba.bar, "auto")
  assert_eq(bd.barY, 0)
  assert_eq(bd.barH, 63)
  assert_eq(layout_json(apply_scroll(d, [])), layout_json(apply_scroll(a, [])))
}

///|
/// S15 偏移推条：`barY = half_up(off×(h−thumbH)/max)`，thumbH 恒 63。
/// 防的假绿：拿 `off` 直接当 barY（27 会读到 27 而不是 14）；
/// 也防「偏移一改条就变长」（barH 必须与 off 无关）。
/// 54 是本段的敏感点：54×57/108 = 28.5，half-up 必须给 29（E79 的 .5 分叉）。
test "S15 偏移推条（0/27/54 → 0/14/29）" {
  let base = layout_screen(mount_nodes(bar_src("Auto")))
  for pair in [(0, 0), (27, 14), (54, 29)] {
    let s = apply_scroll(base, [("bar", pair.0)])
    let b = bar_box(s, "bar")
    assert_eq(b.barY, pair.1)
    assert_eq(b.barH, 63)
    assert_eq(b.bar, "auto")
  }
}

///|
/// S16 满格 barY=57；且 `apply_scroll` **不**钳位（反向证据）。
/// 防的假绿：两个真源。钳位若在 `apply_scroll` 里也做一次，43c 的「999 → 68」就有两处实现，
/// 将来改一处不改另一处时，盒层与像素层会给出两个答案。off=999 时 barY=527 正是
/// 「钳位只在入口」的证据——这一条红，说明有人把钳位又搬进库里了。
test "S16 满格 57、库层不钳位（999 → 527 是入口的事）" {
  let base = layout_screen(mount_nodes(bar_src("Auto")))
  let m = bar_box(apply_scroll(base, [("bar", 108)]), "bar")
  assert_eq(m.barY, 57)
  assert_eq(m.barY + m.barH, 120)
  let k = bar_box(apply_scroll(base, [("bar", 999)]), "bar")
  assert_eq(k.barY, 527)
}

///|
/// S17 不画的两条路：内容不超（max=0）、声明 Hidden。两者都必须 bar=""、barY=0、barH=0。
/// 防的假绿：只在几何里判 max、不判声明（Hidden 会画出条），
/// 或只判声明、不判 max（不超的内容也挂一条永远不动的条）。
test "S17 不超与 Hidden 都不画" {
  let short : Array[String] = [
    "Column { id: \"root\", spacing: 0, padding: 12 }",
    "ScrollView { id: \"bar\", parent_id: \"root\", height: 120, padding: 0, direction: Vertical, scrollbar: Auto }",
    "Text { id: \"s1\", parent_id: \"bar\", text: \"一行\", size: 14 }",
  ]
  let s = bar_box(apply_scroll(layout_screen(mount_nodes(short)), []), "bar")
  assert_eq(s.bar, "")
  assert_eq(s.barY, 0)
  assert_eq(s.barH, 0)
  let h = bar_box(apply_scroll(layout_screen(mount_nodes(bar_src("Hidden"))), []), "bar")
  assert_eq(h.bar, "")
  assert_eq(h.barY, 0)
  assert_eq(h.barH, 0)
}

///|
/// S18 样式只换样式、几何不动；且粗细下限之上还有视口上限。
/// 防的假绿：把 `thin` 也算进几何（barY/barH 会跟着样式漂），
/// 或把 24 当绝对下限、把条画得比视口还高（vh=20 的样本：thumb 算 2 → 抬到 24 → 必须再钳回 20）。
test "S18 样式只换样式 + 视口上限钳回" {
  let base = layout_screen(mount_nodes(bar_src("Auto")))
  let t = bar_box(apply_scroll(layout_screen(mount_nodes(bar_src("Thin"))), [("bar", 27)]), "bar")
  let r = bar_box(apply_scroll(layout_screen(mount_nodes(bar_src("Rounded"))), [("bar", 27)]), "bar")
  let a = bar_box(apply_scroll(base, [("bar", 27)]), "bar")
  assert_eq(t.bar, "thin")
  assert_eq(r.bar, "rounded")
  assert_eq(t.barY, a.barY)
  assert_eq(r.barY, a.barY)
  assert_eq(t.barH, a.barH)
  assert_eq(r.barH, a.barH)
  // 小视口：h=20，20 行 Text（内容 200，max 180）→ thumb = 400/200 = 2 → 抬 24 → 钳回 20
  let small : Array[String] = [
    "Column { id: \"root\", spacing: 0, padding: 12 }",
    "ScrollView { id: \"bar\", parent_id: \"root\", height: 20, padding: 0, direction: Vertical, scrollbar: Auto }",
  ]
  let mut i = 1
  while i <= 20 {
    small.push("Text { id: \"s" + i.to_string() + "\", parent_id: \"bar\", text: \"行 " + i.to_string() + "\", size: 14 }")
    i = i + 1
  }
  let sb = bar_box(apply_scroll(layout_screen(mount_nodes(small)), []), "bar")
  assert_eq(sb.bar, "auto")
  assert_eq(sb.barH, 20)
  assert_eq(sb.barY, 0)
}
