///|
/// M2-Q `Slider` 拖动：比例 → 刻度值（吸附 + 钳位）。规格卡：docs/规格卡-M2-Q-slider-drag.md
///
/// 要钉的事实：宿主只给「盒内千分比」，库负责翻成刻度值——`step` 吸附、`min/max` 钳位、
/// 越界钳，三件事全在库这边。判据 E80（坐标折算分两段）、E81（吸附必须可见）。
///
/// **这些用例在实现之前必须红**：`UiState.drag` 与 `with_drag` 都还不存在。

///| `extra` 直接拼在 `, parent_id: "root"` 之后
fn m2q_src(extra : String) -> Array[String] {
  [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Slider { id: \"s\", parent_id: \"root\"" + extra + " }",
  ]
}

///| 按给定 state 出盒表，走与 render/dispatch 同一条链（含本段新增的 with_drag）
fn m2q_boxes(nodes : Array[Node], state : String) -> Array[Box] {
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

///| 取 s 的 frac
fn m2q_frac(nodes : Array[Node], state : String) -> Int {
  for b in m2q_boxes(nodes, state) {
    if b.id == "s" {
      return b.frac
    }
  }
  abort("m2q_frac 找不到 s")
}

///|
/// A50 `drag` 段的读写：与 scroll 同构（`id:整数`，`,` 分隔），去重、非整数忽略、空段不写。
test "A50 drag 段的读写" {
  let st = parse_state("drag=s:720")
  assert_eq(st.drag.length(), 1)
  assert_eq(st.drag[0].0, "s")
  assert_eq(st.drag[0].1, 720)
  assert_eq(encode_state(st), "drag=s:720")
  // 重复 id 先到者赢（与 value/scroll 同口径）
  assert_eq(encode_state(parse_state("drag=a:1,a:2")), "drag=a:1")
  // 非整数 / 缺 `:` 忽略
  assert_eq(encode_state(parse_state("drag=a:x")), "")
  assert_eq(encode_state(parse_state("drag=a")), "")
  // 空段不写
  assert_eq(encode_state(parse_state("drag=")), "")
  // 越界钳在解析期就做：[0,1000]
  assert_eq(encode_state(parse_state("drag=a:-1")), "drag=a:0")
  assert_eq(encode_state(parse_state("drag=a:2000")), "drag=a:1000")
}

///|
/// A51 比例 → 值（缺省 min=0 max=100 step=1）：720 → 值 72 → frac 720。
/// 缺省单调下「比例原样回去」是应该的——但那是**算出来的相等**，不是恒等搬运。
test "A51 drag 比例直通（step=1 缺省）" {
  let n = check_file(m2q_src(", value: 50")).nodes
  assert_eq(m2q_frac(n, "drag=s:0"), 0)
  assert_eq(m2q_frac(n, "drag=s:720"), 720)
  assert_eq(m2q_frac(n, "drag=s:1000"), 1000)
  // 与声明无关：声明 value:50 会被 drag 覆盖
  assert_eq(m2q_frac(n, "drag=s:300"), 300)
}

///|
/// A52 step 吸附（E81）：72% 在 step=5 下吸附到 70，输入与最终 frac 允许不相等。
test "A52 drag step 吸附" {
  let n = check_file(m2q_src(", value: 50, step: 5")).nodes
  // 72 → 最近的 5 的倍数 = 70
  assert_eq(m2q_frac(n, "drag=s:720"), 700)
  // 73 → 75（(73+2)/5*5 = 75，四舍五入方向向上）
  assert_eq(m2q_frac(n, "drag=s:730"), 750)
  // 恰在中点 72.5 → 73 → 75
  assert_eq(m2q_frac(n, "drag=s:725"), 750)
  // 两端吸附后仍落在端点上
  assert_eq(m2q_frac(n, "drag=s:0"), 0)
  assert_eq(m2q_frac(n, "drag=s:1000"), 1000)
  // step=10：72 → 70；78 → 80
  let n10 = check_file(m2q_src(", value: 50, step: 10")).nodes
  assert_eq(m2q_frac(n10, "drag=s:720"), 700)
  assert_eq(m2q_frac(n10, "drag=s:780"), 800)
}

///|
/// A53 min/max 真参与反解：值域不是 0..100 时，比例先折成值再吸附再回比例。
test "A53 drag min/max 反解" {
  // 0..200：685 → 值 137 → frac 137*1000/200 = 685
  let n = check_file(m2q_src(", value: 0, min: 0, max: 200")).nodes
  assert_eq(m2q_frac(n, "drag=s:685"), 685)
  // 10..20 step=3：500 → 值 15 → 吸附 16（(5+1)/3=2 → 6）→ frac 600
  let n2 = check_file(m2q_src(", value: 10, min: 10, max: 20, step: 3")).nodes
  assert_eq(m2q_frac(n2, "drag=s:500"), 600)
  // 退化区间 min==max：给 lo，frac 恒 0（与 frac_of 同口径）
  let n3 = check_file(m2q_src(", value: 7, min: 7, max: 7")).nodes
  assert_eq(m2q_frac(n3, "drag=s:500"), 0)
}

///|
/// A54 `drag` 覆盖 `value` 段（段序 value → drag）：两个都写时 drag 赢。
test "A54 drag 覆盖 value 段" {
  let n = check_file(m2q_src(", value: 50")).nodes
  assert_eq(m2q_frac(n, "value=s:10"), 100)
  assert_eq(m2q_frac(n, "value=s:10;drag=s:720"), 720)
  assert_eq(m2q_frac(n, "drag=s:720;value=s:10"), 720)
}

///|
/// A55 非 Slider 写 drag：无效（不改任何盒），但段原样留在回包里（库不替宿主删数据）。
test "A55 drag 非 Slider 无效且保留" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 16 }",
    "Button { id: \"b\", parent_id: \"root\", label: \"x\" }",
    "Slider { id: \"s\", parent_id: \"root\", value: 50 }",
  ]
  let n = check_file(src).nodes
  // 指向 Button 的 drag 不影响 Slider
  assert_eq(m2q_frac(n, "drag=b:200"), 500)
  // 指向不存在的 id 也不影响
  assert_eq(m2q_frac(n, "drag=zzz:200"), 500)
  // 段还在
  assert_eq(encode_state(parse_state("drag=b:200")), "drag=b:200")
}

///|
/// A57 两个 drag 条目：段内 `,` 分隔（编码分支必须真走到）。
test "A57 多 drag 条目" {
  assert_eq(encode_state(parse_state("drag=a:1,b:2")), "drag=a:1,b:2")
  assert_eq(encode_state(parse_state("drag=a:0")), "drag=a:0")
}

///|
/// A58 吸附越上界要钳：`min:0 max:10 step:6` + 100% → raw 10 → 吸附 12 → 钳 10。
/// 这一行同时钉住「只钳上界」那个分支**真的会被走到**（否则它就是死代码）。
test "A58 drag 吸附越界钳上界" {
  let n = check_file(m2q_src(", value: 0, min: 0, max: 10, step: 6")).nodes
  assert_eq(m2q_frac(n, "drag=s:1000"), 1000)
  // 90% → raw 9 → 吸附 12 → 钳 10 → 仍是满格
  assert_eq(m2q_frac(n, "drag=s:900"), 1000)
  // 50% → raw 5 → 吸附 6 → frac 600（没越界，正常吸附）
  assert_eq(m2q_frac(n, "drag=s:500"), 600)
}

///|
/// A56 段序：drag 排在 value 之后、unknown 之前。
test "A56 七段段序" {
  let st = parse_state("drag=s:720;value=a:1;scroll=g:8;disabled=d;checked=c;selected=s;hidden=h")
  assert_eq(
    encode_state(st),
    "hidden=h;selected=s;checked=c;disabled=d;scroll=g:8;value=a:1;drag=s:720",
  )
  // 未知段仍在最后
  let st2 = parse_state("foo=bar;drag=s:720")
  assert_eq(encode_state(st2), "drag=s:720;foo=bar")
}
