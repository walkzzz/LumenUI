///|
/// M2-AI `Button.loading`：提交中必须真的吞掉点击，并且盒表里看得见。
/// 规格卡：docs/规格卡-M2-AI-button-loading.md
///
/// 要钉的事实（起点 `.csiv/exp_mai.mjs`，S0 口径）：`loading: true` 的按钮
/// 点下去 `handled=true`、state 真的变了——与一个字都不写的按钮**逐字段相同**；
/// 盒表 31 字段里也没有任何 loading 痕迹，绘制层无东西可画（D95）。
///
/// 四条，缺一条就有一种假绿：
///   S25  盒表 `ld` 派生（含「非 Button 写 loading 也恒 false」）
///   S25b 拦截四件套（hit/blocked/handled/handler + state 一个字不动）
///   S25c `ld=true && en=false` 两个来源、一次拦截，state 仍不动
///   S25d 几何不变（loading 不改 w/h/x/y，只改盒内画什么）

///|
fn m2ai_nodes() -> Array[Node] {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Button { id: \"busy\", parent_id: \"root\", label: \"支付\", loading: true, on_tap: \"hide:tip\" }",
    "Button { id: \"idle\", parent_id: \"root\", label: \"支付\", on_tap: \"hide:tip\" }",
    "Button { id: \"both\", parent_id: \"root\", label: \"支付\", loading: true, enabled: false, on_tap: \"hide:tip\" }",
    "Text { id: \"tip\", parent_id: \"root\", text: \"点过就藏\" }",
  ]
  check_file(src).nodes
}

///|
/// S25 `ld` 派生：只有 `loading: true` 的 Button 为真；不写、写 false、非 Button 都假。
///
/// 为什么「非 Button 写 loading 恒 false」也要钉：闸门已经会拒（`E1a:Text 无字段 loading`），
/// 但边缘是 `layout_screen` 拿到的是**已通过 check 的 nodes**——所以这条守的是
/// 「派生函数别按字段名瞎认」（`enabled_of` 也有同一条纪律：元组白名单写死 kind）。
test "S25 ld 派生只在 Button.loading:true 上为真" {
  let src : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Button { id: \"busy\", parent_id: \"root\", label: \"a\", loading: true }",
    "Button { id: \"off\", parent_id: \"root\", label: \"b\", loading: false }",
    "Button { id: \"none\", parent_id: \"root\", label: \"c\" }",
    "Text { id: \"t\", parent_id: \"root\", text: \"d\" }",
  ]
  let nodes = check_file(src).nodes
  let boxes = layout_screen(nodes)
  let got : Array[(String, Bool)] = []
  for b in boxes {
    got.push((b.id, b.ld))
  }
  let expect : Array[(String, Bool)] = [
    ("root", false), ("busy", true), ("off", false), ("none", false), ("t", false),
  ]
  assert_eq(got.length(), expect.length())
  for i = 0; i < expect.length(); i = i + 1 {
    assert_eq(got[i].0, expect[i].0)
    assert_eq(got[i].1, expect[i].1)
  }
}

///|
/// S25b 提交中吞掉点击：不执行、`blocked=true`、state 一个字不动。
///
/// 口径与 S24 完全一致（先 `init_state` → `encode_state` 再递回）：
/// 传空 state 会让 `enabled:false` 的 disabled 段失效，读出一个假的「禁用也能点」。
test "S25b loading:true 吞掉点击且不冒泡" {
  let nodes = m2ai_nodes()
  let base = layout_screen(nodes)
  let mut dx = 0
  let mut dy = 0
  for b in base {
    if b.id == "busy" {
      dx = b.x + b.w / 2
      dy = b.y + b.h / 2
    }
  }
  let s0 = encode_state(init_state(nodes))
  let d = dispatch(nodes, s0, dx, dy)
  assert_eq(d.hit, true)
  assert_eq(d.id, "busy")
  assert_eq(d.blocked, true)
  assert_eq(d.handled, false)
  assert_eq(d.handler, "")
  assert_eq(d.action, "")
  assert_eq(d.state, s0)
}

///|
/// S25c `ld=true && en=false`：两个来源、一次拦截。
/// 关键在于**盒上两个字段都真**（盒表如实反映声明），而拦截只有一次（不是「拦两次」）。
/// 没有 S25c，「把所有 loading 都当成禁用」也能让 S25b 绿——那条只测了 blocked。
test "S25c ld 与 en 同时为真时仍然只拦一次" {
  let nodes = m2ai_nodes()
  let base = layout_screen(nodes)
  let mut both = false
  let mut dx = 0
  let mut dy = 0
  for b in base {
    if b.id == "both" {
      both = b.ld && !b.en
      dx = b.x + b.w / 2
      dy = b.y + b.h / 2
    }
  }
  assert_eq(both, true)
  let s0 = encode_state(init_state(nodes))
  let d = dispatch(nodes, s0, dx, dy)
  assert_eq(d.id, "both")
  assert_eq(d.blocked, true)
  assert_eq(d.handled, false)
  assert_eq(d.state, s0)
}

///|
/// S25d 几何不变：`loading` 不参与 `sizeof`，盒的 `x/y/w/h/depth` 与不写时逐字段全等。
/// 这是 M2-J §70 三条约束（保持几何 / 显示进度 / 吞点击）里唯一能被机械测量的那条。
test "S25d loading 不改几何" {
  let a : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Button { id: \"b\", parent_id: \"root\", label: \"支付 ¥ 189\", width: Pct(100) }",
  ]
  let b : Array[String] = [
    "Column { id: \"root\", spacing: 8, padding: 12 }",
    "Button { id: \"b\", parent_id: \"root\", label: \"支付 ¥ 189\", loading: true, width: Pct(100) }",
  ]
  let ba = layout_screen(check_file(a).nodes)
  let bb = layout_screen(check_file(b).nodes)
  assert_eq(ba.length(), bb.length())
  for i = 0; i < ba.length(); i = i + 1 {
    assert_eq(ba[i].x, bb[i].x)
    assert_eq(ba[i].y, bb[i].y)
    assert_eq(ba[i].w, bb[i].w)
    assert_eq(ba[i].h, bb[i].h)
    assert_eq(ba[i].depth, bb[i].depth)
  }
  // 但 `ld` 必须不同——否则这条用例测的可能是「两次都解析失败」
  assert_eq(bb[1].ld, true)
  assert_eq(ba[1].ld, false)
}
