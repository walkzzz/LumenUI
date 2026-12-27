///|
/// M2-AQ：**嵌套滚动**（ScrollView 套 ScrollView）在库侧的判据（S10–S13）。
///
/// 为什么这一段必须新开一组用例，而不是往 S05–S09 后面再接：
/// M2-AP 判的是「一层滚动，偏移能不能被观测到」；嵌套之后多出来的是**两个视口的求交**
/// ——外层视口切掉一层、内层视口再切一层，任何一个盒的可见性都是两层条件的合取。
/// 盒层（本文件）与像素层（`check_paint` P126/P127）判的是同一件事的两个面：
/// 盒层证明「几何算对了」，像素层证明「绘制真的照几何裁了」。只有盒层绿，
/// 恰好是 M2-AQ 开头那个状态：盒表全对、画面仍溢出 12px。
///
/// 样本**内联**，不进 `corpus()`：加第 13 屏会让 284 项 api 与 131 项 paint 的基线全漂，
/// 而这一段要的形状只有一个（两层视口同时有偏移）。屏形与 `check_paint.NEST_SRC` 逐字一致：
/// `outer` h=220（内容 = `inner` 80 + `o1..o6` 6×48 = 368，max 148），
/// `inner` h=80（内容 = `t1..t3` 3×48 = 144，max 64）。
fn nest_src() -> Array[String] {
  [
    "Column { id: \"root\", spacing: 0, padding: 12 }",
    "ScrollView { id: \"outer\", parent_id: \"root\", height: 220, padding: 0, direction: Vertical, scrollbar: Auto }",
    "ScrollView { id: \"inner\", parent_id: \"outer\", height: 80, padding: 0, direction: Vertical, scrollbar: Auto }",
    "ListTile { id: \"t1\", parent_id: \"inner\", title: \"内层 1\", trailing: \">\" }",
    "ListTile { id: \"t2\", parent_id: \"inner\", title: \"内层 2\", trailing: \">\" }",
    "ListTile { id: \"t3\", parent_id: \"inner\", title: \"内层 3\", trailing: \">\" }",
    "ListTile { id: \"o1\", parent_id: \"outer\", title: \"外层 1\", trailing: \">\" }",
    "ListTile { id: \"o2\", parent_id: \"outer\", title: \"外层 2\", trailing: \">\" }",
    "ListTile { id: \"o3\", parent_id: \"outer\", title: \"外层 3\", trailing: \">\" }",
    "ListTile { id: \"o4\", parent_id: \"outer\", title: \"外层 4\", trailing: \">\" }",
    "ListTile { id: \"o5\", parent_id: \"outer\", title: \"外层 5\", trailing: \">\" }",
    "ListTile { id: \"o6\", parent_id: \"outer\", title: \"外层 6\", trailing: \">\" }",
  ]
}

///|
/// S10 复合偏移相加：内层盒的位移 = 所有滚动祖先偏移之和，且容器自己不动。
/// 防的假绿：只减最近一层——`both` 时 t3 会停在 60 而不是 0，内层像「滚了一半」。
/// 也防「容器跟着搬」：`outer` 的 y 恒为 12，滚的是内容不是容器。
test "S10 复合偏移相加（outer60+inner48 → t3 0）" {
  let base = layout_screen(mount_nodes(nest_src()))
  assert_eq(ap_y_of(base, "t3"), 108)
  let o = apply_scroll(base, [("outer", 60)])
  assert_eq(ap_y_of(o, "t3"), 48)
  let i = apply_scroll(base, [("inner", 48)])
  assert_eq(ap_y_of(i, "t3"), 60)
  let both = apply_scroll(base, [("outer", 60), ("inner", 48)])
  assert_eq(ap_y_of(both, "t3"), 0)
  // 容器不动：outer 恒 12；inner 只被 outer 带（它自己滚，不会搬自己）
  for s in [[], [("outer", 60)], [("inner", 48)], [("outer", 60), ("inner", 48)]] {
    let r = apply_scroll(base, s)
    assert_eq(ap_y_of(r, "outer"), 12)
  }
  assert_eq(ap_y_of(both, "inner"), -48)
  assert_eq(ap_y_of(i, "inner"), 12)
  // 外层子盒只吃外层偏移，内层偏移不许漏到它们身上
  assert_eq(ap_y_of(base, "o1"), 92)
  assert_eq(ap_y_of(both, "o1"), 32)
}

///|
/// S11 钳位各算各的：每层的 max 只由「本层内容高 − 本层视口高」决定。
/// 防的假绿：拿最外层的内容高给内层钳（内层的 999 会钳到 148 而不是 64），
/// 或拿内层的 max 去限制外层（外层滚不到底，最后 84px 永远看不见）。
test "S11 钳位独立（outer→148、inner→64）" {
  let base = layout_screen(mount_nodes(nest_src()))
  let co = clamp_scroll(base, [("outer", 999)])
  assert_eq(co.length(), 1)
  assert_eq(co[0].0, "outer")
  assert_eq(co[0].1, 148)
  let ci = clamp_scroll(base, [("inner", 999)])
  assert_eq(ci.length(), 1)
  assert_eq(ci[0].0, "inner")
  assert_eq(ci[0].1, 64)
  // 钳到上限之后：外层滚到底把 inner 带到 -136；内层钳位不动外层的子盒
  let bo = apply_scroll(base, co)
  assert_eq(ap_y_of(bo, "inner"), -136)
  assert_eq(ap_y_of(bo, "o1"), -56)
  let bi = apply_scroll(base, ci)
  assert_eq(ap_y_of(bi, "inner"), 12)
  assert_eq(ap_y_of(bi, "o1"), 92)
  assert_eq(ap_y_of(bi, "t1"), -52)
  // 两层同时给超限值：各钳各的，不是「外层钳完再喂给内层」
  // t1 = 12 − 148 − 64 = −200（不是 −136−52：−136 是 inner 盒被外层带到的位置，t1 还要再吃内层的 64）
  let cb = clamp_scroll(base, [("outer", 999), ("inner", 999)])
  assert_eq(cb.length(), 2)
  let bb = apply_scroll(base, cb)
  assert_eq(ap_y_of(bb, "t1"), -200)
}

///|
/// S12 可见性是**逐层合取**：内层视口与盒相交、外层视口也得相交，缺一层就不可见。
/// 防的假绿：只看最内层——`both` 时 t2（-48..0）在内层视口（-48..32）里，
/// 但整个落在外层视口（12..232）之上，只看内层会判 true，画面就在 root padding 上画出东西。
/// 同时判 `off` 时 t3 为 false：无偏移时它滚出内层视口——逐层判不能把「本来就不可见」的判松。
test "S12 逐层 vis（both 时 t2 不可见、t3 可见）" {
  let base = layout_screen(mount_nodes(nest_src()))
  let both = apply_scroll(base, [("outer", 60), ("inner", 48)])
  assert_eq(ap_vis_of(both, "t1"), false)
  assert_eq(ap_vis_of(both, "t2"), false)
  assert_eq(ap_vis_of(both, "t3"), true)
  assert_eq(ap_vis_of(both, "o1"), true)
  let off = apply_scroll(base, [])
  assert_eq(ap_vis_of(off, "t1"), true)
  assert_eq(ap_vis_of(off, "t3"), false)
  // 只滚外层：t2 落 0..48，外层视口内（12..232）交 12..48 → true；
  // t1 落 -48..0 与内层视口（-48..32）交、与外层视口不交 → false
  let o = apply_scroll(base, [("outer", 60)])
  assert_eq(ap_vis_of(o, "t2"), true)
  assert_eq(ap_vis_of(o, "t1"), false)
}

///|
/// S13 `clip` 仍记**最近**滚动祖先（单值不变），且偏移 0 与空表逐字节相同。
/// 这是 M2-AQ 的 D1：不为了嵌套往盒表加第二个 clip 字段——外层由 `parent` 链推得，
/// 既有字段说得出的不加新字段。绘制侧就是沿这条链逐层求交的（`clipRectOf`/`clip_rect`）。
/// 防的假绿：把 clip 改成拼接串（"inner>outer"）——宿主按 id 查盒时会全部 miss。
test "S13 clip 仍最内层、0==空" {
  let base = layout_screen(mount_nodes(nest_src()))
  let both = apply_scroll(base, [("outer", 60), ("inner", 48)])
  for id in ["t1", "t2", "t3"] {
    assert_eq(ap_clip_of(both, id), "inner")
  }
  for id in ["o1", "o2", "o3", "o4", "o5", "o6"] {
    assert_eq(ap_clip_of(both, id), "outer")
  }
  // 滚动容器自己指向它的滚动祖先：inner 被 outer 裁，outer 谁也不裁
  assert_eq(ap_clip_of(both, "inner"), "outer")
  assert_eq(ap_clip_of(both, "outer"), "")
  let zero = apply_scroll(base, [("outer", 0), ("inner", 0)])
  let none = apply_scroll(base, [])
  assert_eq(layout_json(zero), layout_json(none))
  assert_true(layout_json(both) != layout_json(none))
}
