/// cmd/api 的白盒测试：三个导出函数的契约在 MoonBit 侧就要有断言，
/// 不能只靠 node 的 tools/check_api.mjs 兜底（那是另一层，不是替代）。

///|
fn count_of(s : String, sub : String) -> Int {
  let mut n = 0
  let mut i = 0
  while i + sub.length() <= s.length() {
    if s[i:i + sub.length()].to_owned() == sub {
      n = n + 1
      i = i + sub.length()
    } else {
      i = i + 1
    }
  }
  n
}

///|
test "A01 lumen_layout：一段源码 → 对应盒数的 JSON" {
  let src = "Column { id: \"root\", spacing: 8, padding: 16 }\nButton { id: \"ok\", parent_id: \"root\", label: \"确定\", variant: Primary }"
  let js = lumen_layout(src)
  assert_true(js.length() > 2)
  assert_eq(count_of(js, "\"id\":"), 2)
  assert_true(count_of(js, "\"kind\":\"Button\"") == 1)
  // 半行/空行不该让函数崩，也不该产出盒子
  assert_eq(count_of(lumen_layout(""), "\"id\":"), 0)
}

///|
test "A02 lumen_check：坏源码必须带出错误码，好源码零拒绝" {
  let bad = lumen_check("Frobnicate { id: \"x\" }")
  assert_true(count_of(bad, "\"E1c\"") == 1)
  assert_true(count_of(bad, "\"rejected\":1") == 1)
  let good = lumen_check("Column { id: \"root\" }")
  assert_true(count_of(good, "\"rejected\":0") == 1)
  assert_true(count_of(good, "\"mounted\":1") == 1)
}

///|
test "A03 lumen_corpus：9 屏且能被 lumen_layout 全部布局" {
  let c = lumen_corpus()
  assert_eq(count_of(c, "\"name\":"), 9)
  // 语料里的换行必须被转义成 \n，否则 JSON 解析会断
  assert_true(count_of(c, "\\n") >= 8)
  assert_eq(count_of(c, "\"source\":\""), 9)
}

///|
test "A04 lumen_layout 与库内 layout_screen 同源（同一屏盒数一致）" {
  let screens = @lib.corpus()
  let s = screens[0]
  let mut src = ""
  let mut head = true
  for line in s.1 {
    if !head {
      src = src + "\n"
    }
    head = false
    src = src + line
  }
  let via_api = lumen_layout(src)
  let direct = @lib.layout_json(@lib.layout_screen(@lib.mount_nodes(s.1)))
  assert_eq(via_api, direct)
}

///|
/// M1-B：一次调用拿齐几何+诊断+版本，且与两条老路径的盒数一致。
test "A05 lumen_render 一次调用 == layout + check，并带版本" {
  let src = "Column { id: \"root\", spacing: 8 }\nButton { id: \"ok\", parent_id: \"root\", label: \"确定\", variant: Primary }"
  let one = lumen_render(src)
  assert_eq(lumen_version(), "1.4.0")
  assert_true(count_of(one, "\"version\":\"1.4.0\"") == 1)
  assert_eq(count_of(one, "\"boxes\":["), 1)
  assert_eq(count_of(one, "\"diags\":["), 1)
  assert_eq(count_of(one, "\"id\":"), count_of(lumen_layout(src), "\"id\":"))
  assert_eq(count_of(one, "\"id\":"), 2)
  // 坏源码：一次调用里就要同时带出 0 盒与 E1c，宿主不必再问一遍
  let bad = lumen_render("Frobnicate { id: \"x\" }")
  assert_eq(count_of(bad, "\"id\":"), 0)
  assert_eq(count_of(bad, "\"E1c\""), 1)
  assert_eq(count_of(bad, "\"rejected\":1"), 1)
}

///|
/// M1-C：命中测试。鼠标点下去必须能找回「点到了哪个盒」，
/// 否则页面只能画不能点。取点全部来自 05_dialog 的真实盒表（native 同源）。
test "A06 lumen_hittest 命中深盒/父盒/空白" {
  let src = "Stack { id: \"root\" }\nColumn { id: \"bg\", parent_id: \"root\" }\nListTile { id: \"row1\", parent_id: \"bg\", title: \"订单 #20261225\" }\nRow { id: \"acts\", parent_id: \"bg\", spacing: 12 }\nButton { id: \"ok\", parent_id: \"acts\", label: \"删除\" }"
  assert_eq(lumen_version(), "1.4.0")
  // 按钮实测矩形：0..120 x, 48..92 y（几何取自 native 同源盒表）
  let hit = lumen_hittest(src, 60, 70)
  assert_true(count_of(hit, "\"hit\":true") == 1)
  assert_true(count_of(hit, "\"id\":\"ok\"") == 1)
  assert_true(count_of(hit, "\"kind\":\"Button\"") == 1)
  // 父盒：命中 row1（ListTile），而不是顶层 Column
  let hit2 = lumen_hittest(src, 30, 30)
  assert_true(count_of(hit2, "\"id\":\"row1\"") == 1)
  // 空白：点在没有盒的地方必须老实说没命中，不许返回最近的盒
  let miss = lumen_hittest(src, 1000, 1000)
  assert_true(count_of(miss, "\"hit\":false") == 1)
  assert_true(count_of(miss, "\"id\":\"\"") == 1)
}

///|
/// M1-C：单趟解析。mount_nodes 与 check_file 必须是同一趟的两种视图，
/// 否则「宿主的诊断」和「宿主的几何」来自两次解析，语义会各自漂移。
test "A07 mount_nodes 与 check_file 同源（单趟解析）" {
  let lines : Array[String] = ["Column { id: \"root\" }", "Frobnicate { id: \"x\" }", "Text { id: \"t\", parent_id: \"root\", text: \"hi\" }"]
  let r = @lib.check_file(lines)
  let nodes = @lib.mount_nodes(lines)
  assert_eq(nodes.length(), r.nodes.length())
  assert_eq(nodes.length(), 2)
  assert_eq(r.mounted, 2)
  assert_eq(r.rejected, 1)
}



///|
/// M1-D：事件执行器。点下去要能改状态、状态要能重排出新几何。
/// 05_dialog 的「删除」按钮 `on_tap: "hide:confirm"`（隐藏对话框 = 关闭它）。
test "A08 lumen_dispatch 命中并执行 hide:confirm" {
  let src = "Stack { id: \"root\" }\nColumn { id: \"bg\", parent_id: \"root\" }\nDialog { id: \"confirm\", parent_id: \"root\", title: \"确认删除？\" }\nRow { id: \"acts\", parent_id: \"confirm\" }\nButton { id: \"ok\", parent_id: \"acts\", label: \"删除\", on_tap: \"hide:confirm\" }"
  assert_eq(lumen_version(), "1.4.0")
  let r = lumen_dispatch(src, "", 60, 70)
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"handler\":\"ok\"") == 1)
  assert_true(count_of(r, "\"action\":\"hide:confirm\"") == 1)
  // 状态串被写回：隐藏集合里必须有 confirm
  assert_true(count_of(r, "\"state\":\"hidden=confirm\"") == 1)
  // 新几何里 confirm 整棵子树都不该再出现（顶层 hit 字段里仍会有一次 id:ok）
  assert_eq(count_of(r, "\"id\":\"confirm\""), 0)
  assert_eq(count_of(r, "\"id\":\"ok\""), 1)
}

///|
/// 点空白：不许凭空执行任何动作，状态必须原样吐回。
test "A09 lumen_dispatch 点空白与未知动作都不改状态" {
  let src = "Column { id: \"root\" }\nButton { id: \"ok\", parent_id: \"root\", label: \"确定\", on_tap: \"hide:root\" }"
  let miss = lumen_dispatch(src, "", 5000, 5000)
  assert_true(count_of(miss, "\"handled\":false") == 1)
  assert_true(count_of(miss, "\"state\":\"\"") == 1)
  let weird = "Column { id: \"root\" }\nButton { id: \"ok\", parent_id: \"root\", label: \"确定\", on_tap: \"frobnicate:root\" }"
  let bad = lumen_dispatch(weird, "", 20, 20)
  assert_true(count_of(bad, "\"handled\":false") == 1)
  assert_true(count_of(bad, "\"action\":\"frobnicate:root\"") == 1)
}

///|
/// 冒泡：命中的按钮没有 on_tap 时，沿 path 往上找第一个有 on_tap 的祖先。
test "A10 lumen_dispatch 沿命中链冒泡到祖先" {
  let src = "Column { id: \"root\" }\nRow { id: \"acts\", parent_id: \"root\", on_tap: \"hide:acts\" }\nButton { id: \"ok\", parent_id: \"acts\", label: \"删除\" }"
  let r = lumen_dispatch(src, "", 60, 20)
  assert_true(count_of(r, "\"id\":\"ok\"") == 1)
  assert_true(count_of(r, "\"handler\":\"acts\"") == 1)
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_eq(count_of(r, "\"id\":\"acts\""), 0)
}

///|
/// 开关往返：toggle 点两次必须回到原状（否则「关闭」不可逆，用户没法反悔）。
/// 开关按钮自己不能被隐藏——否则第二次没得点，回不去（这就是第一版用例的错误前提）。
test "A11 lumen_dispatch toggle 两次回到原状" {
  let src = "Column { id: \"root\" }\nButton { id: \"btn\", parent_id: \"root\", label: \"开关\", on_tap: \"toggle:panel\" }\nColumn { id: \"panel\", parent_id: \"root\" }"
  let r1 = lumen_dispatch(src, "", 60, 20)
  assert_true(count_of(r1, "\"state\":\"hidden=panel\"") == 1)
  assert_eq(count_of(r1, "\"id\":\"panel\""), 0)
  let r2 = lumen_dispatch(src, "hidden=panel", 60, 20)
  assert_true(count_of(r2, "\"state\":\"\"") == 1)
  // 面板必须原样回来（隐藏时 0 次，回来时 1 次）
  assert_eq(count_of(r2, "\"id\":\"panel\""), 1)
}




///|
/// show 是 hide 的逆操作：状态里去掉目标后，子树必须原样回来。
test "A12 lumen_dispatch show 把隐藏的目标恢复" {
  let src = "Column { id: \"root\" }\nButton { id: \"btn\", parent_id: \"root\", label: \"显示\", on_tap: \"show:panel\" }\nColumn { id: \"panel\", parent_id: \"root\" }"
  let r = lumen_dispatch(src, "hidden=panel", 60, 20)
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"state\":\"\"") == 1)
  assert_eq(count_of(r, "\"id\":\"panel\""), 1)
}

///|
/// 藏父必须连子一起藏：否则子会挂在已消失的父上变孤儿。
test "A13 hide 父节点时子树整体消失" {
  let src = "Stack { id: \"root\" }\nColumn { id: \"bg\", parent_id: \"root\" }\nText { id: \"deep\", parent_id: \"bg\", text: \"卡片里的字\" }\nButton { id: \"btn\", parent_id: \"bg\", label: \"藏卡片\", on_tap: \"hide:bg\" }"
  // 点 (60,30) 命中按钮；按钮在 bg 里，执行 hide:bg 等于把「自己所在的卡片」整片收起
  let r = lumen_dispatch(src, "", 60, 30)
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_eq(count_of(r, "\"id\":\"bg\""), 0)
  assert_eq(count_of(r, "\"id\":\"deep\""), 0)
  // btn 自己也算在 bg 子树里，但顶层 hit 字段也含 id:btn，这里只能证明子树（bg/deep）消失
  assert_eq(count_of(r, "\"id\":\"root\""), 1)
}




///|
/// M2-A 辅助：算某节点中心点（先按无状态布局取几何，方便用例点得准）
fn center_of(src : String, id : String) -> (Int, Int) {
  let lines : Array[String] = []
  for p in src.split("\n") {
    if p.length() > 0 {
      lines.push(p.to_string())
    }
  }
  for b in @lib.layout_screen(@lib.mount_nodes(lines)) {
    if b.id == id {
      return (b.x + b.w / 2, b.y + b.h / 2)
    }
  }
  (-1, -1)
}

///|
/// M2-A：选中态。点一下把 selected 写进状态，盒表里该盒的 sel 必须是 true。
test "A14 lumen_dispatch select 写入选中态" {
  let src = "Column { id: \"root\" }\nButton { id: \"b1\", parent_id: \"root\", label: \"甲\", on_tap: \"select:b1\" }"
  let (x, y) = center_of(src, "b1")
  let r = lumen_dispatch(src, "", x, y)
  assert_eq(lumen_version(), "1.4.0")
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"state\":\"selected=b1\"") == 1)
  // root + b1 两个盒，只有 b1 被选中
  assert_eq(count_of(r, "\"sel\":true"), 1)
  assert_eq(count_of(r, "\"sel\":false"), 1)
}

///|
/// 互斥：同一父下的兄弟只能选中一个（分段控件/标签栏的真实语义）。
test "A15 select 在兄弟之间互斥" {
  let src = "Column { id: \"root\" }\nRow { id: \"tabs\", parent_id: \"root\" }\nButton { id: \"t1\", parent_id: \"tabs\", label: \"甲\", on_tap: \"select:t1\" }\nButton { id: \"t2\", parent_id: \"tabs\", label: \"乙\", on_tap: \"select:t2\" }"
  let (x1, y1) = center_of(src, "t1")
  let r1 = lumen_dispatch(src, "", x1, y1)
  assert_true(count_of(r1, "\"state\":\"selected=t1\"") == 1)
  let (x2, y2) = center_of(src, "t2")
  let r2 = lumen_dispatch(src, "selected=t1", x2, y2)
  assert_true(count_of(r2, "\"state\":\"selected=t2\"") == 1)
  // t1 的盒子还在（只是没选中），所以只能断言状态串里没有它
  assert_eq(count_of(r2, "selected=t1"), 0)
  assert_eq(count_of(r2, "\"sel\":true"), 1)
}

///|
/// 原子性：动作串里只要有一个走不通，整串都不执行（不许执行一半）。
test "A16 多动作串全成功才执行" {
  let bad = "Column { id: \"root\" }\nButton { id: \"b1\", parent_id: \"root\", label: \"甲\", on_tap: \"select:b1;frobnicate:x\" }"
  let (x, y) = center_of(bad, "b1")
  let r = lumen_dispatch(bad, "", x, y)
  assert_true(count_of(r, "\"handled\":false") == 1)
  assert_true(count_of(r, "\"state\":\"\"") == 1)
  let good = "Column { id: \"root\" }\nButton { id: \"b1\", parent_id: \"root\", label: \"甲\", on_tap: \"select:b1;hide:b1\" }"
  let (gx, gy) = center_of(good, "b1")
  let g = lumen_dispatch(good, "", gx, gy)
  assert_true(count_of(g, "\"handled\":true") == 1)
  assert_true(count_of(g, "selected=b1") == 1)
  assert_true(count_of(g, "hidden=b1") == 1)
  // b1 被藏了：它自己也就不该被画成选中
  assert_eq(count_of(g, "\"sel\":true"), 0)
}

///|
/// 真实切页：09_tabs 点第二个标签，面板换、选中态跟着走。
test "A17 09_tabs 点标签真的换面板" {
  let src = "Column { id: \"root\", spacing: 0 }\nRow { id: \"tabs\", parent_id: \"root\" }\nButton { id: \"tab_a\", parent_id: \"tabs\", label: \"全部\", on_tap: \"select:tab_a;show:panel_a;hide:panel_b;hide:panel_c\" }\nButton { id: \"tab_b\", parent_id: \"tabs\", label: \"已支付\", on_tap: \"select:tab_b;show:panel_b;hide:panel_a;hide:panel_c\" }\nColumn { id: \"panel_a\", parent_id: \"root\" }\nText { id: \"pa_a\", parent_id: \"panel_a\", text: \"全部订单 12 笔\" }\nColumn { id: \"panel_b\", parent_id: \"root\" }\nText { id: \"pa_b\", parent_id: \"panel_b\", text: \"已支付 9 笔\" }\nColumn { id: \"panel_c\", parent_id: \"root\" }\nText { id: \"pa_c\", parent_id: \"panel_c\", text: \"已取消 3 笔\" }"
  let (bx, by) = center_of(src, "tab_b")
  let r = lumen_dispatch(src, "hidden=panel_b,panel_c;selected=tab_a", bx, by)
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "selected=tab_b") == 1)
  // 整个面板容器都不在了，不只是标题文本
  assert_eq(count_of(r, "\"id\":\"panel_a\""), 0)
  assert_eq(count_of(r, "\"id\":\"pa_a\""), 0)
  assert_eq(count_of(r, "\"id\":\"panel_b\""), 1)
  assert_eq(count_of(r, "\"id\":\"panel_c\""), 0)
}

///|
/// unselect：清掉选中态，状态回到空串（不给 `selected=` 留尾巴）。
test "A18 unselect 清空选中态" {
  let src = "Column { id: \"root\" }\nButton { id: \"b1\", parent_id: \"root\", label: \"清空\", on_tap: \"unselect\" }"
  let (x, y) = center_of(src, "b1")
  let r = lumen_dispatch(src, "selected:zzz", x, y)
  assert_true(count_of(r, "\"state\":\"\"") == 1)
  assert_eq(count_of(r, "\"sel\":true"), 0)
}






///|
/// 往返：点第二个标签再点回第一个，面板必须原样回来。
/// 第一版语料里 tab_a 只写了 hide 没写 show，切回来面板不出现——门禁抓到的真缺陷。
test "A19 标签往返可逆" {
  let src = "Column { id: \"root\", spacing: 0 }\nRow { id: \"tabs\", parent_id: \"root\" }\nButton { id: \"tab_a\", parent_id: \"tabs\", label: \"全部\", on_tap: \"select:tab_a;show:panel_a;hide:panel_b;hide:panel_c\" }\nButton { id: \"tab_b\", parent_id: \"tabs\", label: \"已支付\", on_tap: \"select:tab_b;show:panel_b;hide:panel_a;hide:panel_c\" }\nColumn { id: \"panel_a\", parent_id: \"root\" }\nText { id: \"pa_a\", parent_id: \"panel_a\", text: \"全部\" }\nColumn { id: \"panel_b\", parent_id: \"root\" }\nText { id: \"pa_b\", parent_id: \"panel_b\", text: \"已支付\" }\nColumn { id: \"panel_c\", parent_id: \"root\" }\nText { id: \"pa_c\", parent_id: \"panel_c\", text: \"已取消\" }"
  let (bx, by) = center_of(src, "tab_b")
  let r1 = lumen_dispatch(src, "hidden=panel_b,panel_c;selected=tab_a", bx, by)
  assert_true(count_of(r1, "selected=tab_b") == 1)
  let (ax, ay) = center_of(src, "tab_a")
  // 状态串由宿主递回；这里直接写出上一步应得的状态，顺带钉死编码顺序
  let r2 = lumen_dispatch(src, "hidden=panel_c,panel_a;selected=tab_b", ax, ay)
  assert_true(count_of(r2, "selected=tab_a") == 1)
  // 「全部」只亮全量面板：另外两个仍是隐藏的（不是三个一起显示）
  assert_eq(count_of(r2, "\"id\":\"panel_a\""), 1)
  assert_eq(count_of(r2, "\"id\":\"pa_a\""), 1)
  assert_eq(count_of(r2, "\"id\":\"panel_b\""), 0)
  assert_eq(count_of(r2, "\"id\":\"panel_c\""), 0)
  assert_eq(count_of(r2, "\"sel\":true"), 1)
}





///|
/// tselect：点一次选中、再点一次取消（同一颗按钮当开关用）。
test "A20 tselect 可以点回来取消选中" {
  let src = "Column { id: \"root\" }\nButton { id: \"b1\", parent_id: \"root\", label: \"开关\", on_tap: \"tselect:b1\" }"
  let (x, y) = center_of(src, "b1")
  let r1 = lumen_dispatch(src, "", x, y)
  assert_true(count_of(r1, "selected=b1") == 1)
  assert_eq(count_of(r1, "\"sel\":true"), 1)
  let r2 = lumen_dispatch(src, "selected=b1", x, y)
  assert_true(count_of(r2, "\"state\":\"\"") == 1)
  assert_eq(count_of(r2, "\"sel\":true"), 0)
}

///|
/// 空目标不算合法动作：`hide:` 必须 handled=false（否则等于「隐藏了个寂寞」还报成功）。
test "A21 空目标的动作不执行" {
  let src = "Column { id: \"root\" }\nButton { id: \"b1\", parent_id: \"root\", label: \"空\", on_tap: \"hide:\" }"
  let (x, y) = center_of(src, "b1")
  let r = lumen_dispatch(src, "", x, y)
  assert_true(count_of(r, "\"handled\":false") == 1)
  assert_true(count_of(r, "\"state\":\"\"") == 1)
}

///|
/// 取消其中一组的选中，不能顺手把别组的选中也清了（跨组共存的可逆性）。
test "A22 tselect 取消时保留其它组的选中" {
  let src = "Column { id: \"root\" }\nRow { id: \"g1\", parent_id: \"root\" }\nButton { id: \"a1\", parent_id: \"g1\", label: \"甲\", on_tap: \"tselect:a1\" }\nRow { id: \"g2\", parent_id: \"root\" }\nButton { id: \"b1\", parent_id: \"g2\", label: \"乙\", on_tap: \"tselect:b1\" }"
  let (x, y) = center_of(src, "a1")
  let r = lumen_dispatch(src, "selected=a1,b1", x, y)
  assert_true(count_of(r, "\"state\":\"selected=b1\"") == 1)
  assert_eq(count_of(r, "\"sel\":true"), 1)
}

///|
/// toggle 只动目标，隐藏集合里别的条目必须原样保留。
test "A23 toggle 不影响其它隐藏项" {
  let src = "Column { id: \"root\" }\nButton { id: \"btn\", parent_id: \"root\", label: \"切\", on_tap: \"toggle:pa\" }\nColumn { id: \"pa\", parent_id: \"root\" }\nColumn { id: \"pb\", parent_id: \"root\" }"
  let (x, y) = center_of(src, "btn")
  let r1 = lumen_dispatch(src, "hidden=pb", x, y)
  assert_true(count_of(r1, "\"state\":\"hidden=pb,pa\"") == 1)
  let r2 = lumen_dispatch(src, "hidden=pb,pa", x, y)
  assert_true(count_of(r2, "\"state\":\"hidden=pb\"") == 1)
  assert_eq(count_of(r2, "\"id\":\"pa\""), 1)
}

///|
/// 命中了但整条链上没人接：handled=false、状态不变——「没人管」不是错误。
test "A24 命中但无人处理" {
  let src = "Column { id: \"root\" }\nCard { id: \"card\", parent_id: \"root\" }\nText { id: \"t\", parent_id: \"card\", text: \"只是文字\" }"
  let (x, y) = center_of(src, "t")
  let r = lumen_dispatch(src, "", x, y)
  assert_true(count_of(r, "\"hit\":true") == 1)
  assert_true(count_of(r, "\"handler\":\"\"") == 1)
  assert_true(count_of(r, "\"handled\":false") == 1)
  assert_true(count_of(r, "\"state\":\"\"") == 1)
}
