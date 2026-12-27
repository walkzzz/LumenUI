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
test "A03 lumen_corpus：12 屏且能被 lumen_layout 全部布局" {
  let c = lumen_corpus()
  assert_eq(count_of(c, "\"name\":"), 12)
  // 语料里的换行必须被转义成 \n，否则 JSON 解析会断
  assert_true(count_of(c, "\\n") >= 10)
  assert_eq(count_of(c, "\"source\":\""), 12)
  // 第 11 屏是受控输入屏：语料里必须真有 TextField 与 text_from
  assert_true(count_of(c, "TextField {") >= 3)
  assert_true(count_of(c, "text_from:") >= 1)
  // 第 12 屏（M2-AI）是提交中屏：`loading: true` 必须在语料里真的出现一次，
  // 否则「判据覆盖 loading」就只是在测小屏，语料里一个都没有（D90 的老路）。
  assert_eq(count_of(c, "loading: true"), 1)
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
  assert_eq(lumen_version(), API_VERSION)
  assert_true(count_of(one, "\"version\":\"" + lumen_version() + "\"") == 1)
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
  assert_eq(lumen_version(), API_VERSION)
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
  assert_eq(lumen_version(), API_VERSION)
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
  assert_eq(lumen_version(), API_VERSION)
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

// ===== M2-B 滚动视口与裁剪 =====

///|
fn idx_after(s : String, sub : String, from : Int) -> Int {
  let mut i = from
  while i + sub.length() <= s.length() {
    if s[i:i + sub.length()].to_owned() == sub {
      return i
    }
    i = i + 1
  }
  -1
}

///|
/// 从盒表 JSON 里按 id 取某个字段的原始值（布尔/数字/带引号字符串都返回字面量）。
/// 盒表字段顺序固定（layout_json 写死），所以这里可以只扫一段窗口，不必上 JSON 解析器。
fn box_field(json : String, id : String, key : String) -> String {
  let start = idx_after(json, "\"id\":\"" + id + "\"", 0)
  if start < 0 {
    return ""
  }
  let k = idx_after(json, "\"" + key + "\":", start)
  if k < 0 {
    return ""
  }
  let v0 = k + key.length() + 3
  if v0 >= json.length() {
    return ""
  }
  if json[v0] == 34 {
    let mut j = v0 + 1
    while j < json.length() && json[j] != 34 {
      j = j + 1
    }
    return json[v0 + 1:j].to_owned()
  }
  let mut j = v0
  while j < json.length() && json[j] != 44 && json[j] != 125 {
    j = j + 1
  }
  json[v0:j].to_owned()
}

///|
fn box_vis(json : String, id : String) -> String {
  box_field(json, id, "vis")
}

///|
fn boxes_part(json : String) -> String {
  let i = idx_after(json, "\"boxes\":", 0)
  if i < 0 {
    ""
  } else {
    let rest = json[i:]
    let j = rest.find("]")
    match j {
      None => rest.to_owned()
      Some(n) => rest[:n + 1].to_owned()
    }
  }
}

///|
/// 10_feed 的等价小语料（6 行 × 48 高 = 288，视口 220 → 允许滚 68）。
fn feed_src() -> String {
  "Column { id: \"root\", spacing: 8, padding: 12 }\nScrollView { id: \"feed\", parent_id: \"root\", height: 220, padding: 0 }\nListTile { id: \"f1\", parent_id: \"feed\", title: \"条目 1\" }\nListTile { id: \"f2\", parent_id: \"feed\", title: \"条目 2\" }\nListTile { id: \"f3\", parent_id: \"feed\", title: \"条目 3\" }\nListTile { id: \"f4\", parent_id: \"feed\", title: \"条目 4\" }\nListTile { id: \"f5\", parent_id: \"feed\", title: \"条目 5\" }\nListTile { id: \"f6\", parent_id: \"feed\", title: \"条目 6\" }\nButton { id: \"more\", parent_id: \"root\", label: \"下一屏\", on_tap: \"scrollby:feed=96\" }\nButton { id: \"to_top\", parent_id: \"root\", label: \"回顶\", on_tap: \"scrollto:feed=0\" }"
}

///|
/// B01 越界钳位：请求滚 9999，回包必须是 68；负数被钳成 0，状态里连这一段都不留。
test "B01 滚动越界钳位" {
  let src = feed_src()
  let r = lumen_dispatch(src, "scroll=feed:9999", 5000, 5000)
  assert_true(count_of(r, "\"state\":\"scroll=feed:68\"") == 1)
  let r2 = lumen_dispatch(src, "scroll=feed:-5", 5000, 5000)
  assert_true(count_of(r2, "\"state\":\"\"") == 1)
  assert_eq(count_of(r2, "scroll="), 0)
}

///|
/// B02 滚出视口的行仍在盒表里，但 vis=false；部分可见的行 vis 仍为 true。
test "B02 滚出视口的盒存在但不可见" {
  let r = lumen_dispatch(feed_src(), "scroll=feed:68", 5000, 5000)
  assert_eq(count_of(r, "\"id\":\"f1\""), 1)
  assert_eq(box_vis(r, "f1"), "false")
  assert_eq(box_vis(r, "f2"), "true")
  assert_eq(box_vis(r, "f6"), "true")
  assert_eq(box_field(r, "feed", "clip"), "")
  assert_eq(box_field(r, "f1", "clip"), "feed")
}

///|
/// B03 同一点换盒：滚 48 之后，原来 f2 中心的坐标必须命中 f3。
test "B03 滚动后同一坐标命中不同的行" {
  let src = feed_src()
  let (fx, fy) = center_of(src, "f2")
  let before = lumen_hittest(src, fx, fy)
  assert_true(count_of(before, "\"id\":\"f2\"") == 1)
  let after = lumen_dispatch(src, "scroll=feed:48", fx, fy)
  // 只认回包头部的 hit id：盒表里也有 `"id":"f3"`，光数出现次数会数到两个
  assert_true(count_of(after, "\"hit\":true,\"id\":\"f3\"") == 1)
  assert_true(count_of(after, "\"handled\":false") == 1)
}

///|
/// B04 被裁掉的行不可命中：滚到底后点 f1 所在的屏外坐标，必须是 hit=false。
test "B04 屏外的盒不参与命中" {
  let src = feed_src()
  let (fx, _) = center_of(src, "f2")
  // 滚 68 后 f1 移到 y=-56..-8，屏内不存在这个点
  let r = lumen_dispatch(src, "scroll=feed:68", fx, -20)
  assert_true(count_of(r, "\"hit\":false") == 1)
  assert_true(count_of(r, "\"state\":\"scroll=feed:68\"") == 1)
}

///|
/// B05 动作：scrollby 被执行并钳位；scrollto 回 0；目标不是滚动容器 → 不执行。
test "B05 scrollby / scrollto / 非法目标" {
  let src = feed_src()
  let (mx, my) = center_of(src, "more")
  let r1 = lumen_dispatch(src, "", mx, my)
  assert_true(count_of(r1, "\"handled\":true") == 1)
  assert_true(count_of(r1, "\"state\":\"scroll=feed:68\"") == 1)
  let (tx, ty) = center_of(src, "to_top")
  let r2 = lumen_dispatch(src, "scroll=feed:68", tx, ty)
  assert_true(count_of(r2, "\"handled\":true") == 1)
  assert_true(count_of(r2, "\"state\":\"\"") == 1)
  let bad = "Column { id: \"root\" }\nButton { id: \"b1\", parent_id: \"root\", label: \"坏\", on_tap: \"scrollby:nope=10\" }"
  let (bx, by) = center_of(bad, "b1")
  let r3 = lumen_dispatch(bad, "", bx, by)
  assert_true(count_of(r3, "\"handled\":false") == 1)
  assert_true(count_of(r3, "\"state\":\"\"") == 1)
}

///|
/// B06 往返可逆：0 → 68 → 0，盒表逐字节相同。
test "B06 滚动往返盒表相同" {
  let src = feed_src()
  let base = boxes_part(lumen_dispatch(src, "", 5000, 5000))
  let (mx, my) = center_of(src, "more")
  let s1 = lumen_dispatch(src, "", mx, my)
  assert_true(count_of(s1, "\"state\":\"scroll=feed:68\"") == 1)
  let (tx, ty) = center_of(src, "to_top")
  let back = lumen_dispatch(src, "scroll=feed:68", tx, ty)
  assert_eq(count_of(back, "\"state\":\"\"") , 1)
  assert_true(boxes_part(back) == base)
  assert_true(base.length() > 200)
}

///|
/// B07 滚动动词的失败面与累加：缺 `=`、偏移不是数字都要整步失败；
/// 同一容器第二次 scrollby 要在已有偏移上累加（不是覆盖）。
/// 失败面不写清楚，宿主会看到「点了没反应但 handled=true」这种最坏结果。
test "B07 滚动动词的失败面与累加" {
  // 缺 `=`：目标写成裸 id
  let noeq = "Column { id: \"root\" }\nScrollView { id: \"sv\", parent_id: \"root\", height: 100 }\nButton { id: \"b1\", parent_id: \"root\", label: \"甲\", on_tap: \"scrollto:sv\" }"
  let (ex, ey) = center_of(noeq, "b1")
  let re = lumen_dispatch(noeq, "", ex, ey)
  assert_true(count_of(re, "\"handled\":false") == 1)
  assert_true(count_of(re, "\"state\":\"\"") == 1)

  // 偏移不是数字：不许把 abc 当 0 处理掉
  let nonnum = "Column { id: \"root\" }\nScrollView { id: \"sv\", parent_id: \"root\", height: 100 }\nButton { id: \"b1\", parent_id: \"root\", label: \"甲\", on_tap: \"scrollto:sv=abc\" }"
  let (nx, ny) = center_of(nonnum, "b1")
  let rn = lumen_dispatch(nonnum, "", nx, ny)
  assert_true(count_of(rn, "\"handled\":false") == 1)

  // 累加：已有 20，再 scrollby 10 → 30
  let acc = "Column { id: \"root\" }\nScrollView { id: \"feed\", parent_id: \"root\", height: 100 }\nListTile { id: \"a\", parent_id: \"feed\", title: \"甲\" }\nListTile { id: \"b\", parent_id: \"feed\", title: \"乙\" }\nListTile { id: \"c\", parent_id: \"feed\", title: \"丙\" }\nListTile { id: \"d\", parent_id: \"feed\", title: \"丁\" }\nListTile { id: \"e\", parent_id: \"feed\", title: \"戊\" }\nButton { id: \"go\", parent_id: \"root\", label: \"下\", on_tap: \"scrollby:feed=10\" }"
  let (gx, gy) = center_of(acc, "go")
  let ra = lumen_dispatch(acc, "scroll=feed:20", gx, gy)
  assert_true(count_of(ra, "\"handled\":true") == 1)
  assert_true(count_of(ra, "\"state\":\"scroll=feed:30\"") == 1)
}

// ===== M2-C 受控输入 =====

///|
/// 盒表 JSON 里的整数取出来比较。`to_int` 是 lib 包的私有函数，api 包拿不到，这里自带一个。
fn int_of_str(s : String) -> Int {
  if s.length() == 0 {
    return -1
  }
  let mut n = 0
  let mut i = 0
  while i < s.length() {
    let c = s[i]
    if c >= 48 && c <= 57 {
      n = n * 10 + (c.to_int() - 48)
    } else {
      return -1
    }
    i = i + 1
  }
  n
}

///|
/// 带回显的表单（echo 放在 Row 里才会按字数收窄——纵向容器里的 Text 是块级、占满宽度）
fn form_src() -> String {
  "Column { id: \"root\", spacing: 12, padding: 24 }\nTextField { id: \"mail\", parent_id: \"root\", placeholder: \"邮箱\", max_chars: 32 }\nRow { id: \"r1\", parent_id: \"root\" }\nText { id: \"echo\", parent_id: \"r1\", text_from: \"mail\", size: 14 }\nTextField { id: \"bio\", parent_id: \"root\", placeholder: \"简介\", max_chars: 10 }\nText { id: \"note\", parent_id: \"root\", text: \"上限 10 字\", size: 12 }"
}

///|
/// 不带回显的同构表单：用来钉「输入不许引起重排」
fn form_plain_src() -> String {
  "Column { id: \"root\", spacing: 12, padding: 24 }\nTextField { id: \"bio\", parent_id: \"root\", placeholder: \"简介\", max_chars: 10 }\nText { id: \"note\", parent_id: \"root\", text: \"上限 10 字\", size: 12 }"
}

///|
/// 带 on_change 钩子的表单：一条指向必然失败的动作（滚一个非滚动容器）
fn form_hook_src() -> String {
  "Column { id: \"root\" }\nTextField { id: \"code\", parent_id: \"root\", placeholder: \"验证码\", on_change: \"scrollto:root=1\" }\nTextField { id: \"ok\", parent_id: \"root\", placeholder: \"备注\", on_change: \"select:ok\" }"
}

///|
/// I01 输入生效：值进状态、进盒 label；无值时显示占位符并标 ph=true。
test "I01 输入生效：值进状态与盒" {
  let r = lumen_input(form_src(), "", "mail", "a@b.c")
  assert_true(count_of(r, "\"handled\":true") == 1)
  assert_true(count_of(r, "\"state\":\"value=mail:a@b.c\"") == 1)
  assert_eq(box_field(r, "mail", "label"), "a@b.c")
  assert_eq(box_field(r, "mail", "ph"), "false")
  let r0 = lumen_input(form_src(), "", "mail", "")
  assert_eq(box_field(r0, "mail", "label"), "邮箱")
  assert_eq(box_field(r0, "mail", "ph"), "true")
  // 源码里写死的 value 也要能显示（初始值，不是占位符）
  let src = "Column { id: \"root\" }\nTextField { id: \"m\", parent_id: \"root\", value: \"init\", placeholder: \"邮箱\" }"
  let r1 = lumen_layout(src)
  assert_eq(box_field(r1, "m", "label"), "init")
  assert_eq(box_field(r1, "m", "ph"), "false")
}

///|
/// I02 无回显不重排：几何逐字段相同、label 必须换。
/// 整段盒表比字节是错的口径——值改了 label 是**应该**的，不变式只关几何。
test "I02 无回显不重排：几何逐字段不变、label 变" {
  let src = form_plain_src()
  let a = lumen_input(src, "", "bio", "")
  let b = lumen_input(src, "", "bio", "hello")
  assert_true(count_of(b, "\"state\":\"value=bio:hello\"") == 1)
  for id in ["root", "bio", "note"] {
    for k in ["x", "y", "w", "h", "vis", "clip"] {
      assert_eq(box_field(a, id, k), box_field(b, id, k))
    }
  }
  assert_eq(box_field(a, "bio", "label"), "简介")
  assert_eq(box_field(b, "bio", "label"), "hello")
  assert_eq(box_field(a, "bio", "ph"), "true")
  assert_eq(box_field(b, "bio", "ph"), "false")
}

///|
/// I03 回显才重排：只有被回显的 Text 变宽，其余盒（含它自己的高度）一格不动。
test "I03 回显重排：只有被回显的 Text 变宽" {
  let src = form_src()
  let a = lumen_input(src, "", "mail", "ab")
  let b = lumen_input(src, "", "mail", "abcdefgh")
  let wa = int_of_str(box_field(a, "echo", "w"))
  let wb = int_of_str(box_field(b, "echo", "w"))
  assert_true(wb > wa)
  assert_true(wa > 0)
  assert_eq(box_field(a, "echo", "h"), box_field(b, "echo", "h"))
  for id in ["root", "mail", "bio", "note", "r1"] {
    for k in ["x", "y", "w", "h"] {
      assert_eq(box_field(a, id, k), box_field(b, id, k))
    }
  }
}

///|
/// I04 上限按码点：ASCII 截 10、中文截 10、emoji 截 10（不是 10 个码元 = 5 个 emoji）。
/// 期望值用循环拼，不手写长串——手写数错个数会让用例报错却看着像实现错。
test "I04 max_chars 按码点截断（走 API）" {
  let r = lumen_input(form_src(), "", "bio", "abcdefghijklmn")
  assert_true(count_of(r, "\"state\":\"value=bio:abcdefghij\"") == 1)
  // 输入 14 个汉字 → 只留 10 个（第 11 个必须真的没了，不能是「本来就只有 10 个」）
  let mut long_cjk = ""
  let mut ten_cjk = ""
  let mut i = 0
  while i < 14 {
    long_cjk = long_cjk + "你好世界"
    i = i + 4
  }
  i = 0
  while i < 10 {
    ten_cjk = ten_cjk + "你好世界"
    i = i + 4
  }
  // long_cjk = 16 字、ten_cjk = 12 字，后者仍超限，改用前 10 字的子串做期望
  assert_true(long_cjk.char_length().to_int() == 16)
  let expect_cjk = ten_cjk[:10].to_owned()
  let r2 = lumen_input(form_src(), "", "bio", long_cjk)
  assert_true(count_of(r2, "\"state\":\"value=bio:" + expect_cjk + "\"") == 1)
  // 14 个 emoji（28 码元）→ 留 10 个（20 码元）：按码元截会只剩 5 个 emoji + 半个代理对
  let mut long_e = ""
  let mut ten_e = ""
  i = 0
  while i < 14 {
    long_e = long_e + "👍"
    i = i + 1
  }
  i = 0
  while i < 10 {
    ten_e = ten_e + "👍"
    i = i + 1
  }
  let r3 = lumen_input(form_src(), "", "bio", long_e)
  assert_true(count_of(r3, "\"state\":\"value=bio:" + ten_e + "\"") == 1)
  assert_true(count_of(r3, "value=bio:👍👍👍👍👍👍👍👍👍👍👍") == 0)
}

///|
/// I05 失败面：目标不是 TextField、或根本不存在 → handled=false 且状态逐字节不变。
test "I05 失败面：目标非输入框不动状态" {
  let src = form_src()
  let r = lumen_input(src, "value=bio:x", "root", "zzz")
  assert_true(count_of(r, "\"handled\":false") == 1)
  assert_true(count_of(r, "\"state\":\"value=bio:x\"") == 1)
  let r2 = lumen_input(src, "value=bio:x", "nope", "zzz")
  assert_true(count_of(r2, "\"handled\":false") == 1)
  assert_true(count_of(r2, "\"state\":\"value=bio:x\"") == 1)
}

///|
/// I06 原子性：on_change 指向失败动作时，整次输入不生效（不允许「字进去了但钩子没跑」）。
test "I06 on_change 失败则整次输入不生效" {
  let r = lumen_input(form_hook_src(), "", "code", "123")
  assert_true(count_of(r, "\"handled\":false") == 1)
  assert_true(count_of(r, "\"state\":\"\"") == 1)
  let r2 = lumen_input(form_hook_src(), "", "ok", "hi")
  assert_true(count_of(r2, "\"handled\":true") == 1)
  assert_true(count_of(r2, "\"state\":\"selected=ok;value=ok:hi\"") == 1)
}

///|
/// I07 四段共存：编码顺序稳定（hidden→selected→scroll→value），越界偏移照旧被钳。
test "I07 四段共存与钳位" {
  let r = lumen_dispatch(feed_src(), "value=f1:x;scroll=feed:9999", 5000, 5000)
  assert_true(count_of(r, "\"state\":\"scroll=feed:68;value=f1:x\"") == 1)
  let r2 = lumen_dispatch(
    feed_src(),
    "hidden=nope;selected=f2;scroll=feed:8;value=f1:甲~1乙",
    5000,
    5000,
  )
  assert_true(count_of(r2, "\"state\":\"hidden=nope;selected=f2;scroll=feed:8;value=f1:甲~1乙\"") == 1)
}
