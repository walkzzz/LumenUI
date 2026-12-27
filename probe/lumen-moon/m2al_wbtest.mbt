///|
/// M2-AL 图表语义编译：`spec → 盒表`。
/// 规格卡：docs/规格卡-M2-AL-chart-semantics.md
///
/// 要钉的不是「能画出图」，而是**每一条推导规则都能被单独证伪**：
///   T1  nice 上界（R2）——刻度值可读是算出来的，不是选出来的
///   T2  零基线（R1）——柱底恒贴 plot 底，`min(y)` 起会让长度编码说谎
///   T3  柱高（R5）——`floor(plotH·y/vmax)`；0 值仍产盒（「零」与「少一根」可分辨）
///   T4  刻度（R3）——6 条 gridY、等距、间距 = plotH/5
///   T5  抽稀（R6）——`step` 保证相邻绘制标签中心距 ≥ 最大标签宽
///   T6  `val` 按 role 定值（`bar` = 值、`plot` = vmax、其余 0）
///   T7  盒序与 depth（R8）——父先于子
///   T8  `E4` 五种非法 spec 整份拒（`boxes == []`）——**不画半张图**
///   T9  `Chart` 不是 DSL kind（页面写不出来）

///|
fn m2al_spec(x : String, y : String, extra : String) -> String {
  "chart {\n  x: \"" + x + "\",\n  y: \"" + y + "\",\n" + extra + "}"
}

///|
fn m2al_find(boxes : Array[Box], id : String) -> Box {
  let mut out = ch_null()
  for b in boxes {
    if b.id == id {
      out = b
    }
  }
  out
}

///|
/// 找不到就返回一个哨兵盒（`id == "<none>"`），避免测试里到处 `Option`。
fn ch_null() -> Box {
  ch_box("<none>", "", "", 0, 0, 0, 0, 0, "", 10, 0, 0)
}

///|
test "T1 nice_ceil：min{1,2,5}×10^k 的最小上界" {
  assert_eq(nice_ceil(1), 1)
  assert_eq(nice_ceil(3), 5)
  assert_eq(nice_ceil(5), 5)
  assert_eq(nice_ceil(6), 10)
  assert_eq(nice_ceil(10), 10)
  assert_eq(nice_ceil(12), 20)
  assert_eq(nice_ceil(31), 50)
  assert_eq(nice_ceil(38), 50)
  assert_eq(nice_ceil(45), 50)
  assert_eq(nice_ceil(52), 100)
  // 0/负值给 10：全零数据也要有一根可用的轴，否则 plotH*y/vmax 除零
  assert_eq(nice_ceil(0), 10)
  assert_eq(nice_ceil(-5), 10)
}

///|
test "T2 零基线：柱底恒贴 plot 底（不是 min(y) 起）" {
  // y 全为正且彼此接近——`min(y)` 起的话第一根会变成 0 高
  let (boxes, diags) = chart_boxes(m2al_spec("a,b,c", "12,31,28", ""))
  assert_eq(diags.length(), 0)
  let plot = m2al_find(boxes, "c_plot")
  assert_eq(plot.val, 50) // nice_ceil(31)
  let bar0 = m2al_find(boxes, "c_bar_0")
  assert_eq(bar0.y + bar0.h, plot.y + plot.h)
  assert_eq(bar0.val, 12)
  assert_true(bar0.h > 0)
  let bar1 = m2al_find(boxes, "c_bar_1")
  assert_eq(bar1.y + bar1.h, plot.y + plot.h)
  // 31 是最大项：高度 = floor(plotH * 31 / 50)
  assert_eq(bar1.h, plot.h * 31 / 50)
}

///|
test "T3 柱高 floor 与零值仍产盒" {
  let (boxes, _) = chart_boxes(m2al_spec("a,b,c", "0,5,10", ""))
  let plot = m2al_find(boxes, "c_plot")
  assert_eq(plot.val, 10)
  let z = m2al_find(boxes, "c_bar_0")
  assert_eq(z.id, "c_bar_0") // 0 值也产盒
  assert_eq(z.h, 0)
  assert_eq(z.val, 0)
  let half = m2al_find(boxes, "c_bar_1")
  assert_eq(half.h, plot.h * 5 / 10)
  let full = m2al_find(boxes, "c_bar_2")
  assert_eq(full.h, plot.h)
}

///|
test "T4 刻度：6 条 gridY、等距、间距 = plotH/5" {
  let (boxes, _) = chart_boxes(m2al_spec("a,b", "12,31", ""))
  let plot = m2al_find(boxes, "c_plot")
  let ys : Array[Int] = []
  for b in boxes {
    if b.role == "gridY" {
      ys.push(b.y)
    }
  }
  assert_eq(ys.length(), 6)
  // 从底到顶：i=0 在 plot 底
  assert_eq(ys[0], plot.y + plot.h)
  assert_eq(ys[5], plot.y)
  // 逐点 floor（`plot_h * i / 5`）必然带来 ≤1 的量化误差：6 条线不可能全部严格等距
  // （plot.h=164 → 实际 33/33/32/33/33）。判据 P112 与本测都只要求 ±1——
  // 断言「严格相等」等于要求一个做不到的东西，而做不到的断言最后会被改成不算。
  let mut i = 1
  while i < 6 {
    let gap = ys[i - 1] - ys[i]
    let want = plot.h / 5
    assert_true(gap - want <= 1 && want - gap <= 1)
    i = i + 1
  }
  // 刻度文本 = vmax*i/5（nice 化后必然整除）
  let top = m2al_find(boxes, "c_ly_5")
  assert_eq(top.label, "50")
  let zero = m2al_find(boxes, "c_ly_0")
  assert_eq(zero.label, "0")
}

///|
test "T5 抽稀：短标签 step=1、长标签按最大宽放大步长" {
  // 4 个 1 字标签、画布 304 宽 → 槽 76，标签宽 10 → step 1，全画
  let (b1, _) = chart_boxes(m2al_spec("一,二,三,四", "1,2,3,4", ""))
  let mut n1 = 0
  for b in b1 {
    if b.role == "labelX" {
      n1 = n1 + 1
    }
  }
  assert_eq(n1, 4)
  // 12 个 3 字标签 → 标签宽 30；plotW=304 → 槽 25 → step = ceil(30/25) = 2 → 画 0,2,4,6,8,10 共 6 个
  let (b2, _) = chart_boxes(
    m2al_spec(
      "第一月,第二月,第三月,第四月,第五月,第六月,第七月,第八月,第九月,第十月,十一月,十二月",
      "1,2,3,4,5,6,7,8,9,10,11,12",
      "",
    ),
  )
  let mut n2 = 0
  let idx : Array[String] = []
  for b in b2 {
    if b.role == "labelX" {
      n2 = n2 + 1
      idx.push(b.id)
    }
  }
  // 盒数 = ceil(n / step)：盒层能独立复核「抽稀算得对不对」，不看绘制端
  let plot2 = m2al_find(b2, "c_plot")
  let slot2 = plot2.w / 12
  let lw2 = 3 * 10
  let step2 = if lw2 <= slot2 { 1 } else { (lw2 + slot2 - 1) / slot2 }
  assert_eq(step2, 2)
  assert_eq(n2, (12 + step2 - 1) / step2)
  assert_eq(idx[0], "c_lx_0")
  assert_eq(idx[1], "c_lx_2")
  // 相邻绘制标签的中心距必须 ≥ 最大标签宽（这是「不重叠」的盒层证据）
  let a = m2al_find(b2, "c_lx_0")
  let b = m2al_find(b2, "c_lx_2")
  let gap = (b.x + b.w / 2) - (a.x + a.w / 2)
  assert_true(gap >= a.w)
}

///|
test "T6 val 按 role 定值（bar=值 / plot=vmax / 其余 0）" {
  let (boxes, _) = chart_boxes(m2al_spec("a,b", "3,7", ""))
  for b in boxes {
    if b.role == "bar" {
      assert_true(b.val == 3 || b.val == 7)
    } else if b.role == "plot" {
      assert_eq(b.val, 10)
    } else {
      assert_eq(b.val, 0)
    }
  }
}

///|
test "T7 盒序与 depth：plot 是唯一 depth 0，其余 depth 1 且父是 plot" {
  let (boxes, _) = chart_boxes(m2al_spec("a,b", "1,2", "  title: \"月活\",\n"))
  assert_true(boxes.length() > 10)
  assert_eq(boxes[0].id, "c_plot")
  assert_eq(boxes[0].depth, 0)
  assert_eq(boxes[0].parent, "")
  let mut i = 1
  while i < boxes.length() {
    assert_eq(boxes[i].depth, 1)
    assert_eq(boxes[i].parent, "c_plot")
    assert_eq(boxes[i].kind, "Chart")
    i = i + 1
  }
  let t = m2al_find(boxes, "c_title")
  assert_eq(t.label, "月活")
  assert_eq(t.wt, 600)
}

///|
test "T8 E4：五种非法 spec 整份拒（boxes 为空）" {
  // 1 缺 y
  let (b1, d1) = chart_boxes("chart {\n  x: \"a,b\",\n}")
  assert_eq(b1.length(), 0)
  assert_eq(d1[0].code, "E4")
  // 2 长度不等
  let (b2, d2) = chart_boxes(m2al_spec("a,b,c", "1,2", ""))
  assert_eq(b2.length(), 0)
  assert_eq(d2[0].code, "E4")
  // 3 非整数
  let (b3, d3) = chart_boxes(m2al_spec("a,b", "1,x", ""))
  assert_eq(b3.length(), 0)
  assert_eq(d3[0].code, "E4")
  // 4 kind 非 Bar
  let (b4, d4) = chart_boxes(m2al_spec("a,b", "1,2", "  kind: Line,\n"))
  assert_eq(b4.length(), 0)
  assert_eq(d4[0].code, "E4")
  // 5 空数据
  let (b5, d5) = chart_boxes(m2al_spec("", "", ""))
  assert_eq(b5.length(), 0)
  assert_eq(d5[0].code, "E4")
}

///|
test "T8b E4 一份不画半张图：长度不等的合法部分也不上盒" {
  // 若只画前两根，柱高比例仍成立、像素判据全绿——这正是「整份拒」要防的假绿
  let (b, d) = chart_boxes(m2al_spec("a,b,c,d", "5,6,7", ""))
  assert_eq(b.length(), 0)
  assert_eq(d.length(), 1)
  assert_true(d[0].msg.length() > 0)
}

///|
test "T9 Chart 不是 DSL kind：页面里写不出来" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8 }",
    "Chart { id: \"c\", parent_id: \"root\" }",
  ]
  let r = check_file(src)
  assert_eq(r.mounted, 1)
  assert_eq(r.rejected, 1)
  // 未知组件走 `E1c`（check.mbt:252「未知组件（不在 10 组件封闭集内）」）。
  // 这条断言是「图表没有偷偷变成第二个组件体系」的唯一机器证据：
  // 有人哪天把 `Chart` 加进 schema 枚举，这里立刻红，而不是等两份契约漂开才发现。
  assert_eq(r.diags[0].code, "E1c")
}

///|
test "T10 layout_json 带第 33/34 字段（role / val）且顺序在 ld 之后" {
  let (boxes, _) = chart_boxes(m2al_spec("a,b", "2,4", ""))
  let js = layout_json(boxes)
  assert_true(js.contains("\"role\":\"plot\""))
  assert_true(js.contains("\"val\":5"))
  // role 必须在 ld 之后、且在对象末尾
  let i_ld = match js.find("\"ld\":") {
    Some(v) => v.to_int()
    None => -1
  }
  let i_role = match js.find("\"role\":") {
    Some(v) => v.to_int()
    None => -1
  }
  assert_true(i_ld > 0)
  assert_true(i_role > i_ld)
}

///|
test "T11 height 缺省 220、越域回落 220" {
  let (b1, _) = chart_boxes(m2al_spec("a", "1", ""))
  let p1 = m2al_find(b1, "c_plot")
  assert_eq(p1.y, 26)
  assert_eq(p1.h, 220 - 26 - 30)
  let (b2, _) = chart_boxes(m2al_spec("a", "1", "  height: 20,\n"))
  let p2 = m2al_find(b2, "c_plot")
  assert_eq(p2.h, 220 - 26 - 30)
  let (b3, _) = chart_boxes(m2al_spec("a", "1", "  height: 300,\n"))
  let p3 = m2al_find(b3, "c_plot")
  assert_eq(p3.h, 300 - 26 - 30)
}

///|
test "T12 槽等分、柱等宽、柱宽 = 0.6 槽" {
  let (boxes, _) = chart_boxes(m2al_spec("a,b,c,d", "1,2,3,4", ""))
  let plot = m2al_find(boxes, "c_plot")
  let slot = plot.w / 4
  let bw = slot * 6 / 10
  let mut i = 0
  while i < 4 {
    let b = m2al_find(boxes, "c_bar_" + i.to_string())
    assert_eq(b.w, bw)
    assert_eq(b.x, plot.x + i * slot + (slot - bw) / 2)
    i = i + 1
  }
}
