///|
/// M2-AP：滚动偏移在**库侧**的判据（S05–S09）。
///
/// 为什么在库侧再判一遍（check_api §41 已经在 JS 侧判过同一件事）：
/// 偏移是「状态 → clamp → apply_scroll → mark_view」四步，JS 侧只能看见两头。
/// 库侧用例能在每一步之间停下来取值——这是 `E103/E109` 之后定下的分工：
/// **同一条规则在两面各判一次，才叫「同一份实现」；两面各判一次叫「两份实现各自对」**。
///
/// 语料取自 `corpus()`（10_feed），不另抄一份源文本：抄一份就等于让判据盯着一份
/// 可能与真相漂移的样本（M2-AN 的 40k 样本分裂就是这么来的）。
///
/// **一个必须记住的前提**：`layout_screen` 只算几何——`vis` 全 true、`clip` 全空。
/// 裁剪与可见性是 `apply_scroll` 的职责（即使偏移全 0 也要过它，见 `cmd/web/main.mbt` 的注释）。
/// 所以下面所有「可见性 / clip」断言都建立在 `apply_scroll(base, …)` 之上，
/// 而不是 `layout_screen` 的裸输出——S07/S08 首版就是拿裸输出判的，两条全红（B1）。
fn ap_feed_src() -> Array[String] {
  for s in corpus() {
    if s.0 == "10_feed" {
      return s.1
    }
  }
  []
}

///|
fn ap_y_of(boxes : Array[Box], id : String) -> Int {
  for b in boxes {
    if b.id == id {
      return b.y
    }
  }
  -99999
}

///|
fn ap_vis_of(boxes : Array[Box], id : String) -> Bool {
  for b in boxes {
    if b.id == id {
      return b.vis
    }
  }
  false
}

///|
fn ap_clip_of(boxes : Array[Box], id : String) -> String {
  for b in boxes {
    if b.id == id {
      return b.clip
    }
  }
  "<missing>"
}

///|
fn ap_vis_kids(boxes : Array[Box]) -> Int {
  let mut n = 0
  for b in boxes {
    if b.parent == "feed" && b.vis {
      n = n + 1
    }
  }
  n
}

///|
/// S05 偏移落到子盒：Δ 精确等于请求值，且**不是**「只改容器」。
/// 防的假绿：只改 ScrollView 自己的 y —— 容器动了、内容没动，肉眼像「容器在滚」，其实是整个容器搬家。
test "S05 偏移精确落到子盒（Δ=68）" {
  let base = layout_screen(mount_nodes(ap_feed_src()))
  let on = apply_scroll(base, [("feed", 68)])
  assert_eq(ap_y_of(base, "f1"), 12)
  assert_eq(ap_y_of(on, "f1"), -56)
  assert_eq(ap_y_of(base, "f3"), 108)
  assert_eq(ap_y_of(on, "f3"), 40)
  // 容器自己**不动**：滚动是内容在视口里移动，不是容器位移
  assert_eq(ap_y_of(base, "feed"), 12)
  assert_eq(ap_y_of(on, "feed"), 12)
}

///|
/// S06 钳位上界 = 内容高 − 视口高（6×48=288 − 220 = 68）。
/// 必须判 999 而不是只判 68：钳位是唯一有边界的分支，只给中间值取样时它永远不可达
/// （M2-AM 抽稀 step>1 白验一轮的同一课）。
test "S06 钳位上界 68（999 → 68）" {
  let base = layout_screen(mount_nodes(ap_feed_src()))
  let clamped = clamp_scroll(base, [("feed", 999)])
  assert_eq(clamped.length(), 1)
  assert_eq(clamped[0].0, "feed")
  assert_eq(clamped[0].1, 68)
  // 负偏移钳到 0，且「0 不写进状态」——回顶等于这一项消失
  assert_eq(clamp_scroll(base, [("feed", -40)]).length(), 0)
  assert_eq(clamp_scroll(base, [("feed", 0)]).length(), 0)
  // 不存在的 id 直接丢（脏数据不当真）
  assert_eq(clamp_scroll(base, [("nope", 20)]).length(), 0)
  // 钳位之后落到盒上的位移也必须正好是 68（钳位与位移两条链路不能各算各的）
  let on = apply_scroll(base, clamp_scroll(base, [("feed", 999)]))
  assert_eq(ap_y_of(on, "f1"), -56)
}

///|
/// S07 可见性按「与视口有正面积交集」判（半开区间的等价说法）。
/// 无偏移：f1 在 12..60 内、f6 在 252..300 全在视口 12..232 之外 → f1 可见、f6 不可见。
/// 偏移 68：f1 落到 −56..−8 全在外 → 不可见；f6 落到 184..232，与视口相交 48 → 可见。
/// 偏移 28：f1 落到 −16..32，仍与视口相交 → 六个全可见（这一档证明「不是一到 68 就整体翻转」）。
test "S07 可见性翻转（f1 滚出、f6 滚入、28 时六个全在）" {
  let base = layout_screen(mount_nodes(ap_feed_src()))
  let off = apply_scroll(base, [])
  assert_eq(ap_vis_of(off, "f1"), true)
  assert_eq(ap_vis_of(off, "f6"), false)
  assert_eq(ap_vis_kids(off), 5)
  let on = apply_scroll(base, [("feed", 68)])
  assert_eq(ap_vis_of(on, "f1"), false)
  assert_eq(ap_vis_of(on, "f6"), true)
  assert_eq(ap_vis_kids(on), 5)
  let mid = apply_scroll(base, [("feed", 28)])
  assert_eq(ap_vis_kids(mid), 6)
}

///|
/// S08 clip 指最内层滚动祖先（每个子盒的 clip 都必须是 feed）。
/// 防的假绿：clip 为空串时观测侧的采样区退化成「整块画布」，
/// 滚出视口的盒会读到邻居或底色（M2-AG 的 f5/f6 就是这么读出 0.019 的假数）。
/// 注意：这条**在偏移 0 时也成立**——clip 是几何的一部分，不是「滚了才有」。
test "S08 clip 指向滚动祖先 feed（含偏移 0）" {
  let base = layout_screen(mount_nodes(ap_feed_src()))
  let off = apply_scroll(base, [])
  let on = apply_scroll(base, [("feed", 68)])
  for id in ["f1", "f2", "f3", "f4", "f5", "f6"] {
    assert_eq(ap_clip_of(off, id), "feed")
    assert_eq(ap_clip_of(on, id), "feed")
  }
  // 容器自己不在任何滚动祖先里
  assert_eq(ap_clip_of(on, "feed"), "")
}

///|
/// S09 偏移 0 与「空偏移表」逐字节相同（两者都要过 apply_scroll）。
/// 防的假绿：把 0 当成一个「隐式偏移」写进盒表——那会让「回顶」与「从未滚动」
/// 在盒层不可区分，宿主就无法用「盒表是否变化」判断要不要重绘。
/// 首版拿 `layout_screen` 的裸输出当「空偏移」参照，必然不等（裸输出没有 clip）——B2。
test "S09 偏移 0 == 空偏移表，且与 68 不同" {
  let base = layout_screen(mount_nodes(ap_feed_src()))
  let zero = apply_scroll(base, [("feed", 0)])
  let none = apply_scroll(base, [])
  assert_eq(layout_json(zero), layout_json(none))
  let on = apply_scroll(base, [("feed", 68)])
  assert_true(layout_json(on) != layout_json(none))
}
