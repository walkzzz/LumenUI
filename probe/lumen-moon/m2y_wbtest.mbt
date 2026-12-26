///|
/// M2-Y 白盒用例（lib）：`Card.radius` 复用盒字段、`Card.elevation` → 第 29 字段 `elev`。
/// 规格卡 docs/规格卡-M2-Y-card.md §4.1；判据 E95（跨端机理不同只判存在/单调/边界）。

///|
/// 一个 Card 屏：Card 有标题、里面一行 Text
fn y_card_screen(extra : Array[(String, String)]) -> Array[Node] {
  let fields : Array[(String, String)] = [("title", "\"卡片\"")]
  for p in extra {
    fields.push(p)
  }
  [
    mk("Column", "root", "", [("width", "360")]),
    mk("Card", "c", "root", fields),
    mk("Text", "t", "c", [("text", "\"内容\"")]),
  ]
}

///|
/// A142：`Card { radius: 24 }` → 盒 `radius == 24`（复用既有字段，不新增）
test "A142 Card.radius 进盒" {
  let bs = layout_screen(y_card_screen([("radius", "24")]))
  assert_eq(find_box(bs, "c").radius, 24)
}

///|
/// A143：不写 `radius` → `-1`（E86：既有 97 个盒一个字节都不许动）
test "A143 不写 radius 仍是哨兵" {
  let bs = layout_screen(y_card_screen([]))
  assert_eq(find_box(bs, "c").radius, -1)
}

///|
/// A144：`elev` 三态可分——`-1`（没写）/ `0`（显式贴平）/ `12`。
/// 为什么这条必须有三态：`elevation: 0` 是有意义的显式值，若缺省也填 0，
/// 「没写」与「我要贴平」就不可区分（E89 的反例）。
test "A144 elev 三态可分" {
  let none = layout_screen(y_card_screen([]))
  let zero = layout_screen(y_card_screen([("elevation", "0")]))
  let twelve = layout_screen(y_card_screen([("elevation", "12")]))
  assert_eq(find_box(none, "c").elev, -1)
  assert_eq(find_box(zero, "c").elev, 0)
  assert_eq(find_box(twelve, "c").elev, 12)
}

///|
/// A145：闸门完备性回归——非 Card 写 `elevation` 必须被拒（`E1a`）。
/// 本段**不动闸门**，这条防「接通链路时顺手放宽」。
test "A145 非 Card 写 elevation 被拒" {
  let src = ["Column { id: \"root\" }", "Text { id: \"t\", parent_id: \"root\", text: \"x\", elevation: 4 }"]
  let r = check_file(src)
  assert_true(r.diags.length() > 0)
  let mut hit = false
  for d in r.diags {
    if d.code == "E1a" && d.msg.contains("elevation") {
      hit = true
    }
  }
  assert_true(hit)
}

///|
/// A146：两个字段都**不改几何**（E86）：四坐标与不写时逐项相同。
test "A146 radius 与 elev 都不改几何" {
  let a = find_box(layout_screen(y_card_screen([])), "c")
  let b = find_box(layout_screen(y_card_screen([("radius", "24"), ("elevation", "12")])), "c")
  assert_eq(a.x, b.x)
  assert_eq(a.y, b.y)
  assert_eq(a.w, b.w)
  assert_eq(a.h, b.h)
}

///|
/// A147：`elev` **不参与布局**——带 `elevation` 的 Card，其子 Text 的四坐标与 `depth`
/// 与不写时**逐项相同**（阴影画在盒外，不撑大盒、不推开兄弟；规格卡 §3.4 第②条限制）。
///
/// 为什么不做「语料里塞一个带 elevation 的 Card」：实测 `corpus()` 11 屏**一个 Card 都没有**
/// （`.csiv/exp_m2y.cjs` 已记）。硬塞会新增盒并让既有盒下移，那是「改语料造绿」；
/// 真语料的外观证据改由 `check_paint` 的 P56–P60 用自建屏补（同 P52 范式，盒数不动）。
test "A147 elev 不参与布局" {
  let a = layout_screen(y_card_screen([]))
  let b = layout_screen(y_card_screen([("elevation", "12")]))
  let ta = find_box(a, "t")
  let tb = find_box(b, "t")
  assert_eq(ta.x, tb.x)
  assert_eq(ta.y, tb.y)
  assert_eq(ta.w, tb.w)
  assert_eq(ta.h, tb.h)
  assert_eq(ta.depth, tb.depth)
  // 盒总数也不许变：阴影不是一个盒
  assert_eq(a.length(), b.length())
}

///|
/// A148：`Card.radius` 与 `Image.radius` **互不干扰**：同屏各写各的，各拿各的。
/// 为什么单独一条：两个组件共用一个盒字段，最容易出的错是
/// 「`radius_of` 里把 kind 判成 Image 才读」——那时 Card 的 radius 恒 -1，
/// 而 Image 一侧完全正常，只有这条会红。
test "A148 Card 与 Image 的 radius 互不干扰" {
  let ns : Array[Node] = [
    mk("Column", "root", "", [("width", "360")]),
    mk("Card", "c", "root", [("radius", "18")]),
    mk("Image", "im", "c", [("radius", "4"), ("height", "80")]),
  ]
  let bs = layout_screen(ns)
  assert_eq(find_box(bs, "c").radius, 18)
  assert_eq(find_box(bs, "im").radius, 4)
}

///|
/// A153：kind 守卫必须独立成立（**绕过闸门**直接喂 `Node`）。
///
/// 为什么需要这条：闸门已经保证「非 Card 写不出 elevation」，于是 `elev_of` 里那行
/// `if node.kind != "Card"` 看起来多余——实测删掉它（MUT-3）**所有用例仍然全绿**，
/// 因为语料里既没有 Card、也没有任何组件写 elevation。但闸门与布局核是两层：
/// 闸门的白名单来自 schema，布局核拿到的是 `Node`，未来多一个入口（宿主直传、缓存回放）
/// 就绕过去了。同 A123 的口径。
test "A153 非 Card 直喂 Node 也不吃 elevation" {
  let txt : Node = Node::{
    kind: "Text",
    id: "t",
    parent: "root",
    fields: [("text", "\"x\""), ("elevation", "5")],
  }
  let card : Node = Node::{
    kind: "Card",
    id: "c",
    parent: "root",
    fields: [("elevation", "5")],
  }
  let root : Node = Node::{ kind: "Column", id: "root", parent: "", fields: [("width", "360")] }
  let bs = layout_screen([root, card, txt])
  assert_eq(find_box(bs, "c").elev, 5)
  assert_eq(find_box(bs, "t").elev, -1)
}

///|
/// A149：`elev` 只在 `Card` 上有值，其余 kind 恒 `-1`（同 `mask` 只 Dialog 有的口径）。
test "A149 非 Card 恒 -1" {
  for pair in corpus() {
    for b in layout_screen(check_file(pair.1).nodes) {
      if b.kind != "Card" && b.elev != -1 {
        abort("\"" + pair.0 + "\" 的 " + b.kind + " " + b.id + " 不该有 elev")
      }
    }
  }
}
