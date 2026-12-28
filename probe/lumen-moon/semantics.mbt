///|
/// M2-BC 语义树投影（借 CUI 0.9.5 的 `SemanticsNode` / `AccessibilityUpdate`）。
///
/// 口径先说死：**盒表仍是几何、可见性与状态的唯一真相**；语义树是从同一份盒表
/// **有损投影**出来的可访问性 / 自动定位视图，不是第二套几何，也不是第二套动作表。
/// 所以这里不重新布局、不重新归一 state——走与 `dispatch` 完全相同的那条盒表流水线
/// （parse_state → filter_hidden → with_values → with_drag → layout_screen →
/// clamp_scroll → apply_scroll → mark_view），几何与状态位必然与 `lumen_dispatch`
/// 同一 state 下的盒逐值相同。
///
/// 有损在哪：
/// 1. `vis == false` 的盒（滚出视口）不进树——看不见的东西不给读屏器与定位器；
/// 2. 没有自身语义的纯结构容器（Column / Row / Stack / ScrollView）与 Decorative 的
///    Divider 不进树（除非容器自己声明了 `on_tap`，那它就是一个可点的 group）；
/// 3. 子节点的 `parent` 折到**最近的入树祖先**（没有则空串）——与盒表一样是扁平数组，
///    但 parent 链只指向语义节点，读屏器不会读到一堆匿名布局盒；
/// 4. 动作只列**当前真能执行**的（受 `!en || ld` 门控），不虚报（Slider 没有数值调整的
///    事件入口，所以它的 actions 为空）。
///
/// CUI 的语义树还带「空间/动作索引」与增量 `AccessibilityUpdate`；Lumen 的调用面是
/// 纯函数（传 source + state，回整棵树），没有持久内核，本段不做增量（见规格卡 §4）。
pub struct SemNode {
  id : String
  role : String
  parent : String
  label : String
  value : String
  x : Int
  y : Int
  w : Int
  h : Int
  disabled : Bool
  checked : Bool
  selected : Bool
  busy : Bool
  /// M2-BD：焦点投影——`focused` 只对「确实可聚焦（actions 非空）」的节点为 true。
  focused : Bool
  actions : Array[String]
}

///|
/// 在盒表里按 id 找父盒的 kind；找不到给空串（根盒、坏数据）。
fn sem_parent_kind(boxes : Array[Box], id : String) -> String {
  if id == "" {
    return ""
  }
  for b in boxes {
    if b.id == id {
      return b.kind
    }
  }
  ""
}

///|
/// 入树条件之一：滚出视口的盒（`vis == false`）不进树——看不见的东西不该给读屏器与定位器。
/// 单独抽成一个函数，是因为两趟（先收 id 再拼节点）必须用同一个条件，
/// 否则「收进来了却没输出」/「没在集合里却输出」会静默漂移。
fn sem_keep(b : Box) -> Bool {
  b.vis
}

///|
fn sem_find_box(boxes : Array[Box], id : String) -> Box? {
  for b in boxes {
    if b.id == id {
      return Some(b)
    }
  }
  None
}

///|
/// 节点声明里有没有非空的 `on_tap`（`str_field` 已剥引号）。
fn sem_has_tap(nodes : Array[Node], id : String) -> Bool {
  for n in nodes {
    if n.id == id {
      return str_field(n.fields, "on_tap") != ""
    }
  }
  false
}

///|
/// 节点的 `on_close` 是否非空（合成 Close 盒的动作写在父 Dialog 上，见 M2-X）。
fn sem_has_close(nodes : Array[Node], id : String) -> Bool {
  for n in nodes {
    if n.id == id {
      return str_field(n.fields, "on_close") != ""
    }
  }
  false
}

///|
/// 这个盒「有没有可点的声明」——Close 读父 Dialog 的 on_close，其余读自己的 on_tap。
fn sem_clickable(nodes : Array[Node], b : Box) -> Bool {
  if b.kind == "Close" {
    sem_has_close(nodes, b.parent)
  } else {
    sem_has_tap(nodes, b.id)
  }
}

///|
/// kind → 语义 role。空串 = 这个盒没有自己的语义，不进树。
/// 例外：任何 kind 声明了 `on_tap` 都有动作，不能因为「它是个容器」就把交互丢掉，
/// 所以落在最后的 `clickable → group`。
fn sem_role(kind : String, parent_kind : String, clickable : Bool) -> String {
  if kind == "Button" {
    if parent_kind == "Tabs" {
      "tab"
    } else {
      "button"
    }
  } else if kind == "Close" {
    "button"
  } else if kind == "Checkbox" {
    "checkbox"
  } else if kind == "Switch" {
    "switch"
  } else if kind == "Slider" {
    "slider"
  } else if kind == "TextField" {
    "textbox"
  } else if kind == "Tabs" {
    "tablist"
  } else if kind == "ListTile" {
    "listitem"
  } else if kind == "Dialog" {
    "dialog"
  } else if kind == "Card" {
    // Card 是有标题的浮起容器（自有语义的 group），与纯结构容器不同：它进树。
    "group"
  } else if kind == "Text" {
    "text"
  } else if kind == "Image" || kind == "Avatar" || kind == "Icon" {
    "img"
  } else if kind == "Badge" {
    "status"
  } else if kind == "ProgressBar" {
    "progressbar"
  } else if kind == "Toast" {
    "alert"
  } else if clickable {
    "group"
  } else {
    ""
  }
}

///|
/// 语义 label。TextField 把「占位符」与「当前文本」拆成 label / value 两槽，
/// 两者相加恒等于盒上的 `label`（占位态：label=占位符、value=""；有值态：label=""、value=显示文本）。
/// **secure 框的 value 就是盒上已经掩过码的 `•••`**——语义树从不读 state 里的明文。
fn sem_label(b : Box) -> String {
  if b.kind == "TextField" {
    if b.ph {
      b.label
    } else {
      ""
    }
  } else if b.kind == "Image" || b.kind == "Avatar" {
    ""
  } else {
    b.label
  }
}

///|
/// 语义 value（字符串，口径写进契约 `semanticsRules`）：
/// - TextField：非占位态的显示文本（secure 已掩码）；占位态空串
/// - ProgressBar：`prog`（0..1000 千分比）；Slider：`frac`（0..1000 千分比）
/// - ListTile：`sub`（副标题）；Image / Avatar：`src`
/// - 其余：空串
fn sem_value(b : Box) -> String {
  if b.kind == "TextField" {
    if b.ph {
      ""
    } else {
      b.label
    }
  } else if b.kind == "ProgressBar" {
    b.prog.to_string()
  } else if b.kind == "Slider" {
    b.frac.to_string()
  } else if b.kind == "ListTile" {
    b.sub
  } else if b.kind == "Image" || b.kind == "Avatar" {
    b.src
  } else {
    ""
  }
}

///|
/// 动作表：顺序固定 `toggle → select → tap → input`，只列当前真能执行的。
///
/// 与 `dispatch` 同一条门控：命中链上 `!en || ld` 的盒会吞掉点击，所以被禁用/加载中的
/// 控件一个动作都不给（否则读屏器会向用户宣布一个按了没反应的按钮）。
/// 本体育义（Checkbox/Switch 的 toggle、Tabs 段的 select）与声明动作（on_tap 的 tap、
/// Close 读父 Dialog 的 on_close）可以并存——与 M2-AB 的「本体语义按来源各自成立」一致。
fn sem_actions(nodes : Array[Node], b : Box, parent_kind : String) -> Array[String] {
  let out : Array[String] = []
  if !b.en || b.ld {
    return out
  }
  if b.kind == "Checkbox" || b.kind == "Switch" {
    out.push("toggle")
  }
  if parent_kind == "Tabs" {
    out.push("select")
  }
  if sem_clickable(nodes, b) {
    out.push("tap")
  }
  if b.kind == "TextField" {
    out.push("input")
  }
  out
}

///|
/// 同一 state 下与 `lumen_dispatch` 同一条盒表流水线（parse_state → filter_hidden →
/// with_values → with_drag → layout_screen → clamp_scroll → apply_scroll → mark_view）。
/// 返回夹紧后的 UiState（scroll 已钳）与盒表——语义树与键盘入口共用这一份。
pub fn view_state(nodes : Array[Node], state : String) -> (UiState, Array[Box]) {
  let st0 = parse_state(state)
  let visible = with_drag(
    with_values(filter_hidden(nodes, st0.hidden), st0.value),
    st0.drag,
  )
  let base = layout_screen(visible)
  let st : UiState = {
    hidden: st0.hidden,
    selected: st0.selected,
    scroll: clamp_scroll(base, st0.scroll),
    value: st0.value,
    checked: st0.checked,
    disabled: st0.disabled,
    unknown: st0.unknown,
    drag: st0.drag,
  }
  let boxes = mark_view(
    apply_scroll(base, st.scroll),
    st.selected,
    st.checked,
    st.disabled,
  )
  (st, boxes)
}

///|
/// 盒表 → 语义树（扁平数组，按盒表顺序）。`focus` 是 state 里的焦点 id：
/// 只有「该节点存在且 actions 非空（可聚焦）」时 focused 才为 true——无效焦点不虚报。
pub fn sem_from_boxes(
  nodes : Array[Node],
  boxes : Array[Box],
  focus : String,
) -> Array[SemNode] {
  // 第一趟：谁进树（vis 且 role 非空）。
  let included : Array[(String, String)] = []
  for b in boxes {
    if !sem_keep(b) {
      continue
    }
    let pk = sem_parent_kind(boxes, b.parent)
    let role = sem_role(b.kind, pk, sem_clickable(nodes, b))
    if role != "" {
      included.push((b.id, role))
    }
  }
  let out : Array[SemNode] = []
  for b in boxes {
    if !sem_keep(b) {
      continue
    }
    let mut role = ""
    for p in included {
      if p.0 == b.id {
        role = p.1
      }
    }
    if role != "" {
      let pk = sem_parent_kind(boxes, b.parent)
      // 父链折到最近一个入树祖先；找不到给空串（与盒表的扁平 parent 同一写法）。
      let mut parent = ""
      let mut cur = b.parent
      let mut steps = 0
      while cur != "" && steps <= boxes.length() {
        let mut hit = false
        for p in included {
          if p.0 == cur {
            hit = true
          }
        }
        if hit {
          parent = cur
          break
        }
        match sem_find_box(boxes, cur) {
          Some(p) => cur = p.parent
          None => cur = ""
        }
        steps = steps + 1
      }
      let acts = sem_actions(nodes, b, pk)
      out.push({
        id: b.id,
        role,
        parent,
        label: sem_label(b),
        value: sem_value(b),
        x: b.x,
        y: b.y,
        w: b.w,
        h: b.h,
        disabled: !b.en,
        checked: b.on,
        selected: b.sel,
        busy: b.ld,
        focused: focus == b.id && acts.length() > 0,
        actions: acts,
      })
    }
  }
  out
}

///|
/// 语义树入口：同一 state 下与 dispatch 同一趟流水线，再投影（口径同 M2-BC）。
pub fn semantics_of(nodes : Array[Node], state : String) -> Array[SemNode] {
  let (_, boxes) = view_state(nodes, state)
  sem_from_boxes(nodes, boxes, parse_focus(state))
}

///|
fn sem_bool(v : Bool) -> String {
  if v {
    "true"
  } else {
    "false"
  }
}

///|
/// 语义树 JSON 数组（字段顺序固定，与契约 `semanticsShape.nodes` 逐项一致）。
/// `esc` 复用 layout.mbt 的同一个转义器（按码点遍历，非 BMP 不会被切坏）。
pub fn semantics_json(nodes : Array[Node], state : String) -> String {
  let sem = semantics_of(nodes, state)
  let mut s = "["
  let mut first = true
  for n in sem {
    if !first {
      s = s + ","
    }
    first = false
    let mut acts = ""
    let mut afirst = true
    for a in n.actions {
      if !afirst {
        acts = acts + ","
      }
      afirst = false
      acts = acts + "\"" + esc(a) + "\""
    }
    s = s +
      "{\"id\":\"" + esc(n.id) + "\",\"role\":\"" + esc(n.role) +
      "\",\"parent\":\"" + esc(n.parent) + "\",\"label\":\"" + esc(n.label) +
      "\",\"value\":\"" + esc(n.value) + "\",\"x\":" + n.x.to_string() +
      ",\"y\":" + n.y.to_string() +
      ",\"w\":" + n.w.to_string() +
      ",\"h\":" + n.h.to_string() +
      ",\"disabled\":" + sem_bool(n.disabled) +
      ",\"checked\":" + sem_bool(n.checked) +
      ",\"selected\":" + sem_bool(n.selected) +
      ",\"busy\":" + sem_bool(n.busy) +
      ",\"focused\":" + sem_bool(n.focused) +
      ",\"actions\":[" + acts + "]}"
  }
  s + "]"
}
