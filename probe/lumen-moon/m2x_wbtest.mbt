///|
/// M2-X 白盒用例（lib）：`Dialog.closable` → 合成 `Close` 盒；`hit_test` 后画者优先。
/// 规格卡 docs/规格卡-M2-X-close.md §4；判据 E94（命中顺序 = 绘制顺序）。

///|
fn opt_box(boxes : Array[Box], id : String) -> Box? {
  let mut r : Box? = None
  for b in boxes {
    if b.id == id {
      r = Some(b)
    }
  }
  r
}

///|
fn box_index(boxes : Array[Box], id : String) -> Int {
  let mut r = -1
  let mut i = 0
  for b in boxes {
    if b.id == id {
      r = i
    }
    i = i + 1
  }
  r
}

///|
/// 一个 Stack 屏：bg 里两行 ListTile（depth 2），Dialog 是 Stack 的直接子（depth 1）
fn x_dialog_screen(extra : Array[(String, String)]) -> Array[Node] {
  let dlg_fields : Array[(String, String)] = [("title", "\"确认删除？\""), ("height", "400")]
  for p in extra {
    dlg_fields.push(p)
  }
  [
    mk("Stack", "root", "", [("width", "360"), ("height", "400")]),
    mk("Column", "bg", "root", [("width", "360"), ("height", "400")]),
    mk("ListTile", "row1", "bg", [("title", "\"订单 #1\""), ("width", "328")]),
    mk("ListTile", "row2", "bg", [("title", "\"订单 #2\""), ("width", "328")]),
    mk("Dialog", "d", "root", dlg_fields),
    mk("Row", "acts", "d", [("spacing", "6")]),
    mk("Button", "ok", "acts", [("label", "\"确定\""), ("on_tap", "\"hide:d\"")]),
  ]
}

///|
/// A125：`closable: true` 的 Dialog 多出且只多出一个 `Close` 盒，parent 指向该 Dialog
test "A125 closable 长出且只长出一个 Close 盒" {
  let bs = layout_screen(x_dialog_screen([("closable", "true"), ("on_close", "\"hide:d\"")]))
  let mut n = 0
  let mut pid = ""
  for b in bs {
    if b.kind == "Close" {
      n = n + 1
      pid = b.parent
    }
  }
  assert_eq(n, 1)
  assert_eq(pid, "d")
  let c = match opt_box(bs, "d__close") {
    Some(b) => b
    None => panic()
  }
  assert_eq(c.label, "×")
  assert_eq(c.w, 24)
  assert_eq(c.h, 24)
}

///|
/// A126：不写 / `closable: false` 都不出 Close 盒（false 与缺省等价，同 mask）
test "A126 不写与 closable:false 都不出 Close" {
  let none : Array[(String, String)] = []
  let off : Array[(String, String)] = [("closable", "false")]
  for extra in [none, off] {
    let bs = layout_screen(x_dialog_screen(extra))
    let mut n = 0
    for b in bs {
      if b.kind == "Close" {
        n = n + 1
      }
    }
    assert_eq(n, 0)
  }
}

///|
/// A127：Close 落位 = 标题行右端；Dialog 自身四坐标与不写 closable 时逐字段相同
test "A127 Close 落位正确且不改 Dialog 几何" {
  let base = layout_screen(x_dialog_screen([]))
  let withc = layout_screen(x_dialog_screen([("closable", "true")]))
  let d0 = find_box(base, "d")
  let d1 = find_box(withc, "d")
  assert_eq(d0.x, d1.x)
  assert_eq(d0.y, d1.y)
  assert_eq(d0.w, d1.w)
  assert_eq(d0.h, d1.h)
  let c = find_box(withc, "d__close")
  // padding 缺省 24，标题带高 30 → 24x24 的叉贴右端、垂直居中在标题带里
  assert_eq(c.x, d1.x + d1.w - 24 - 24)
  assert_eq(c.y, d1.y + (30 - 24) / 2)
  assert_eq(c.depth, d1.depth + 1)
}

///|
/// A128：Close 在盒表里排在 Dialog 的全部后代之后（顺序 = 绘制顺序）
test "A128 Close 排在所有后代之后" {
  let bs = layout_screen(x_dialog_screen([("closable", "true")]))
  let ci = box_index(bs, "d__close")
  let di = box_index(bs, "d")
  let ai = box_index(bs, "acts")
  let oi = box_index(bs, "ok")
  assert_true(ci > di)
  assert_true(ci > ai)
  assert_true(ci > oi)
  assert_eq(ci, bs.length() - 1)
}

///|
/// A129：用户自己已声明 `<id>__close` 时不合成（不许出现同 id 两个盒）
test "A129 id 冲突时不合成" {
  let ns = x_dialog_screen([("closable", "true")])
  let clash = mk("Text", "d__close", "bg", [("text", "\"我自己叫这个名\"")])
  ns.push(clash)
  let bs = layout_screen(ns)
  let mut n = 0
  for b in bs {
    if b.id == "d__close" {
      n = n + 1
    }
  }
  assert_eq(n, 1)
  let b = find_box(bs, "d__close")
  assert_eq(b.kind, "Text")
}

///|
/// A130：无标题的 closable Dialog 也出叉，且 y 不为负、不越出 Dialog
test "A130 无标题时叉仍在 Dialog 内" {
  let ns = [
    mk("Stack", "root", "", [("width", "360"), ("height", "400")]),
    mk("Dialog", "d", "root", [("closable", "true"), ("width", "200"), ("height", "100")]),
  ]
  let bs = layout_screen(ns)
  let d = find_box(bs, "d")
  let c = find_box(bs, "d__close")
  assert_true(c.y >= d.y)
  assert_true(c.y + c.h <= d.y + d.h)
  assert_true(c.x >= d.x)
  assert_true(c.x + c.w <= d.x + d.w)
}

///|
/// A135：覆盖层（depth 小）盖住兄弟后代（depth 大）时，重叠区必须给覆盖层
test "A135 命中顺序等于绘制顺序（覆盖层赢）" {
  let bs = layout_screen(x_dialog_screen([]))
  let d = find_box(bs, "d")
  let r1 = find_box(bs, "row1")
  // 取重叠区里的一点
  let px = d.x + 10
  let py = r1.y + 20
  assert_true(px >= r1.x && px < r1.x + r1.w)
  assert_true(py >= r1.y && py < r1.y + r1.h)
  assert_true(px >= d.x && px < d.x + d.w)
  assert_true(py >= d.y && py < d.y + d.h)
  let hit = match hit_test(bs, px, py) {
    Some(b) => b
    None => panic()
  }
  assert_eq(hit.id, "d")
}

///|
/// A136：05_dialog 真实语料——改前答 row1，改后必须答 confirm
test "A136 05_dialog 被遮住的行不再抢点击" {
  let mut src : Array[String] = []
  for pair in corpus() {
    if pair.0 == "05_dialog" {
      src = pair.1
    }
  }
  assert_true(src.length() > 0)
  let bs = layout_screen(check_file(src).nodes)
  let hit = match hit_test(bs, 30, 20) {
    Some(b) => b
    None => panic()
  }
  assert_eq(hit.id, "confirm")
  // 落在按钮上的点仍然给按钮（depth 更大且在 confirm 之后）
  let hit2 = match hit_test(bs, 200, 100) {
    Some(b) => b
    None => panic()
  }
  assert_eq(hit2.id, "ok")
}

///|
/// A138：无覆盖层的屏，顺序法与「取更深」逐点一致（改判据不许动它们）
test "A138 无覆盖层屏的命中逐点不变" {
  let mut checked = 0
  for pair in corpus() {
    let bs = layout_screen(check_file(pair.1).nodes)
    let mut maxx = 0
    let mut maxy = 0
    for b in bs {
      if b.x + b.w > maxx {
        maxx = b.x + b.w
      }
      if b.y + b.h > maxy {
        maxy = b.y + b.h
      }
    }
    let mut y = 1
    while y < maxy {
      let mut x = 1
      while x < maxx {
        // 顺序法答案
        let mut seq : Box? = None
        for b in bs {
          if b.vis {
            let mut x0 = b.x
            let mut y0 = b.y
            let mut x1 = b.x + b.w
            let mut y1 = b.y + b.h
            if b.clip != "" {
              for a in bs {
                if a.id == b.clip {
                  if a.x > x0 {
                    x0 = a.x
                  }
                  if a.y > y0 {
                    y0 = a.y
                  }
                  if a.x + a.w < x1 {
                    x1 = a.x + a.w
                  }
                  if a.y + a.h < y1 {
                    y1 = a.y + a.h
                  }
                }
              }
            }
            if x >= x0 && x < x1 && y >= y0 && y < y1 {
              seq = Some(b)
            }
          }
        }
        // 实际答案
        let got = hit_test(bs, x, y)
        match (seq, got) {
          (None, None) => ()
          (Some(a), Some(b)) => {
            assert_eq(a.id, b.id)
            checked = checked + 1
          }
          _ => panic()
        }
        x = x + 37
      }
      y = y + 37
    }
  }
  assert_true(checked > 500)
}

///|
/// A141：Dialog 比叉还窄时，叉被钳到左边 4px（不许负坐标、不许出框）。
/// 为什么必须有用例：`cxp` 的钳位分支是覆盖率实测**唯一**未覆盖的一行（layout.mbt:1069）。
/// 少了它，`fx + w - pad - cs` 在窄 Dialog 上会算出负坐标，叉跑到屏外——
/// 那时命中测试永远打不中它，而所有像素判据仍然全绿（它们都在正常宽度上取样）。
test "A141 窄 Dialog 时叉被钳进 4px" {
  let ns : Array[Node] = [
    mk("Column", "root", "", [("width", "Px(360)"), ("height", "Px(400)")]),
    mk("Dialog", "d", "root", [("closable", "true"), ("width", "Px(40)")]),
  ]
  let bs = layout_screen(ns)
  let d = find_box(bs, "d")
  let c = find_box(bs, "d__close")
  assert_eq(d.w, 40)
  assert_eq(c.x, d.x + 4)
  assert_true(c.x + c.w <= d.x + d.w)
}