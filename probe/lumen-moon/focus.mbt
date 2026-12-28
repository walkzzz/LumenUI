///|
/// M2-BD 焦点片段与键盘路由（借 CUI 0.9.5 的「焦点片段 + 键盘事件不走坐标而走焦点」）。
///
/// 口径：
/// 1. **焦点是一段状态**（`focus=<id>`），与 hidden/selected/checked/… 一样可回放。
///    段序排在 `drag` 之后、位置靠 `with_focus` 归一；旧状态串不含 focus 时逐字节不变。
/// 2. **可聚焦 == 语义 actions 非空**（单一真源：`sem_from_boxes` 的 actions）。所以禁用/加载中、
///    没写 on_tap 的 Button、没有 on_close 的 Close、Slider 等都不在 Tab 顺序里——
///    与 M2-BC「语义树只列真能执行的动作」同一条口径，焦点不会落在按了没反应的东西上。
/// 3. **Tab 顺序就是盒表顺序**（= 语义节点顺序 = 文档顺序），Shift+Tab 反向；两端环绕。
/// 4. **Enter/Space 激活**复用 dispatch 的同一套动作语义（本体 toggle/select → on_change →
///    声明动作 on_tap，Close 读父 Dialog 的 on_close），只是**不走坐标**：目标由焦点 id 定，
///    所以被遮住/重叠的控件不会像「点中心」那样命错人。焦点不再可聚焦（例如被自己隐藏）就清空。
/// 5. 未知键 handled=false、不改焦点（无效焦点会在任何一次 key 调用里被清掉）。
pub struct KeyResult {
  handled : Bool
  key : String
  focus : String
  state : String
  boxes : Array[Box]
}

///|
/// 从状态串取 `focus=<id>`：只认精确键名 focus；值按逗号列表拆，**先到者赢**
/// （与 hidden/selected/checked 同一口径）。没有或为空给空串。
pub fn parse_focus(state : String) -> String {
  let mut focus = ""
  for seg in state.split(";") {
    let s = seg.to_string()
    match s.find("=") {
      None => ()
      Some(i) => {
        if s[:i].to_owned() == "focus" && focus == "" {
          for v in split_list(s[i + 1:].to_owned()) {
            if focus == "" {
              focus = v
            }
          }
        }
      }
    }
  }
  focus
}

///|
/// 重写状态串的 focus 段：先按 parse_state/encode_state 归一化，再移除**所有** focus 段，
/// `id != ""` 时在未知段末尾（即 drag 之后）追加唯一一条 `focus=<id>`。
/// 保留其他未知段原样——库不替宿主删数据。
pub fn with_focus(state : String, id : String) -> String {
  let st = parse_state(state)
  let kept : Array[String] = []
  for u in st.unknown {
    let mut is_focus = false
    match u.find("=") {
      None => ()
      Some(i) => {
        if u[:i].to_owned() == "focus" {
          is_focus = true
        }
      }
    }
    if !is_focus {
      kept.push(u)
    }
  }
  if id != "" {
    kept.push("focus=" + id)
  }
  encode_state({
    hidden: st.hidden,
    selected: st.selected,
    scroll: st.scroll,
    value: st.value,
    checked: st.checked,
    disabled: st.disabled,
    unknown: kept,
    drag: st.drag,
  })
}

///|
/// Tab 顺序：语义树里 actions 非空的节点 id，按盒表顺序。
fn focus_order(nodes : Array[Node], boxes : Array[Box]) -> Array[String] {
  let out : Array[String] = []
  for n in sem_from_boxes(nodes, boxes, "") {
    if n.actions.length() > 0 {
      out.push(n.id)
    }
  }
  out
}

///|
fn focus_index(order : Array[String], id : String) -> Int {
  let mut at = -1
  for i in 0..<order.length() {
    if order[i] == id {
      at = i
    }
  }
  at
}

///|
fn node_kind(nodes : Array[Node], id : String) -> String {
  for n in nodes {
    if n.id == id {
      return n.kind
    }
  }
  ""
}

///|
fn node_str(nodes : Array[Node], id : String, key : String) -> String {
  for n in nodes {
    if n.id == id {
      return str_field(n.fields, key)
    }
  }
  ""
}

///|
/// 按 id 激活（无坐标）。动作顺序与 dispatch 完全相同：
/// 本体 toggle → 本体 select（父是 Tabs）→ on_change（开关读自己、段读父 Tabs）→ on_tap
/// （Close 读父 Dialog 的 on_close）。blocker 已被 focus_order 排除（actions 非空 ⇒ en 且 !ld）。
fn activate_id(
  nodes : Array[Node],
  boxes : Array[Box],
  st : UiState,
  id : String,
) -> (Bool, UiState) {
  // 合成 Close 没有 Node（只在盒表里）——kind/parent 必须从盒表取，不能查 nodes。
  let mut kind = ""
  let mut parent = ""
  for b in boxes {
    if b.id == id {
      kind = b.kind
      parent = b.parent
    }
  }
  let mut st_after_toggle = st
  let mut toggled = false
  if kind == "Checkbox" || kind == "Switch" {
    let (ok, ns) = apply_step(nodes, "togglecheck:" + id, st)
    if ok {
      st_after_toggle = ns
      toggled = true
    }
  }
  let mut st_after_own = st_after_toggle
  let mut tabbed = false
  let mut tab_owner = ""
  if node_kind(nodes, parent) == "Tabs" {
    let (tok, tns) = apply_step(nodes, "select:" + id, st_after_toggle)
    if tok {
      st_after_own = tns
      tabbed = true
      tab_owner = parent
    }
  }
  let change_id = if toggled {
    id
  } else if tabbed {
    tab_owner
  } else {
    ""
  }
  let mut st_after_change = st_after_own
  if change_id != "" {
    let ocv = node_str(nodes, change_id, "on_change")
    if ocv != "" {
      let (cok, craw) = apply_action(nodes, ocv, st_after_own)
      if cok {
        st_after_change = craw
      }
    }
  }
  let action = if kind == "Close" {
    node_str(nodes, parent, "on_close")
  } else {
    node_str(nodes, id, "on_tap")
  }
  if action == "" {
    (toggled || tabbed, st_after_change)
  } else {
    let (aok, araw) = apply_action(nodes, action, st_after_change)
    (aok || toggled || tabbed, araw)
  }
}

///|
/// 键盘入口（M2-BD）：`key` 认 `"Tab"` / `"Shift+Tab"` / `"Enter"` / `"Space"`，其余一律 handled=false。
/// 响应 `{handled,key,focus,state,boxes}`：state 每次都归一（focus 段无效会被清掉；Tab/Enter 改焦点）。
pub fn key(nodes : Array[Node], state : String, key : String) -> KeyResult {
  let (st0, raw0) = view_state(nodes, state)
  let base_state = encode_state(st0)
  let order = focus_order(nodes, raw0)
  let raw_focus = parse_focus(base_state)
  let cur = if focus_index(order, raw_focus) >= 0 {
    raw_focus
  } else {
    ""
  }
  let boxes0 = mark_focus(nodes, raw0, cur)
  let normalized = with_focus(base_state, cur)
  if key == "Tab" || key == "Shift+Tab" {
    let n = order.length()
    if n == 0 {
      return {
        handled: false,
        key,
        focus: "",
        state: normalized,
        boxes: boxes0,
      }
    }
    let idx = focus_index(order, cur)
    let next = if key == "Tab" {
      if idx < 0 {
        0
      } else {
        (idx + 1) % n
      }
    } else if idx < 0 {
      n - 1
    } else {
      (idx - 1 + n) % n
    }
    let nf = order[next]
    return {
      handled: true,
      key,
      focus: nf,
      state: with_focus(normalized, nf),
      boxes: mark_focus(nodes, raw0, nf),
    }
  }
  if key == "Enter" || key == "Space" {
    if cur == "" {
      return {
        handled: false,
        key,
        focus: "",
        state: normalized,
        boxes: boxes0,
      }
    }
    let st_base = parse_state(normalized)
    let (handled, raw) = activate_id(nodes, boxes0, st_base, cur)
    let (stn, bxn) = view_state(nodes, encode_state(raw))
    let order2 = focus_order(nodes, bxn)
    let keep = focus_index(order2, cur) >= 0
    let s_final = if keep {
      encode_state(stn)
    } else {
      with_focus(encode_state(stn), "")
    }
    return {
      handled,
      key,
      focus: if keep { cur } else { "" },
      state: s_final,
      boxes: mark_focus(nodes, bxn, if keep { cur } else { "" }),
    }
  }
  {
    handled: false,
    key,
    focus: cur,
    state: normalized,
    boxes: boxes0,
  }
}
