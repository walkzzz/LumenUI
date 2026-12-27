///|
/// M2-AB 白盒用例（lib）：`Tabs` 的段点得动（本体育义 + `on_change`）、`E1d`（非容器不许挂子）。
/// 规格卡 docs/规格卡-M2-AB-tabs-onchange.md §4（P1–P8）、§5（顺序口径）。
///
/// 这一组要钉的两件事都不是「多画一笔」：
/// 1) 点段是**控件的定义**，不许要求页面把 id 手抄一遍（抄错静默不生效）；
/// 2) 非容器挂子必须被**拒**，不许用「静默丢弃」实现结构不合法。

///|
/// 一条 Tabs 屏：Column(pad 12, w 360) 里一条 Tabs，Tabs 下挂 n 个 Ghost Button。
/// `tabsExtra` 给 Tabs 的字段（如 on_change），`kidExtra` 给每个段的字段（如 on_tap）。
fn ab_screen(
  n : Int,
  tabsExtra : Array[(String, String)],
  kidExtra : Array[(String, String)],
) -> Array[Node] {
  let tf : Array[(String, String)] = []
  for p in tabsExtra {
    tf.push(p)
  }
  let ns : Array[Node] = [
    mk("Column", "root", "", [("width", "360"), ("padding", "12")]),
    mk("Tabs", "bar", "root", tf),
  ]
  let labels = ["\"全部\"", "\"已支付\"", "\"已取消\""]
  let mut i = 0
  while i < n && i < 3 {
    let kf : Array[(String, String)] = [("label", labels[i]), ("variant", "Ghost")]
    for p in kidExtra {
      kf.push(p)
    }
    ns.push(mk("Button", "t\{i}", "bar", kf))
    i = i + 1
  }
  ns
}

///| 按给定 state 出盒表（与 render/dispatch 同一条链）
fn ab_boxes(nodes : Array[Node], state : String) -> Array[Box] {
  let st = if state == "" { init_state(nodes) } else { parse_state(state) }
  let vis = with_drag(with_values(filter_hidden(nodes, st.hidden), st.value), st.drag)
  let base = layout_screen(vis)
  mark_view(
    apply_scroll(base, clamp_scroll(base, st.scroll)),
    st.selected,
    st.checked,
    st.disabled,
  )
}

///| 点某个盒（坐标取当前 state 的盒表里盒内 8,16 处）
fn ab_tap(nodes : Array[Node], state : String, id : String) -> Dispatch {
  let boxes = ab_boxes(nodes, state)
  let mut hit : Box? = None
  for b in boxes {
    if b.id == id {
      hit = Some(b)
    }
  }
  match hit {
    Some(b) => dispatch(nodes, state, b.x + 8, b.y + 16)
    None => {
      abort("ab_tap 找不到盒 " + id)
      dispatch(nodes, state, 0, 0)
    }
  }
}

///| 盒表里所有 sel=true 的 id（顺序按盒表）
fn ab_sels(boxes : Array[Box]) -> Array[String] {
  let out : Array[String] = []
  for b in boxes {
    if b.sel {
      out.push(b.id)
    }
  }
  out
}

///|
/// A175（P1）：点第 2 段（段上没有 `on_tap`）→ `handled=true`、`state` 是 `selected=t1`、
/// `sel` 从第 1 段搬到第 2 段。
/// 起点实测（1.29.0）：`hit=true kind=Button handler="" handled=false state=""`——点了个哑块。
test "A175 点段自动选中（本体育义）" {
  let ns = ab_screen(3, [], [])
  let r = ab_tap(ns, "", "t1")
  assert_true(r.hit)
  assert_true(r.handled)
  assert_eq(r.id, "t1")
  assert_eq(r.state, "selected=t1")
  let sels = ab_sels(r.boxes)
  assert_eq(sels.length(), 1)
  assert_eq(sels[0], "t1")
}

///|
/// A176（P2）：`Tabs { on_change: "hide:t2" }`——切段之后跑父的 `on_change`，
/// 而它看到的是**切段之后**的状态（所以 `selected=t1` 与 `hidden=t2` 同时在）。
/// 起点实测：`on_change` 完全不执行（盒数仍 5）。
test "A176 Tabs 的 on_change 在切段后执行" {
  let ns = ab_screen(3, [("on_change", "\"hide:t2\"")], [])
  let r = ab_tap(ns, "", "t1")
  assert_true(r.handled)
  assert_eq(r.state, "hidden=t2;selected=t1")
  // t2 被藏 → 盒表少一盒（5 → 4）
  assert_eq(r.boxes.length(), 4)
  let sels = ab_sels(r.boxes)
  assert_eq(sels[0], "t1")
}

///|
/// A177（P3）：段的 `on_tap` 与切段**并存**——先切段、再跑 `on_tap`。
/// `handler` 报段 id（谁接住了这一下），`action` 是段自己的动作。
test "A177 段的 on_tap 与切段并存" {
  let ns = ab_screen(3, [], [("on_tap", "\"hide:t0\"")])
  let r = ab_tap(ns, "", "t2")
  assert_true(r.handled)
  assert_eq(r.handler, "t2")
  assert_eq(r.action, "hide:t0")
  assert_eq(r.state, "hidden=t0;selected=t2")
}

///|
/// A178（P4）：`on_change` 走不通**不回滚**切段（同 S27f 的翻转口径）——
/// 宿主写错一个 id，不该让用户点了没反应。
test "A178 on_change 失败不回滚切段" {
  let ns = ab_screen(3, [("on_change", "\"show:nope\"")], [])
  let r = ab_tap(ns, "", "t1")
  assert_true(r.handled)
  assert_eq(r.state, "selected=t1")
}

///|
/// A179（P5）：`disabled` 的段点了不切——blocker 优先，`state` 一个字不动。
test "A179 禁用的段点了不切" {
  let ns = ab_screen(3, [], [])
  let r = ab_tap(ns, "disabled=t1", "t1")
  assert_true(r.hit)
  assert_true(r.blocked)
  assert_false(r.handled)
  assert_eq(r.state, "disabled=t1")
  // 首帧的 sel 仍在第 1 段
  assert_eq(ab_sels(r.boxes)[0], "t0")
}

///|
/// A180（P6）：`E1d`——`Button` 挂 `Text`，父存在但父不是容器 → 整行拒。
/// 起点实测（1.29.0）：`rej=0`、**零诊断**、子不进盒表、`mounted` 照算——「挂了等于没挂」。
test "A180 E1d 非容器挂子被拒" {
  let r = check_file([
    "Column { id: \"root\", width: 360 }",
    "Button { id: \"b\", parent_id: \"root\", label: \"按钮\" }",
    "Text { id: \"x\", parent_id: \"b\", text: \"子\" }",
  ])
  assert_eq(r.rejected, 1)
  assert_eq(r.diags.length(), 1)
  assert_eq(r.diags[0].code, "E1d")
  assert_eq(r.diags[0].line, 3)
  // root + b 两个节点，x 被拒
  assert_eq(r.nodes.length(), 2)
  // mounted 与盒表一致（不再有「mounted 4 而盒 2 个」）
  assert_eq(r.mounted, 2)
}

///|
/// A181（P7，防过度）：7 个容器各挂一子 → 一条都不许拒；父不存在仍走 `E2` 软失败。
test "A181 E1d 不误伤容器，也不接管 E2" {
  let ok = check_file([
    "Column { id: \"c\", width: 360 }",
    "Row { id: \"r\", parent_id: \"c\" }",
    "Text { id: \"t1\", parent_id: \"r\", text: \"甲\" }",
    "Stack { id: \"s\", parent_id: \"c\" }",
    "Text { id: \"t2\", parent_id: \"s\", text: \"乙\" }",
    "ScrollView { id: \"sc\", parent_id: \"c\" }",
    "Column { id: \"c2\", parent_id: \"sc\" }",
    "Dialog { id: \"d\", parent_id: \"s\" }",
    "Text { id: \"t3\", parent_id: \"d\", text: \"丙\" }",
    "Card { id: \"cd\", parent_id: \"c\" }",
    "Text { id: \"t4\", parent_id: \"cd\", text: \"丁\" }",
    "Tabs { id: \"tb\", parent_id: \"c\" }",
    "Button { id: \"tb0\", parent_id: \"tb\", label: \"段\" }",
  ])
  assert_eq(ok.rejected, 0)
  assert_eq(ok.diags.length(), 0)
  // 父还没来：E2 软失败，不是 E1d
  let missing = check_file([
    "Column { id: \"root\", width: 360 }",
    "Text { id: \"x\", parent_id: \"nope\", text: \"子\" }",
  ])
  assert_eq(missing.rejected, 0)
  assert_eq(missing.deferred, 1)
  assert_eq(missing.diags[0].code, "E2")
}

///|
/// A182（P8）：`E1d` 的连带——`Button→Text→Text` 三个节点里后两个都拒。
/// 只拒父不拒子，子会变成「父在、但父不在树里」的孤儿，盒数与节点数的等式又破一次。
test "A182 E1d 连带子节点" {
  let r = check_file([
    "Column { id: \"root\", width: 360 }",
    "Button { id: \"b\", parent_id: \"root\", label: \"按钮\" }",
    "Text { id: \"x\", parent_id: \"b\", text: \"子\" }",
    "Text { id: \"y\", parent_id: \"x\", text: \"孙\" }",
  ])
  assert_eq(r.rejected, 2)
  assert_eq(r.nodes.length(), 2)
  let codes : Array[String] = []
  for d in r.diags {
    codes.push(d.code)
  }
  assert_eq(codes.length(), 2)
  assert_eq(codes[0], "E1d")
  assert_eq(codes[1], "E1d")
}

///|
/// A183（P2 的顺序面）：`on_change` 必须看到**切段之后**的世界。
///
/// A176 钉不住顺序：`hide:t2` 与 `select:t1` 互不相干，谁先谁后终态一样。
/// 能分辨的是「on_change 改选中」：`Tabs { on_change: "select:t2" }` 点第 2 段，
/// 若 on_change 在切段之后 → 终态 `selected=t2`（它覆盖了本体的选择）；
/// 若在切段之前 → 本体随后又把选中拉回 t1，终态 `selected=t1`。
test "A183 on_change 看到切段之后的世界（顺序可分辨）" {
  let ns = ab_screen(3, [("on_change", "\"select:t2\"")], [])
  let r = ab_tap(ns, "", "t1")
  assert_true(r.handled)
  assert_eq(r.state, "selected=t2")
  assert_eq(ab_sels(r.boxes)[0], "t2")
}
///|
/// A184（P1 的边界）：`Tabs` 下挂的若不是 `Button`（这里是 `Checkbox`），
/// 两条本体语义是否都成立？
///
/// 判据是「父是不是 Tabs」，不是「自己是不是 Button」（E98：段是节点不是一种组件），
/// 所以两义都该成立：先翻自己（`checked=cb1`）、再切段（`selected=cb1`）。
/// 这条不是「我们顺手让它也能过」——变异 AB-14 曾把这个判断写成本体互斥且**无任何用例**
/// 能看出差别，等于实现里躺着一个没人定的语义。这一条就是把它定下来：
/// **本体语义按来源各自成立，不互斥**（一个节点既可以是开关，也可以是父容器的段）。
test "A184 Tabs 下的开关：翻转与切段两义并存" {
  let ns : Array[Node] = [
    mk("Column", "root", "", [("width", "360"), ("padding", "12")]),
    mk("Tabs", "bar", "root", []),
    mk("Button", "t0", "bar", [("label", "\"甲\""), ("variant", "Ghost")]),
    mk("Checkbox", "cb1", "bar", [("label", "\"乙\"")]),
  ]
  let r = ab_tap(ns, "", "cb1")
  assert_true(r.handled)
  // 翻自己
  assert_true(r.state.contains("checked=cb1"))
  // 切段（父是 Tabs）
  assert_true(r.state.contains("selected=cb1"))
  // 同父互斥仍然只留一个 sel
  assert_eq(ab_sels(r.boxes).length(), 1)
}
