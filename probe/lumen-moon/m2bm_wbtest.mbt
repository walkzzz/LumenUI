///|
/// M2-BM：`Avatar.shape` 落地（Circle/Rounded/Square → 第 41 盒字段 `shape` → 两侧绘制）。
/// 判据见 docs/规格卡-M2-BM-avatar-shape.md 与 docs/准出判据.md E138。
fn m2bm_nodes(extra : String) -> Array[Node] {
  mount_nodes([
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Avatar { id: \"av\", parent_id: \"root\", src: \"a.png\", size: 64" + extra + " }",
    "Image { id: \"im\", parent_id: \"root\", src: \"b.png\", width: Px(32), height: Px(32) }",
    "Text { id: \"t\", parent_id: \"root\", text: \"x\" }",
  ])
}

///|
fn m2bm_find(boxes : Array[Box], id : String) -> Box? {
  for b in boxes {
    if b.id == id {
      return Some(b)
    }
  }
  None
}

///|
test "S66 Avatar.shape 四态进盒：不写空串 / Circle→circle / Rounded→rounded / Square→square；非 Avatar 恒空；几何与其它字段相同" {
  let base_boxes = layout_screen(m2bm_nodes(""))
  let base_av = match m2bm_find(base_boxes, "av") {
    Some(b) => b
    None => fail("missing av")
  }
  assert_eq(base_av.shape, "")
  // 非 Avatar 恒空串（Column/Image/Text 都不该带 shape）
  for id in ["root", "im", "t"] {
    let b = match m2bm_find(base_boxes, id) {
      Some(v) => v
      None => fail("missing " + id)
    }
    assert_eq(b.shape, "")
  }
  // 四态精确投影（含显式 Circle 与不写可区分）
  let cases = [
    ("", ""),
    (", shape: Circle", "circle"),
    (", shape: Rounded", "rounded"),
    (", shape: Square", "square"),
  ]
  for item in cases {
    let (extra, want) = item
    let boxes = layout_screen(m2bm_nodes(extra))
    let av = match m2bm_find(boxes, "av") {
      Some(b) => b
      None => fail("missing av " + extra)
    }
    assert_eq(av.shape, want)
    // 纯绘制位：几何与其它可观察字段逐项相同
    assert_eq(av.x, base_av.x)
    assert_eq(av.y, base_av.y)
    assert_eq(av.w, base_av.w)
    assert_eq(av.h, base_av.h)
    assert_eq(av.kind, base_av.kind)
    assert_eq(av.src, base_av.src)
    assert_eq(av.size, base_av.size)
    assert_eq(av.vis, base_av.vis)
    assert_eq(av.sel, base_av.sel)
    assert_eq(av.en, base_av.en)
    // 其它盒也不受 Avatar.shape 影响
    for id in ["root", "im", "t"] {
      let a = match m2bm_find(boxes, id) {
        Some(v) => v
        None => fail("missing " + id)
      }
      let b = match m2bm_find(base_boxes, id) {
        Some(v) => v
        None => fail("missing base " + id)
      }
      assert_eq(a.x, b.x)
      assert_eq(a.y, b.y)
      assert_eq(a.w, b.w)
      assert_eq(a.h, b.h)
      assert_eq(a.shape, b.shape)
    }
  }
  // 盒 JSON 键序：`shape` 在 `pr` 之后收尾；盒里只出现小写值，不出现声明名
  let doc = layout_json(layout_screen(m2bm_nodes(", shape: Rounded")))
  assert_true(doc.contains("\"pr\":false,\"shape\":\"rounded\"}"))
  assert_true(!doc.contains("\"shape\":\"Rounded\""))
  assert_true(!doc.contains("Circle") && !doc.contains("Square"))
}
