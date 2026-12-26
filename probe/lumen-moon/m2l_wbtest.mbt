///|
/// M2-L：`checked` 段与点击翻转。规格卡：docs/规格卡-M2-L-checked-state.md
///
/// 这些用例在实现之前必须红——它们钉的是「库不知道你点过」这件事。
/// S26f 是最狠的一条：它要求 state 里没有 `checked` 段就是全部关，
/// 而 M2-K 的 `Box.on` 直接读声明，所以这条会把 `on_of` 那条路当场证伪。
///
/// 判据口径（E55/E59）：判字段取对象比布尔值；判「差异来自哪个字段」必须控制变量。

///| 本地 helper：按 id 找盒
fn m2l_find(boxes : Array[Box], id : String) -> Box {
  for b in boxes {
    if b.id == id {
      return b
    }
  }
  abort("m2l_find 找不到盒 " + id)
}

///| 跑一串动作，回 (成功?, 规范化后的 state 串)
fn m2l_act(nodes : Array[Node], state : String, action : String) -> (Bool, String) {
  let st = if state == "" { init_state(nodes) } else { parse_state(state) }
  let (ok, ns) = apply_action(nodes, action, st)
  (ok, encode_state(ns))
}

///| 按给定 state 出盒表，走与 render/dispatch 同一条链（mark_view 收口）
fn m2l_boxes(nodes : Array[Node], state : String) -> Array[Box] {
  let st = if state == "" { init_state(nodes) } else { parse_state(state) }
  let vis = with_values(filter_hidden(nodes, st.hidden), st.value)
  let base = layout_screen(vis)
  mark_view(apply_scroll(base, clamp_scroll(base, st.scroll)), st.selected, st.checked, st.disabled)
}

///|
/// S26：`checked` 段能读能写，段内 id 不重复，空集合不写段。
test "S26 checked 段的读写" {
  let st = parse_state("checked=cb,sw")
  assert_eq(st.checked.length(), 2)
  assert_eq(st.checked[0], "cb")
  assert_eq(encode_state(st), "checked=cb,sw")
  let dup = parse_state("checked=cb,cb,sw")
  assert_eq(dup.checked.length(), 2)
  assert_eq(encode_state(parse_state("")), "")
  assert_eq(encode_state(parse_state("hidden=x")), "hidden=x")
}

///|
/// S26b：五段齐时编码顺序固定 hidden -> selected -> checked -> scroll -> value。
test "S26b 段序稳定" {
  let st = parse_state("value=a:1;scroll=g:8;checked=cb;selected=t;hidden=h")
  assert_eq(encode_state(st), "hidden=h;selected=t;checked=cb;scroll=g:8;value=a:1")
}

///|
/// S26c：`check` / `uncheck` / `togglecheck` 三个动词，幂等与翻转。
test "S26c 三个开关动词" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8 }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"记住我\" }",
    "Switch { id: \"sw\", parent_id: \"root\", label: \"推送\" }",
  ]
  let nodes = check_file(src).nodes
  let (ok1, s1) = m2l_act(nodes, "", "check:cb")
  assert_eq(ok1, true)
  assert_eq(s1, "checked=cb")
  // check 幂等：连着两次只留一个
  let (ok2, s2) = m2l_act(nodes, s1, "check:cb")
  assert_eq(ok2, true)
  assert_eq(s2, "checked=cb")
  // uncheck 幂等：不在集合里也成功
  let (ok3, s3) = m2l_act(nodes, "", "uncheck:cb")
  assert_eq(ok3, true)
  assert_eq(s3, "")
  // togglecheck 翻转
  let (ok4, s4) = m2l_act(nodes, "", "togglecheck:cb")
  assert_eq(ok4, true)
  assert_eq(s4, "checked=cb")
  let (ok5, s5) = m2l_act(nodes, s4, "togglecheck:cb")
  assert_eq(ok5, true)
  assert_eq(s5, "")
  // 追加顺序按动作顺序
  let (ok6, s6) = m2l_act(nodes, "checked=cb", "check:sw")
  assert_eq(ok6, true)
  assert_eq(s6, "checked=cb,sw")
}

///|
/// S26d：target 不存在时不许静默成功（与 `show` 同纪律）。
test "S26d 目标不存在就走不通" {
  let src : Array[String] = ["Column { id: \"root\", spacing: 8 }"]
  let nodes = check_file(src).nodes
  let (ok, s) = m2l_act(nodes, "checked=cb", "togglecheck:nope")
  assert_eq(ok, false)
  assert_eq(s, "checked=cb")
}

///|
/// S26e：target 不是开关时不许假装有语义。
test "S26e 对非开关用开关动词走不通" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8 }",
    "Button { id: \"b\", parent_id: \"root\", label: \"按钮\" }",
    "Text { id: \"t\", parent_id: \"root\", text: \"文字\" }",
  ]
  let nodes = check_file(src).nodes
  for tgt in ["b", "t"] {
    let (ok, s) = m2l_act(nodes, "", "togglecheck:" + tgt)
    assert_eq(ok, false)
    assert_eq(s, "")
  }
}

///|
/// S26f：`Box.on` 由 state 决定，不再直接读声明。
///
/// 声明写 `checked: true` 只是**初值**；一旦宿主递进来一份不含 `checked` 段的 state，
/// 那就是「全部关」——state 是唯一真相（与 M2-G 在 `sel` 上的结论同构）。
test "S26f on 由 state 覆盖声明" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8 }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"记住我\", checked: true }",
    "Switch { id: \"sw\", parent_id: \"root\", label: \"推送\", on: true }",
  ]
  let nodes = check_file(src).nodes
  // 空 state：折声明，两个都开
  let r0 = m2l_boxes(nodes, "")
  assert_eq(m2l_find(r0, "cb").on, true)
  assert_eq(m2l_find(r0, "sw").on, true)
  // 有 state 但里面没有 checked 段：声明不再生效，全部关
  let r1 = m2l_boxes(nodes, "hidden=nope")
  assert_eq(m2l_find(r1, "cb").on, false)
  assert_eq(m2l_find(r1, "sw").on, false)
  // state 里明确写了一个：只有它开
  let r2 = m2l_boxes(nodes, "checked=sw")
  assert_eq(m2l_find(r2, "cb").on, false)
  assert_eq(m2l_find(r2, "sw").on, true)
}

///|
/// S26g：未知段不许静默丢弃——原样保留在回包 state 里。
test "S26g 未知段保留" {
  assert_eq(encode_state(parse_state("foo=bar")), "foo=bar")
  let out = encode_state(parse_state("foo=bar;hidden=x"))
  assert_eq(out.contains("hidden=x"), true)
  assert_eq(out.contains("foo=bar"), true)
}

///|
/// S26h：点 Checkbox / Switch 自动翻转，不需要写 `on_tap`。
test "S26h 点击自动翻转" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Checkbox { id: \"cb\", parent_id: \"root\", label: \"记住我\" }",
  ]
  let nodes = check_file(src).nodes
  let boxes = m2l_boxes(nodes, "")
  let cb = m2l_find(boxes, "cb")
  let d1 = dispatch(nodes, "", cb.x + 8, cb.y + 16)
  assert_eq(d1.hit, true)
  assert_eq(d1.handled, true)
  assert_eq(d1.state, "checked=cb")
  // 再点一次：翻转回去，段消失
  let boxes2 = m2l_boxes(nodes, d1.state)
  let cb2 = m2l_find(boxes2, "cb")
  let d2 = dispatch(nodes, d1.state, cb2.x + 8, cb2.y + 16)
  assert_eq(d2.handled, true)
  assert_eq(d2.state, "")
}
