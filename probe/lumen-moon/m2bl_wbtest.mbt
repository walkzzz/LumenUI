///|
/// M2-BL：图形件颜色落地（`Divider.color` / `Icon.color` → `Box.ink` → 两侧绘制）。
/// 判据见 docs/规格卡-M2-BL-graphics-color.md 与 docs/准出判据.md E137。
fn m2bl_src(colored : Bool) -> Array[Node] {
  if colored {
    mount_nodes([
      "Column { id: \"root\", spacing: 8, padding: 12 }",
      "Divider { id: \"div\", parent_id: \"root\", thickness: 2, width: Px(120), color: Named(\"error\") }",
      "Icon { id: \"ic\", parent_id: \"root\", size: 24, color: Rgb(37, 99, 235) }",
      "Divider { id: \"plain\", parent_id: \"root\", thickness: 2, width: Px(120) }",
      "Icon { id: \"ic_plain\", parent_id: \"root\", size: 24 }",
      "Text { id: \"t\", parent_id: \"root\", text: \"x\", color: Named(\"primary\") }",
    ])
  } else {
    mount_nodes([
      "Column { id: \"root\", spacing: 8, padding: 12 }",
      "Divider { id: \"div\", parent_id: \"root\", thickness: 2, width: Px(120) }",
      "Icon { id: \"ic\", parent_id: \"root\", size: 24 }",
      "Divider { id: \"plain\", parent_id: \"root\", thickness: 2, width: Px(120) }",
      "Icon { id: \"ic_plain\", parent_id: \"root\", size: 24 }",
      "Text { id: \"t\", parent_id: \"root\", text: \"x\" }",
    ])
  }
}

///|
fn m2bl_find(boxes : Array[Box], id : String) -> Box? {
  for b in boxes {
    if b.id == id {
      return Some(b)
    }
  }
  None
}

///|
test "S65 Divider/Icon 的 color 投影到 Box.ink；没写为空；有/无 color 几何与其它字段相同；Text ink 不受影响" {
  let a = layout_screen(m2bl_src(true))
  let b = layout_screen(m2bl_src(false))
  let div = match m2bl_find(a, "div") {
    Some(x) => x
    None => fail("missing div")
  }
  let ic = match m2bl_find(a, "ic") {
    Some(x) => x
    None => fail("missing ic")
  }
  let plain = match m2bl_find(a, "plain") {
    Some(x) => x
    None => fail("missing plain")
  }
  let ic_plain = match m2bl_find(a, "ic_plain") {
    Some(x) => x
    None => fail("missing ic_plain")
  }
  let txt = match m2bl_find(a, "t") {
    Some(x) => x
    None => fail("missing t")
  }
  assert_eq(div.ink, "#dc2626")
  assert_eq(ic.ink, "#2563eb")
  assert_eq(plain.ink, "")
  assert_eq(ic_plain.ink, "")
  assert_eq(txt.ink, "#2563eb")
  // 有/无 color：几何（x/y/w/h）与 kind/label/vis/sel/en 逐项相同，仅 ink 变
  for id in ["div", "ic", "plain", "ic_plain", "t"] {
    let x = match m2bl_find(a, id) {
      Some(v) => v
      None => fail("missing " + id)
    }
    let y = match m2bl_find(b, id) {
      Some(v) => v
      None => fail("missing b " + id)
    }
    assert_eq(x.x, y.x)
    assert_eq(x.y, y.y)
    assert_eq(x.w, y.w)
    assert_eq(x.h, y.h)
    assert_eq(x.kind, y.kind)
    assert_eq(x.label, y.label)
    assert_eq(x.vis, y.vis)
    assert_eq(x.sel, y.sel)
    assert_eq(x.en, y.en)
  }
  assert_eq(match m2bl_find(b, "div") { Some(v) => v.ink; None => "x" }, "")
  assert_eq(match m2bl_find(b, "ic") { Some(v) => v.ink; None => "x" }, "")
  assert_eq(match m2bl_find(b, "t") { Some(v) => v.ink; None => "x" }, "")
}
