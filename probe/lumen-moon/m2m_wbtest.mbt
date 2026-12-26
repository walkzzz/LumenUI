///|
/// M2-M：`on_change` 执行 + `enabled` 变成状态（`disabled` 第七段）。
/// 规格卡：docs/规格卡-M2-M-onchange-enabled.md
///
/// 这些用例在实现之前必须红：`UiState.disabled` 与四参 `mark_view` 都还不存在。
/// 红过之后它们钉的是四件事——
///   ① `en` 的真相在 state，不在声明；
///   ② 勾一下就真能把别的按钮打开；
///   ③ 禁用优先于翻转（M2-J 的拦截不许被本段绕开）；
///   ④ `on_change` 看到的是**翻转之后**的状态。
///
/// 判据口径（E55/E59）：判字段取对象比布尔值；判差异必须控制变量。

///| 本地 helper：按 id 找盒
fn m2m_find(boxes : Array[Box], id : String) -> Box {
  for b in boxes {
    if b.id == id {
      return b
    }
  }
  abort("m2m_find 找不到盒 " + id)
}

///| 跑一个动作，回 (成功?, 规范化后的 state 串)
fn m2m_act(nodes : Array[Node], state : String, action : String) -> (Bool, String) {
  let st = if state == "" { init_state(nodes) } else { parse_state(state) }
  let (ok, ns) = apply_action(nodes, action, st)
  (ok, encode_state(ns))
}

///| 按给定 state 出盒表，走与 render/dispatch 同一条链（mark_view 收口）
fn m2m_boxes(nodes : Array[Node], state : String) -> Array[Box] {
  let st = if state == "" { init_state(nodes) } else { parse_state(state) }
  let vis = with_values(filter_hidden(nodes, st.hidden), st.value)
  let base = layout_screen(vis)
  mark_view(
    apply_scroll(base, clamp_scroll(base, st.scroll)),
    st.selected,
    st.checked,
    st.disabled,
  )
}

///| 点一下某个盒（坐标从当前 state 的盒表取）
fn m2m_tap(nodes : Array[Node], state : String, id : String) -> Dispatch {
  let b = m2m_find(m2m_boxes(nodes, state), id)
  dispatch(nodes, state, b.x + 8, b.y + 16)
}

///|
/// S27：`disabled` 段读写——去重、空集合不写段、可与其它段共存。
test "S27 disabled 段的读写" {
  let st = parse_state("disabled=a,b")
  assert_eq(st.disabled.length(), 2)
  assert_eq(st.disabled[0], "a")
  assert_eq(encode_state(st), "disabled=a,b")
  // 重复只收一次
  assert_eq(encode_state(parse_state("disabled=x,x,y")), "disabled=x,y")
  // 空集合不写段
  assert_eq(encode_state(parse_state("")), "")
  assert_eq(encode_state(parse_state("disabled=")), "")
}

///|
/// S27b：六段齐时段序固定 hidden -> selected -> checked -> disabled -> scroll -> value。
test "S27b 六段段序" {
  let st = parse_state("value=a:1;scroll=g:8;disabled=d;checked=c;selected=s;hidden=h")
  assert_eq(
    encode_state(st),
    "hidden=h;selected=s;checked=c;disabled=d;scroll=g:8;value=a:1",
  )
}

///|
/// S27c：`disable` / `enable` 幂等；target 不存在或不是三种组件时走不通。
test "S27c disable/enable 动词" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8 }",
    "Button { id: \"b\", parent_id: \"root\", label: \"按钮\" }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"勾\" }",
    "Text { id: \"t\", parent_id: \"root\", text: \"文字\" }",
  ]
  let nodes = check_file(src).nodes
  let (ok1, s1) = m2m_act(nodes, "", "disable:b")
  assert_eq(ok1, true)
  assert_eq(s1, "disabled=b")
  // 幂等
  let (ok2, s2) = m2m_act(nodes, s1, "disable:b")
  assert_eq(ok2, true)
  assert_eq(s2, "disabled=b")
  // enable 幂等（不在集合里也算成功）
  let (ok3, s3) = m2m_act(nodes, "", "enable:b")
  assert_eq(ok3, true)
  assert_eq(s3, "")
  let (ok4, s4) = m2m_act(nodes, "disabled=b", "enable:b")
  assert_eq(ok4, true)
  assert_eq(s4, "")
  // 追加按动作顺序
  let (ok5, s5) = m2m_act(nodes, "disabled=b", "disable:cb")
  assert_eq(ok5, true)
  assert_eq(s5, "disabled=b,cb")
  // 非三种组件：失败且 state 不动
  let (ok6, s6) = m2m_act(nodes, "", "disable:t")
  assert_eq(ok6, false)
  assert_eq(s6, "")
  // 不存在：失败且 state 不动
  let (ok7, s7) = m2m_act(nodes, "disabled=b", "disable:nope")
  assert_eq(ok7, false)
  assert_eq(s7, "disabled=b")
}

///|
/// S27d：`en` 由 state 决定——声明 `enabled:false` 只是初值。
///
/// 这条是本段最危险的一条：state 里没有 `disabled` 段 = 没有任何人被禁用 = 全可用。
test "S27d en 由 state 覆盖声明" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8 }",
    "Button { id: \"off\", parent_id: \"root\", label: \"声明禁用\", enabled: false }",
    "Button { id: \"on\", parent_id: \"root\", label: \"声明可用\" }",
  ]
  let nodes = check_file(src).nodes
  // 空 state：折声明
  let r0 = m2m_boxes(nodes, "")
  assert_eq(m2m_find(r0, "off").en, false)
  assert_eq(m2m_find(r0, "on").en, true)
  // 有 state 但没有 disabled 段：声明不再生效，全部可用
  let r1 = m2m_boxes(nodes, "hidden=nope")
  assert_eq(m2m_find(r1, "off").en, true)
  assert_eq(m2m_find(r1, "on").en, true)
  // 明确禁用另一个
  let r2 = m2m_boxes(nodes, "disabled=on")
  assert_eq(m2m_find(r2, "off").en, true)
  assert_eq(m2m_find(r2, "on").en, false)
}

///|
/// S27e：`on_change` 真的执行——勾一下就真能把别的按钮关掉。
test "S27e on_change 真执行" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Checkbox { id: \"agree\", parent_id: \"root\", label: \"我同意\", on_change: \"disable:submit\" }",
    "Button { id: \"submit\", parent_id: \"root\", label: \"提交\" }",
  ]
  let nodes = check_file(src).nodes
  let d = m2m_tap(nodes, "", "agree")
  assert_eq(d.hit, true)
  assert_eq(d.handled, true)
  // 翻转发生
  assert_eq(d.state.contains("checked=agree"), true)
  // 副作用也发生
  assert_eq(d.state.contains("disabled=submit"), true)
  assert_eq(m2m_find(d.boxes, "submit").en, false)
}

///|
/// S27f：`on_change` 走不通时**不撤销翻转**，handled 仍 true。
test "S27f on_change 失败不回滚翻转" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Checkbox { id: \"agree\", parent_id: \"root\", label: \"我同意\", on_change: \"disable:nope\" }",
    "Button { id: \"submit\", parent_id: \"root\", label: \"提交\" }",
  ]
  let nodes = check_file(src).nodes
  let d = m2m_tap(nodes, "", "agree")
  assert_eq(d.handled, true)
  assert_eq(d.state, "checked=agree")
  assert_eq(m2m_find(d.boxes, "submit").en, true)
}

///|
/// S27g：禁用优先——禁用的开关点了不翻，`on_change` 也不许跑。
test "S27g blocker 在 toggle 之前" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Checkbox { id: \"agree\", parent_id: \"root\", label: \"我同意\", enabled: false, on_change: \"disable:submit\" }",
    "Button { id: \"submit\", parent_id: \"root\", label: \"提交\" }",
  ]
  let nodes = check_file(src).nodes
  // 先确认它确实被折进 disabled 段，且盒子确实是禁用的
  // 空 state 在 M2-M 之后意味着「没人被禁用」，所以这里必须先取初态——
  // 断言的是「声明 enabled:false 真被折进了 disabled 段」这条链，不是放水。
  let s0 = encode_state(init_state(nodes))
  assert_eq(s0, "disabled=agree")
  let r0 = m2m_boxes(nodes, s0)
  assert_eq(m2m_find(r0, "agree").en, false)
  let d = m2m_tap(nodes, s0, "agree")
  assert_eq(d.hit, true)
  assert_eq(d.blocked, true)
  assert_eq(d.handled, false)
  // 一个字都不动：没翻、没跑 on_change，disabled 段原样回来
  assert_eq(d.state, s0)
  assert_eq(m2m_find(d.boxes, "submit").en, true)
}

///|
/// S27h：`on_change` 看到的是**翻转之后**的状态。
///
/// 用自指的 `check:agree` 来分辨顺序：
///   先 toggle 再 on_change → off→on，on_change 再 check（幂等）→ 最终 on；
///   先 on_change 再 toggle → on_change 先 check 成 on，然后 toggle 又翻成 off → 最终 off。
test "S27h on_change 看到新状态" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Checkbox { id: \"agree\", parent_id: \"root\", label: \"我同意\", on_change: \"check:agree\" }",
  ]
  let nodes = check_file(src).nodes
  let d = m2m_tap(nodes, "", "agree")
  assert_eq(d.handled, true)
  assert_eq(d.state, "checked=agree")
  assert_eq(m2m_find(d.boxes, "agree").on, true)
}
