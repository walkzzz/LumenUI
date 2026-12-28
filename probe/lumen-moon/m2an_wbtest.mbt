///|
/// M2-AN 富文本与关系图编译：`markdown 源 → 盒表`、`mermaid 源 → 盒表`。
/// 规格卡：docs/规格卡-M2-AN-markdown-mermaid.md
///
/// 要钉的不是「能排版」，而是**每条规则都能被单独证伪**：
///   T1  字节级原语（trim / starts / find）——所有切片都建立在它们之上，错了会静默切坏 CJK
///   T2  行内三标记 + **未闭合原样保留**（唯一不猜意图的地方）
///   T3  折行按「字数 × 字号」（E107 的保守上界口径）
///   T4  块分类 6 类 + 两个边界（`#a` 不是标题、`--` 不是分隔线）
///   T5  块结构 15 盒（role 逐项计数）
///   T6  标题六级表 + 盒高 = 字号 + 10
///   T7  折行真的折了（30 字 → 23 + 7）
///   T8  `E5` 空源整份拒（`boxes == []`）
///   T9  节点四形状的解析
///   T10 边标签 `|x|` 的剥离
///   T11 层次：4 层、层距 70、行高 34
///   T12 边：三段竖—横—竖、无箭头边画到目标顶
///   T13 `E5` 五种非法 mermaid 源整份拒
///   T14 **画布盒必须是第一个**（排在最后会把整页的字盖掉——第一版的真事故）

///|
fn an_long() -> String {
  let mut t = ""
  let mut i = 0
  while i < 30 {
    t = t + "一"
    i = i + 1
  }
  t
}

///|
fn an_md() -> String {
  "# 甲\n## 乙\n正文一段\n" +
  an_long() +
  "\n- 项\n1. 项\n> 引\n```\ncode\n```\n---\n"
}

///|
fn an_mm() -> String {
  "graph TD\nA[一] --> B(二)\nB --> C{三}\nC --> D((四))\nC -.-> E[五]\nB --> F[六]\nF --- D\n"
}

///|
fn an_role(boxes : Array[Box], r : String) -> Array[Box] {
  let out : Array[Box] = []
  for b in boxes {
    if b.role == r {
      out.push(b)
    }
  }
  out
}

///|
fn an_count(boxes : Array[Box], r : String) -> Int {
  let mut n = 0
  for b in boxes {
    if b.role == r {
      n = n + 1
    }
  }
  n
}

///|
/// 节点（不含标签）：6 个
fn an_nodes(boxes : Array[Box]) -> Array[Box] {
  let out : Array[Box] = []
  for b in boxes {
    if b.role.has_prefix("mm_node_") && b.role != "mm_node_label" {
      out.push(b)
    }
  }
  out
}

///|
test "T1 字节级原语" {
  assert_eq(rt_trim("  ab  "), "ab")
  assert_eq(rt_trim(""), "")
  assert_eq(rt_trim("全空"), "全空")
  assert_true(rt_starts("## 标题", "##"))
  assert_false(rt_starts("##", "###"))
  // 字节比较不能把 CJK 的首字节误判成 ASCII 标记（中文首字节 ≥ 0xC0）
  assert_false(rt_starts("标题", "#"))
  assert_eq(rt_find("ab-cd", "-"), 2)
  assert_eq(rt_find("abc", "-"), -1)
  assert_eq(rt_drop("abcd", 2), "cd")
  assert_eq(rt_drop("ab", 5), "")
  assert_eq(rt_count("一二三"), 3)
  assert_eq(rt_count("ab"), 2)
}

///|
test "T2 行内三标记与未闭合保留" {
  let a = rt_inline("a**b**c", 14)
  assert_eq(a.length(), 3)
  assert_eq(a[0].text, "a")
  assert_eq(a[0].wt, 0)
  assert_eq(a[1].text, "b")
  assert_eq(a[1].wt, 600)
  assert_eq(a[2].text, "c")
  // 未闭合：`**` 就是两个字面字符，不是「开始粗体」
  let b = rt_inline("**abc", 14)
  assert_eq(b.length(), 1)
  assert_eq(b[0].text, "**abc")
  assert_eq(b[0].wt, 0)
  // 行内码：字号 12，不是 14——「一行里出现两种字号」是这条规则的全部意义
  let c = rt_inline("x`y`z", 14)
  assert_eq(c.length(), 3)
  assert_eq(c[1].text, "y")
  assert_eq(c[1].size, 12)
  assert_eq(c[1].role, "md_code")
  // 链接：只留文字，URL 不进盒
  let d = rt_inline("[文](https://e.com)", 14)
  assert_eq(d.length(), 1)
  assert_eq(d[0].text, "文")
  assert_eq(d[0].role, "md_link")
  // 残缺链接原样保留（与未闭合粗体同一个口径）
  let e = rt_inline("[文](", 14)
  assert_eq(rt_line_text(e), "[文](")
}

///|
test "T3 折行按字数×字号" {
  let ls = rt_wrap(rt_inline("一二三四五", 14), 42)
  assert_eq(ls.length(), 2)
  assert_eq(rt_line_text(ls[0]), "一二三")
  assert_eq(rt_line_text(ls[1]), "四五")
  // 空输入给一行空（不是零行）：否则「一个空段落」会变成「没有段落」
  let z = rt_wrap([], 328)
  assert_eq(z.length(), 1)
  assert_eq(z[0].length(), 0)
  // 恰好装满不换行（<= 而非 <）
  let w = rt_wrap(rt_inline("一二三", 14), 42)
  assert_eq(w.length(), 1)
}

///|
test "T4 块分类与两个边界" {
  assert_eq(rt_kind("# 甲"), 1)
  assert_eq(rt_kind("###### 甲"), 1)
  // `#a` 不是标题（markdown 要求 # 后有空格）；`#######` 也不成标题
  assert_eq(rt_kind("#a"), 0)
  assert_eq(rt_kind("####### a"), 0)
  assert_eq(rt_kind("- 项"), 2)
  assert_eq(rt_kind("* 项"), 2)
  assert_eq(rt_kind("1. 项"), 3)
  assert_eq(rt_kind("23. 项"), 3)
  assert_eq(rt_kind("> 引"), 4)
  assert_eq(rt_kind("```"), 5)
  assert_eq(rt_kind("---"), 6)
  // `--` 是文本不是分隔线：两个连字符在中文里很常见，误判会把一段吃掉
  assert_eq(rt_kind("-- a"), 0)
  assert_eq(rt_kind("正文"), 0)
}

///|
test "T5 块结构 15 盒" {
  let (boxes, diags) = md_boxes(an_md())
  assert_eq(diags.length(), 0)
  assert_eq(boxes.length(), 15)
  assert_eq(an_count(boxes, "md_page"), 1)
  assert_eq(an_count(boxes, "md_h"), 2)
  assert_eq(an_count(boxes, "md_p"), 6)
  assert_eq(an_count(boxes, "md_bullet"), 1)
  assert_eq(an_count(boxes, "md_ord"), 1)
  assert_eq(an_count(boxes, "md_quote_bar"), 1)
  assert_eq(an_count(boxes, "md_code_block"), 1)
  assert_eq(an_count(boxes, "md_code_line"), 1)
  assert_eq(an_count(boxes, "md_hr"), 1)
  // 所有盒 kind 恒 Rich（不是 MD/MM 两个 kind）
  for b in boxes {
    assert_eq(b.kind, "Rich")
  }
}

///|
test "T6 标题六级表与盒高" {
  let (boxes, _) = md_boxes(an_md())
  let hs = an_role(boxes, "md_h")
  assert_eq(hs[0].size, 24)
  assert_eq(hs[0].h, 34)
  assert_eq(hs[1].size, 20)
  assert_eq(hs[1].h, 30)
  for b in hs {
    assert_eq(b.wt, 600)
    assert_eq(b.x, 16)
    assert_eq(b.w, 328)
    assert_eq(b.h, b.size + 10)
  }
  // 六级字号表本身（`#` 到 `######`）
  assert_eq(rt_hsize(1), 24)
  assert_eq(rt_hsize(2), 20)
  assert_eq(rt_hsize(3), 17)
  assert_eq(rt_hsize(4), 15)
  assert_eq(rt_hsize(5), 13)
  assert_eq(rt_hsize(6), 12)
}

///|
test "T7 折行真的折了" {
  let (boxes, _) = md_boxes(an_md())
  let ps = an_role(boxes, "md_p")
  let mut l23 = -1
  let mut l7 = -1
  for p in ps {
    if rt_count(p.label) == 23 {
      l23 = p.w
    }
    if rt_count(p.label) == 7 {
      l7 = p.w
    }
  }
  // 23×14 = 322 ≤ 328；再加一个字就 336 > 328 → 换行
  assert_eq(l23, 322)
  assert_eq(l7, 98)
  // 每行宽 = 字数×字号，且不超内容宽
  for p in ps {
    assert_eq(p.w, rt_count(p.label) * p.size)
    assert_true(p.w <= 328)
  }
}

///|
test "T8 md 空源整份拒" {
  let (boxes, diags) = md_boxes("")
  assert_eq(boxes.length(), 0)
  assert_eq(diags.length(), 1)
  assert_eq(diags[0].code, "E5")
  // 只有空行的源等价于空源（不是「一个空文档」）
  let (b2, d2) = md_boxes("\n \n\n")
  assert_eq(b2.length(), 0)
  assert_eq(d2[0].code, "E5")
}

///|
test "T9 节点四形状" {
  let (i1, t1, s1) = rt_node("A[一]")
  assert_eq(i1, "A")
  assert_eq(t1, "一")
  assert_eq(s1, "rect")
  let (i2, t2, s2) = rt_node("B(二)")
  assert_eq(i2, "B")
  assert_eq(t2, "二")
  assert_eq(s2, "round")
  let (i3, t3, s3) = rt_node("C{三}")
  assert_eq(i3, "C")
  assert_eq(t3, "三")
  assert_eq(s3, "diamond")
  // `(( ))` 必须比 `( )` 先判，否则会被切成 id="D" text="(四)" round
  let (i4, t4, s4) = rt_node("D((四))")
  assert_eq(i4, "D")
  assert_eq(t4, "四")
  assert_eq(s4, "circle")
  // 光秃秃的 id 也是节点：文本 = id
  let (i5, t5, s5) = rt_node("E")
  assert_eq(i5, "E")
  assert_eq(t5, "E")
  assert_eq(s5, "rect")
  // 前缀空白照剥
  let (i6, _, _) = rt_node("  F[六]  ")
  assert_eq(i6, "F")
}

///|
test "T10 边标签剥离" {
  let (l1, r1) = rt_edge_label("|是| D((四))")
  assert_eq(l1, "是")
  assert_eq(r1, "D((四))")
  let (l2, r2) = rt_edge_label("D((四))")
  assert_eq(l2, "")
  assert_eq(r2, "D((四))")
  // 只有一个 `|` 不算标签（不是「标签到行尾」）
  let (l3, r3) = rt_edge_label("|没闭合")
  assert_eq(l3, "")
  assert_eq(r3, "|没闭合")
}

///|
test "T11 层次：4 层、层距 70、行高 34" {
  let (boxes, diags) = mm_boxes(an_mm())
  assert_eq(diags.length(), 0)
  let ns = an_nodes(boxes)
  assert_eq(ns.length(), 6)
  for n in ns {
    assert_eq(n.h, 34)
  }
  // 层 y 去重后必须正好 4 个：16 / 86 / 156 / 226
  let ys : Array[Int] = []
  for n in ns {
    let mut seen = false
    for y in ys {
      if y == n.y {
        seen = true
      }
    }
    if !seen {
      ys.push(n.y)
    }
  }
  assert_eq(ys.length(), 4)
  assert_eq(ys[0], 16)
  assert_eq(ys[1] - ys[0], 70)
  assert_eq(ys[2] - ys[1], 70)
  assert_eq(ys[3] - ys[2], 70)
  // 第 2 层两个节点等分内容宽：328/2 = 164
  let l2 : Array[Int] = []
  for n in ns {
    if n.y == ys[2] {
      l2.push(n.x)
    }
  }
  assert_eq(l2.length(), 2)
  assert_eq(l2[1] - l2[0], 164)
}

///|
test "T12 边：三段结构 + 无箭头边画到顶" {
  let (boxes, _) = mm_boxes(an_mm())
  let ns = an_nodes(boxes)
  let vs = an_role(boxes, "mm_edge_v")
  let ars = an_role(boxes, "mm_arrow")
  // 6 条边 → 10 段竖线（2 条直连 + 4 条折线×2）
  assert_eq(vs.length(), 10)
  // 5 条带箭头（`-->` ×4 + `-.->` ×1），`---` 不带
  assert_eq(ars.length(), 5)
  // 每条箭头：底 = 某节点顶；顶 = 某竖段底
  for a in ars {
    let mut tgt = false
    let mut src = false
    for n in ns {
      if n.y == a.y + a.h {
        tgt = true
      }
    }
    for v in vs {
      if v.y + v.h == a.y {
        src = true
      }
    }
    assert_true(tgt)
    assert_true(src)
    assert_eq(a.w, 8)
    assert_eq(a.h, 8)
  }
  // 无箭头边：竖段一直画到目标节点顶（`stop = ty` 而不是 `ty - 8`）
  // 注意按**竖段**计数而不是按「段×节点」：同层可能有两个节点共享一个 y，
  // 一个竖段会同时贴住它们——那样计数就变成 2（第一版就是这么读错的）。
  let mut toTop = 0
  for v in vs {
    let mut hit = false
    for n in ns {
      if v.y + v.h == n.y {
        hit = true
      }
    }
    if hit {
      toTop = toTop + 1
    }
  }
  assert_eq(toTop, 1)
}

///|
test "T13 mm 五种非法整份拒" {
  let bads = [
    "",
    "flowchart TD\nA --> B",
    "graph LR\nA --> B",
    "graph TD\nA[一] -->",
    "graph TD",
  ]
  for s in bads {
    let (boxes, diags) = mm_boxes(s)
    assert_eq(boxes.length(), 0)
    assert_eq(diags.length(), 1)
    assert_eq(diags[0].code, "E5")
  }
}

///|
test "T14 画布盒必须第一个" {
  // 这是第一版的真事故：`md_page` 是铺满整页的白底，排在最后就把前面画好的字全盖掉，
  // 像素读数恒 avg=255 / vspan=0——屏是「干净的」，只是干净的什么都没有。
  // 盒表的顺序就是绘制顺序，所以这条必须是断言，不能靠注释。
  let (md, _) = md_boxes(an_md())
  assert_eq(md[0].role, "md_page")
  assert_eq(md[0].x, 0)
  assert_eq(md[0].y, 0)
  assert_eq(md[0].w, 360)
  let (mm, _) = mm_boxes(an_mm())
  assert_eq(mm[0].role, "mm_page")
  // 画布高必须盖住最后一个盒
  let mut maxb = 0
  for b in md {
    if b.y + b.h > maxb {
      maxb = b.y + b.h
    }
  }
  assert_true(md[0].h >= maxb)
}
