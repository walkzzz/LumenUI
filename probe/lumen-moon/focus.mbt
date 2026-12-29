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
/// 6. **模态焦点圈（M2-BF）**：当前屏存在可见且 `mask=true` 的 Dialog 时，取盒表顺序最后一个
///    为作用域；Tab/Shift+Tab 只在「祖先链包含该 Dialog」的可聚焦节点里环绕；焦点不在作用域内
///    按无效清掉（无 modal Dialog 的屏幕与 1.39.0 逐字节相同）。
/// 7. **Escape（M2-BF）**：存在该模态 Dialog 且其 `on_close` 非空 → 走与 Close 盒相同的
///    `apply_action(nodes, on_close, st)`（多步原子）；成功则 handled=true、焦点清空；
///    无模态 / `on_close` 为空 / 动作走不通 → handled=false、不改焦点、状态只做归一。
/// 8. **方向键空间选焦（M2-BG）**：`ArrowUp`/`ArrowDown`/`ArrowLeft`/`ArrowRight` 从当前焦点盒
///    按方向挑最近的可聚焦候选（候选 = 作用域内的 order，不含自身）：方向用盒中心严格越界过滤，
///    打分 `主轴距离 + 2×垂直偏差` 取最小（并列取垂直偏差小者，再并列取盒表顺序靠前者）；
///    无当前焦点或无合格候选 → handled=false、不改焦点（方向键不环绕）。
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
    let s = seg.to_owned()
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
/// M2-BF：模态焦点作用域——当前屏**可见**（vis=true）且 `mask=true` 的 `Dialog` 中，
/// 盒表顺序最后一个的 id；没有这样的 Dialog 时返回空串（不圈，行为与 1.39.0 相同）。
/// 为什么取「最后一个」：盒表顺序 = 绘制顺序 ⇒ 最后画的模态框在最上层，用户看见的是它，
/// 焦点圈与 Tab 作用域就该跟着它走；多个同时可见时只圈最上面那个。
fn modal_scope(boxes : Array[Box]) -> String {
  let mut scope = ""
  for b in boxes {
    if b.kind == "Dialog" && b.mask && b.vis {
      scope = b.id
    }
  }
  scope
}

///|
/// 盒 id 的声明祖先链（盒表 `parent`）里是否包含 `scope`（含 id == scope 本身）；
/// `scope == ""` 恒真（不圈）。用声明父而不是矩形包含：05_dialog 的 row2 与按钮区重叠，
/// 靠包含关系会把兄弟错认成祖先（M1-C 命中链踩过的同一个坑）。
fn ancestor_in(boxes : Array[Box], id : String, scope : String) -> Bool {
  if scope == "" {
    return true
  }
  let mut cur = id
  let mut steps = 0
  while cur != "" && steps <= boxes.length() {
    if cur == scope {
      return true
    }
    let mut next = ""
    for b in boxes {
      if b.id == cur {
        next = b.parent
      }
    }
    cur = next
    steps = steps + 1
  }
  false
}

///|
/// Tab 顺序：语义树里 actions 非空的节点 id，按盒表顺序；`scope != ""` 时只留
/// 祖先链包含该模态 Dialog 的节点（M2-BF 模态焦点圈）。
fn focus_order(nodes : Array[Node], boxes : Array[Box], scope : String) -> Array[String] {
  let out : Array[String] = []
  for n in sem_from_boxes(nodes, boxes, "") {
    if n.actions.length() > 0 && ancestor_in(boxes, n.id, scope) {
      out.push(n.id)
    }
  }
  out
}

///|
/// 盒中心（整数像素）。方向键选焦只看中心点：矩形重叠屏（05_dialog）上中心比边缘稳定。
fn box_center(boxes : Array[Box], id : String) -> (Int, Int) {
  for b in boxes {
    if b.id == id {
      return (b.x + b.w / 2, b.y + b.h / 2)
    }
  }
  (-1, -1)
}

///|
/// M2-BG：方向键空间导航。从 `cur` 的盒中心出发，在 `order`（作用域内可聚焦节点）里找
/// 方向上的最近候选：方向过滤用中心坐标严格越界（Down: ty>cy / Up: ty<cy / Right: tx>cx / Left: tx<cx）；
/// 打分 `score = primary + 2 * perp`（主轴距离优先、垂直偏差重罚——正对的远处优于斜着的近处）；
/// 并列取 perp 小者，再并列取盒表顺序靠前者（遍历 order 只在严格更优时替换）。
/// 没有合格候选返回空串（handled=false、不改焦点：方向键不像 Tab 有环绕）。
fn arrow_target(
  boxes : Array[Box],
  order : Array[String],
  cur : String,
  dir : String,
) -> String {
  let (cx, cy) = box_center(boxes, cur)
  let vertical = dir == "ArrowUp" || dir == "ArrowDown"
  let mut best = ""
  let mut best_score = -1
  let mut best_perp = -1
  for id in order {
    if id == cur {
      continue
    }
    let (tx, ty) = box_center(boxes, id)
    let ok = if dir == "ArrowDown" {
      ty > cy
    } else if dir == "ArrowUp" {
      ty < cy
    } else if dir == "ArrowRight" {
      tx > cx
    } else {
      tx < cx
    }
    if ok {
      let d_primary = if vertical {
        if ty >= cy { ty - cy } else { cy - ty }
      } else if tx >= cx { tx - cx } else { cx - tx }
      let d_perp = if vertical {
        if tx >= cx { tx - cx } else { cx - tx }
      } else if ty >= cy { ty - cy } else { cy - ty }
      let score = d_primary + 2 * d_perp
      if best == "" || score < best_score || (score == best_score && d_perp < best_perp) {
        best = id
        best_score = score
        best_perp = d_perp
      }
    }
  }
  best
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
/// 键盘入口（M2-BD/M2-BF/M2-BG）：`key` 认 `"Tab"` / `"Shift+Tab"` / `"Enter"` / `"Space"` / `"Escape"` /
/// `"ArrowUp"` / `"ArrowDown"` / `"ArrowLeft"` / `"ArrowRight"`，其余一律 handled=false。
/// 响应 `{handled,key,focus,state,boxes}`：state 每次都归一
/// （focus 段无效/不在模态作用域内会被清掉；Tab/Enter/Escape/方向键改焦点）。
pub fn key(nodes : Array[Node], state : String, key : String) -> KeyResult {
  let (st0, raw0) = view_state(nodes, state)
  let base_state = encode_state(st0)
  let scope = modal_scope(raw0)
  let order = focus_order(nodes, raw0, scope)
  let raw_focus = parse_focus(base_state)
  let cur = if focus_index(order, raw_focus) >= 0 {
    raw_focus
  } else {
    ""
  }
  let normalized = with_focus(base_state, cur)
  let boxes0 = mark_press(nodes, mark_hover(nodes, mark_focus(nodes, raw0, cur), parse_hover(normalized)), parse_press(normalized))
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
      boxes: mark_press(nodes, mark_hover(nodes, mark_focus(nodes, raw0, nf), parse_hover(normalized)), parse_press(normalized)),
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
    let order2 = focus_order(nodes, bxn, modal_scope(bxn))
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
      boxes: mark_press(nodes, mark_hover(nodes, mark_focus(nodes, bxn, if keep { cur } else { "" }), parse_hover(s_final)), parse_press(s_final)),
    }
  }
  if key == "ArrowUp" || key == "ArrowDown" || key == "ArrowLeft" || key == "ArrowRight" {
    // M2-BG：方向键空间选焦。无当前焦点 → 不接管（方向键没有「顺序起点」）；无候选 → 不动。
    if cur == "" {
      return { handled: false, key, focus: "", state: normalized, boxes: boxes0 }
    }
    let nf = arrow_target(raw0, order, cur, key)
    if nf == "" {
      return { handled: false, key, focus: cur, state: normalized, boxes: boxes0 }
    }
    return {
      handled: true,
      key,
      focus: nf,
      state: with_focus(normalized, nf),
      boxes: mark_press(nodes, mark_hover(nodes, mark_focus(nodes, raw0, nf), parse_hover(normalized)), parse_press(normalized)),
    }
  }
  if key == "Escape" {
    // M2-BF：只在「有可见 mask Dialog 且 on_close 非空、动作真走通」时接管；否则与旧未知键同口径。
    if scope == "" {
      return { handled: false, key, focus: cur, state: normalized, boxes: boxes0 }
    }
    let action = node_str(nodes, scope, "on_close")
    if action == "" {
      return { handled: false, key, focus: cur, state: normalized, boxes: boxes0 }
    }
    let st_base = parse_state(normalized)
    let (ok, raw) = apply_action(nodes, action, st_base)
    if !ok {
      return { handled: false, key, focus: cur, state: normalized, boxes: boxes0 }
    }
    let (stn, bxn) = view_state(nodes, encode_state(raw))
    // 焦点在该 Dialog 子树内 → 清空（关掉模态就不该还把焦点留在里面）；
    // 焦点若不在作用域内（理论上已被归一清掉）→ 按新盒表重新判是否仍可聚焦。
    let keep = if cur != "" && ancestor_in(raw0, cur, scope) {
      false
    } else if cur != "" {
      focus_index(focus_order(nodes, bxn, modal_scope(bxn)), cur) >= 0
    } else {
      false
    }
    let nf = if keep {
      cur
    } else {
      ""
    }
    let s_final = if keep {
      encode_state(stn)
    } else {
      with_focus(encode_state(stn), "")
    }
    return {
      handled: true,
      key,
      focus: nf,
      state: s_final,
      boxes: mark_press(nodes, mark_hover(nodes, mark_focus(nodes, bxn, nf), parse_hover(s_final)), parse_press(s_final)),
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
