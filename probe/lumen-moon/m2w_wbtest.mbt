///|
/// M2-W `Dialog.mask` 接通。规格卡：docs/规格卡-M2-W-mask.md
///
/// 要钉的事实：① `mask:true` 真的进盒（改前 27 字段、无 mask）；
/// ② 「没写」与 `mask:false` 等价；③ 遮罩**不改几何**（E86）；
/// ④ 闸门侧已完备（非 Dialog 拒、非 bool 拒），本段不许把它改坏。

///|
fn m2w_src(dialogExtra : String) -> Array[String] {
  [
    "Column { id: \"root\", padding: 12 }",
    "Dialog { id: \"d\", parent_id: \"root\", title: \"确认删除？\"" + dialogExtra + " }",
    "Text { id: \"body\", parent_id: \"d\", text: \"正文\" }",
  ]
}

///|
fn m2w_box(dialogExtra : String) -> Box {
  for b in layout_screen(check_file(m2w_src(dialogExtra)).nodes) {
    if b.id == "d" {
      return b
    }
  }
  abort("m2w_box 找不到 d")
}

///|
fn m2w_diags(dialogExtra : String) -> Array[Diag] {
  check_file(m2w_src(dialogExtra)).diags
}

///|
/// A114 起点红：`mask: true` 必须进盒（改前 `Box` 无此字段）。
test "A114 mask true 进盒" {
  assert_true(m2w_box(", mask: true").mask)
}

///|
/// A115 「没写」与 `mask: false` 都必须是不遮罩。
test "A115 缺省与 false 都不遮罩" {
  assert_false(m2w_box("").mask)
  assert_false(m2w_box(", mask: false").mask)
}

///|
/// A116 遮罩**不改几何**（E86）：四元组与不写时逐项相等。
test "A116 mask 不改几何" {
  let a = m2w_box("")
  let b = m2w_box(", mask: true")
  assert_eq(a.x, b.x)
  assert_eq(a.y, b.y)
  assert_eq(a.w, b.w)
  assert_eq(a.h, b.h)
}

///|
/// A117 闸门完备性回归：非 Dialog 写 `mask` 必须被拒，且错误码是 `E1a`。
/// 本段**不动闸门**，这条是防止「接通链路时顺手把闸门放宽」。
test "A117 非 Dialog 写 mask 被拒" {
  let src = ["Column { id: \"root\" }", "Text { id: \"t\", parent_id: \"root\", text: \"x\", mask: true }"]
  let r = check_file(src)
  assert_true(r.diags.length() > 0)
  let mut hit = false
  for d in r.diags {
    if d.code == "E1a" && d.msg.contains("mask") {
      hit = true
    }
  }
  assert_true(hit)
}

///|
/// A118 语料 11 屏：除 Dialog 外任何 kind 的 `mask` 恒 false。
/// 这条同时守住「不许把 mask 当万能布尔乱塞」。
test "A118 非 Dialog 恒不遮罩" {
  for pair in corpus() {
    let r = check_file(pair.1)
    for b in layout_screen(r.nodes) {
      if b.kind != "Dialog" && b.mask {
        abort("\"" + pair.0 + "\" 的 " + b.kind + " " + b.id + " 不该有遮罩")
      }
    }
  }
}

///|
/// A123 kind 守卫必须独立成立（**绕过闸门**直接喂 Node）。
///
/// 为什么需要这条：闸门已经保证「非 Dialog 写不出 mask」，于是「`mask_of` 里判 kind」
/// 看起来是多余的一行——实测删掉它所有用例仍然全绿（这就是 MUT-2 MISS 的原因）。
/// 但闸门与布局核是两层：闸门的白名单来自 schema，布局核拿到的是 `Node`，
/// 任何绕过 `check_file` 的调用方（将来的增量更新、宿主直连）都会经过这里。
/// 守卫既然写了，就得有判据钉住它，否则它是「永远执行不到」的那类代码（E92 的另一面）。
test "A123 非 Dialog 的 Node 即使写了 mask 也不遮罩" {
  let txt = Node::{ kind: "Text", id: "t", parent: "root", fields: [("mask", "true")] }
  assert_false(mask_of(txt))
  let card = Node::{ kind: "Card", id: "c", parent: "root", fields: [("mask", "true")] }
  assert_false(mask_of(card))
  let dlg = Node::{ kind: "Dialog", id: "d", parent: "root", fields: [("mask", "true")] }
  assert_true(mask_of(dlg))
  let off = Node::{ kind: "Dialog", id: "d2", parent: "root", fields: [("mask", "false")] }
  assert_false(mask_of(off))
}

///|
/// A124 非法值折回「不遮罩」（`bool_field` 的兜底方向必须是安全的一侧）。
/// 闸门会拒 `mask: 1`，所以这条只在绕过闸门时可观测——与 A123 同理。
test "A124 非法 mask 值折回不遮罩" {
  let n = Node::{ kind: "Dialog", id: "d", parent: "root", fields: [("mask", "1")] }
  assert_false(mask_of(n))
  let n2 = Node::{ kind: "Dialog", id: "d2", parent: "root", fields: [("mask", "yes")] }
  assert_false(mask_of(n2))
}

///|
/// A119 语料 `05_dialog` 的 confirm 真的带遮罩（起点已确认它写了 `mask: true`）。
/// 这条把「语料里写的」和「盒里有的」钉在一起——省得以后有人改了语料却以为验收图变暗是 bug。
test "A119 语料 confirm 带遮罩" {
  let mut found = false
  for pair in corpus() {
    if pair.0 == "05_dialog" {
      for b in layout_screen(check_file(pair.1).nodes) {
        if b.id == "confirm" {
          found = true
          assert_true(b.mask)
        }
      }
    }
  }
  assert_true(found)
}
