///|
/// M1-D 事件执行器 → M2-A 状态模型 v2：把「命中 → 冒泡找处理者 → 执行动作 → 重排几何」做成库内一条链。
/// 页面只负责把坐标和状态串递进来、把回来的盒表画出来，不自己判语义。
///
/// 状态串仍然故意保持人可读的紧凑编码，而不是 JSON：
///   `hidden=a,b`               （v1，M1-D，仍兼容）
///   `hidden=a,b;selected=x`    （v2，M2-A：多了选中态）
/// 引 JSON 解析器进来是给自己找活；等真需要嵌套结构再上，届时改 apiVersion。

///|
fn in_list(xs : Array[String], s : String) -> Bool {
  for x in xs {
    if x == s {
      return true
    }
  }
  false
}

///|
fn split_list(v : String) -> Array[String] {
  let out : Array[String] = []
  for p in v.split(",") {
    let s = p.to_owned()
    if s != "" && !in_list(out, s) {
      out.push(s)
    }
  }
  out
}

///|
fn join_list(xs : Array[String]) -> String {
  let mut s = ""
  let mut first = true
  for x in xs {
    if !first {
      s = s + ","
    }
    first = false
    s = s + x
  }
  s
}

///|
/// 值表里有没有这个 id（脏输入可能重复塞同一字段，取第一条）
fn has_val(values : Array[(String, String)], id : String) -> Bool {
  for p in values {
    if p.0 == id {
      return true
    }
  }
  false
}

///|
/// 一份界面状态：现在只有「谁被隐藏」「谁被选中」。
/// 这两者互不干扰：选中一个被隐藏的节点没有意义，但也不报错（宿主自己的事）。
pub struct UiState {
  hidden : Array[String]
  selected : Array[String]
  /// M2-B：滚动偏移（容器 id → 像素）。只存原始请求值，钳位在布局之后做——
  /// 「能滚多远」取决于几何，而几何取决于隐藏集合，所以必须先布局再钳。
  scroll : Array[(String, Int)]
  /// M2-C：输入框的值（字段 id → 文本）。值不落在节点声明上，落在状态里——
  /// 渲染前由 with_values 注入，宿主可随时覆盖、可回放、可截图。
  value : Array[(String, String)]
  /// M2-L：开着的开关（`Checkbox`/`Switch` 的 id 集合）。**集合语义，与 `selected` 同构**：
  /// 列出来的就是开着的，没列出来的就是关的。
  /// 这一点是 M2-K 之后必须改的根：`Box.on` 原来直接读节点声明（`on_of`），
  /// 于是「点一下」在结构上无处落脚——state 里没有任何东西能表达「我把它关了」。
  /// 改成 state 派生之后，声明的 `checked: true` 只是**初值**，由 init_checked 折进来。
  checked : Array[String]
  /// M2-M：被禁用的组件（`Button`/`Checkbox`/`Switch` 的 id 集合）。**与 `hidden` 完全同构**：
  /// 列出来的就是禁用的，空集合不写段。
  /// 为什么必须进状态：`Box.en` 原来只读声明 `enabled`（`enabled_of`），于是「勾选同意 → 提交可用」
  /// 这条链路在结构上无法表达——宿主改不了声明。这是 M2-G 修 `sel`、M2-L 修 `on` 之后同一个病第三次出现。
  /// **危险的默认**：这一段缺失 = 没有任何人被禁用 = 全可用。宿主必须把 render 回的 state 递回来。
  disabled : Array[String]
  /// M2-Q：正在被拖的滑块（id → 盒内千分比 `[0,1000]`）。**瞬态**：
  /// 宿主 pointermove 时反复写同一段、只改数字；抬手时把这段删掉就是「拖动结束」——
  /// 不另设「dragend」事件，因为「段在不在」本身就够表达了。
  ///
  /// 它是 `value` 段的**上游**：存在时覆盖同 id 的 `value`。理由是精度——
  /// 手指的位置是千分比，刻度值要经过 `step` 吸附才是值；拿吸附后的值反推位置会丢手指信息。
  /// **危险面**：`drag` 与 `value` 可能不一致（宿主只改一个）。定死以 `drag` 为准，
  /// 且 `with_drag` 每次都会把结果写回节点 `value`，所以「不一致」不会漏到绘制层。
  drag : Array[(String, Int)]
  /// M2-L：不认识的段原样留着。库无权替宿主删他的数据——
  /// 宿主写了 `foo=bar`（或把 `checked` 拼错），库至少要让它在回包里还在，
  /// 宿主自己看得见。**这是弱诊断：靠自证，不靠报错**（强诊断要等 dispatchShape 加 diags）。
  unknown : Array[String]
}

///|
/// 同一个 id 只收第一次出现的（与 `has_val`/`in_list` 同口径：先到者赢）。
fn has_drag(drag : Array[(String, Int)], id : String) -> Bool {
  for d in drag {
    if d.0 == id {
      return true
    }
  }
  false
}

///|
pub fn parse_state(state : String) -> UiState {
  let hidden : Array[String] = []
  let selected : Array[String] = []
  let scroll : Array[(String, Int)] = []
  let value : Array[(String, String)] = []
  let checked : Array[String] = []
  let disabled : Array[String] = []
  let drag : Array[(String, Int)] = []
  let unknown : Array[String] = []
  for seg in state.split(";") {
    let s = seg.to_owned()
    if s != "" {
      match s.find("=") {
        None => ()
        Some(i) => {
          let key = s[:i].to_owned()
          let vals = split_list(s[i + 1:].to_owned())
          if key == "hidden" {
            for v in vals {
              if !in_list(hidden, v) {
                hidden.push(v)
              }
            }
          } else if key == "selected" {
            for v in vals {
              if !in_list(selected, v) {
                selected.push(v)
              }
            }
          } else if key == "value" {
            // M2-C：`value=mail:a~3b`——段内 `:` 分 id 与文本，值里的分隔符已转义成 `~N`
            for v in vals {
              match v.find(":") {
                None => ()
                Some(c) => {
                  let fid = v[:c].to_owned()
                  let txt = unesc_val(v[c + 1:].to_owned())
                  if !has_val(value, fid) {
                    value.push((fid, txt))
                  }
                }
              }
            }
          } else if key == "checked" {
            // M2-L：集合语义，与 selected 一样——列出来的是开着的。重复 id 只收一次。
            for v in vals {
              if !in_list(checked, v) {
                checked.push(v)
              }
            }
          } else if key == "disabled" {
            // M2-M：集合语义，与 hidden 一样——列出来的是禁用的。重复 id 只收一次。
            for v in vals {
              if !in_list(disabled, v) {
                disabled.push(v)
              }
            }
          } else if key == "scroll" {
            // M2-B：`scroll=feed:40,list2:12`——段内用 `:` 分 id 与偏移，不占用 `;` `,`
            for v in vals {
              match v.find(":") {
                None => ()
                Some(c) => {
                  let id = v[:c].to_owned()
                  match to_int(v[c + 1:].to_owned()) {
                    None => ()
                    Some(n) => scroll.push((id, n))
                  }
                }
              }
            }
          } else if key == "drag" {
            // M2-Q：`drag=s:720`——与 scroll 完全同构（`id:整数`，`,` 分隔）。
            // 越界在**解析期**就钳到 `[0,1000]`：比例的定义域是盒内千分比，
            // 钳位不依赖任何组件字段，所以这里能做、也该在这里做。
            // 吸附与 `min/max` 钳位**不能**在这里做——它们要 `Slider` 的三个字段，
            // 而解析发生在布局之前（E80 的那条线）。那是 `with_drag` 的事。
            for v in vals {
              match v.find(":") {
                None => ()
                Some(c) => {
                  let id = v[:c].to_owned()
                  match to_int(v[c + 1:].to_owned()) {
                    None => ()
                    Some(n) => {
                      let clamped = if n < 0 {
                        0
                      } else if n > 1000 {
                        1000
                      } else {
                        n
                      }
                      if !has_drag(drag, id) {
                        drag.push((id, clamped))
                      }
                    }
                  }
                }
              }
            }
          } else {
            // M2-L：不认识的段留着，不替宿主删。拼错的 `checked`、别人家的扩展字段都在这里。
            unknown.push(s)
          }
        }
      }
    }
  }
  { hidden, selected, scroll, value, checked, disabled, drag, unknown }
}

///|
/// 反向编码：没有的键不写，空状态就是空串（不留 `hidden=;selected=` 这种尾巴）。
/// scroll 段里偏移 0 不写——「滚回顶部」等于这一段消失。
pub fn encode_state(st : UiState) -> String {
  let mut s = ""
  if st.hidden.length() > 0 {
    s = "hidden=" + join_list(st.hidden)
  }
  if st.selected.length() > 0 {
    if s != "" {
      s = s + ";"
    }
    s = s + "selected=" + join_list(st.selected)
  }
  // M2-L：checked 段排在 selected 之后——两者同类（都是一组「处于某状态的 id」），
  // 放一起读起来才有意义；与 scroll/value 那种「id → 数值」段分开。
  if st.checked.length() > 0 {
    if s != "" {
      s = s + ";"
    }
    s = s + "checked=" + join_list(st.checked)
  }
  // M2-M：disabled 段与 hidden/selected/checked 同类（一组「处于某状态的 id」），
  // 排在它们之后、scroll/value 之前。
  if st.disabled.length() > 0 {
    if s != "" {
      s = s + ";"
    }
    s = s + "disabled=" + join_list(st.disabled)
  }
  let mut sc = ""
  let mut first = true
  for e in st.scroll {
    if e.1 != 0 {
      if !first {
        sc = sc + ","
      }
      first = false
      sc = sc + e.0 + ":" + e.1.to_string()
    }
  }
  if sc != "" {
    if s != "" {
      s = s + ";"
    }
    s = s + "scroll=" + sc
  }
  let mut vs = ""
  let mut first_v = true
  for e in st.value {
    if e.1 != "" {
      if !first_v {
        vs = vs + ","
      }
      first_v = false
      vs = vs + e.0 + ":" + esc_val(e.1)
    }
  }
  if vs != "" {
    if s != "" {
      s = s + ";"
    }
    s = s + "value=" + vs
  }
  // M2-Q：drag 段排在 value 之后。**与 scroll 不同，`0` 不省**——
  // scroll 的 0 等于「回顶部」（段消失），而 `drag=s:0` 是「拖到了最左」，
  // 省掉它就等于把手指按在左端这件事抹了。
  let mut ds = ""
  let mut first_d = true
  for e in st.drag {
    if !first_d {
      ds = ds + ","
    }
    first_d = false
    ds = ds + e.0 + ":" + e.1.to_string()
  }
  if ds != "" {
    if s != "" {
      s = s + ";"
    }
    s = s + "drag=" + ds
  }
  // M2-L：未知段接在最后，原样写回。**这一段的存在本身就是「库没替你删」的证据**——
  // 宿主拼错 `checked`、或塞了别家的扩展段，只要回包里还在，他自己就看得见。
  for u in st.unknown {
    if s != "" {
      s = s + ";"
    }
    s = s + u
  }
  s
}

///|
/// v1 兼容入口：老宿主/老用例只认 `hidden=`。
pub fn parse_hidden(state : String) -> Array[String] {
  parse_state(state).hidden
}

///|
pub fn hidden_state(hidden : Array[String]) -> String {
  encode_state({ hidden, selected: [], scroll: [], value: [], checked: [], disabled: [], unknown: [],
    drag: [] })
}

///|
/// 节点的祖先里有没有被隐藏的（自己隐藏也算）。子随父隐，避免挂到不存在的父上。
fn under_hidden(nodes : Array[Node], id : String, hidden : Array[String]) -> Bool {
  if in_list(hidden, id) {
    return true
  }
  let mut cur = id
  let mut steps = 0
  while steps <= nodes.length() {
    let mut pid = ""
    let mut found = false
    for n in nodes {
      if n.id == cur {
        pid = n.parent
        found = true
      }
    }
    if !found || pid == "" {
      return false
    }
    if in_list(hidden, pid) {
      return true
    }
    cur = pid
    steps = steps + 1
  }
  false
}

///|
/// 隐藏过滤：把隐藏节点连同其整棵子树摘掉（不是只摘自己，否则子会变成孤儿）
pub fn filter_hidden(nodes : Array[Node], hidden : Array[String]) -> Array[Node] {
  let out : Array[Node] = []
  for n in nodes {
    if !under_hidden(nodes, n.id, hidden) {
      out.push(n)
    }
  }
  out
}

///|
fn parent_of(nodes : Array[Node], id : String) -> String {
  for n in nodes {
    if n.id == id {
      return n.parent
    }
  }
  ""
}

///|
/// 拆 `verb:target`；不带冒号的动词（unselect）target 为空串。
fn split_verb(action : String) -> (String, String) {
  match action.find(":") {
    None => (action, "")
    Some(i) => (action[:i].to_owned(), action[i + 1:].to_owned())
  }
}

///|
/// 选中一个节点，并把同一父下的兄弟节点踢出选中集合——
/// 分段控件/标签栏一次只能亮一个，这条语义写在库里，不让每个页面各写一遍。
fn select_one(nodes : Array[Node], st : UiState, target : String) -> UiState {
  let par = parent_of(nodes, target)
  let kept : Array[String] = []
  for s in st.selected {
    if s != target && parent_of(nodes, s) != par {
      kept.push(s)
    }
  }
  kept.push(target)
  { hidden: st.hidden, selected: kept, scroll: st.scroll, value: st.value, checked: st.checked, disabled: st.disabled, unknown: st.unknown, drag: st.drag }
}

///|
fn drop_selected(st : UiState, target : String) -> UiState {
  let kept : Array[String] = []
  for s in st.selected {
    if s != target {
      kept.push(s)
    }
  }
  { hidden: st.hidden, selected: kept, scroll: st.scroll, value: st.value, checked: st.checked, disabled: st.disabled, unknown: st.unknown, drag: st.drag }
}

///|
/// M2-G：`visible: false` 的节点及其子树**初始不可见**。
/// 在 M2-G 之前这个字段从 M0-A 起就在 common 里，但**没有任何代码读它**——
/// 语法闸门放行了一年的空话（D25 之后第二例「收了却没执行」）。
///
/// 口径：
/// 1. 只保留**最上层**：祖先已经不可见时，后代自己写的 `visible:false` 不重复入列
///    （否则 `hidden` 段里全是冗余 id，回读时看不出谁才是根）；
/// 2. 结果按**文档顺序**，与 `hide` 的动作顺序无关，便于逐字节比对；
/// 3. `visible: true` 与不写完全等价。
pub fn init_hidden(nodes : Array[Node]) -> Array[String] {
  let out : Array[String] = []
  for n in nodes {
    if bool_field(n.fields, "visible", true) {
      continue
    }
    // 祖先里若已经有人不可见，这个就不用写了
    let mut blocked = false
    let mut cur = n.parent
    let mut steps = 0
    while cur != "" && steps <= nodes.length() {
      for m in nodes {
        if m.id == cur {
          if !bool_field(m.fields, "visible", true) {
            blocked = true
          }
          cur = m.parent
        }
      }
      steps = steps + 1
    }
    if !blocked {
      out.push(n.id)
    }
  }
  out
}

///|
/// M2-G：`selected: true` 是**初始选中**（与 `visible:false` 成对）。
/// 没有它，宿主想在首屏把某个标签点亮就只能写死 `selected=tab_a`——
/// 那是把「哪个标签默认亮」的知识塞进宿主，而宿主根本不该知道屏的内容。
pub fn init_selected(nodes : Array[Node]) -> Array[String] {
  let out : Array[String] = []
  for n in nodes {
    if bool_field(n.fields, "selected", false) {
      out.push(n.id)
    }
  }
  out
}

///|
/// M2-L：开着的开关（初值）。**只有 `Checkbox` 认 `checked`、`Switch` 认 `on`**，
/// 其余组件一律不算——`on` 对它们没有语义（见 `Box.on` 的字段注释）。
/// 与 `init_selected` 的差别：`selected` 折的是 `selected: true`（同父互斥由闸门管），
/// `checked` 没有互斥概念，两个 `checked: true` 同时成立是合法的（S25d 已钉）。
pub fn init_checked(nodes : Array[Node]) -> Array[String] {
  let out : Array[String] = []
  for n in nodes {
    let mut on = false
    if n.kind == "Checkbox" {
      on = bool_field(n.fields, "checked", false)
    }
    if n.kind == "Switch" {
      on = bool_field(n.fields, "on", false)
    }
    if on {
      out.push(n.id)
    }
  }
  out
}

///|
/// M2-M：声明了 `enabled: false` 的组件折成初态 `disabled` 段。
/// 只有 `Button` / `Checkbox` / `Switch` 有这个字段（schema 层已限），其余组件不看。
///
/// 与 `init_checked` 的分工：`init_checked` 决定「开着的」，这里决定「按不动的」。
/// 两者都由 `mark_*` 在出盒表时**覆盖**声明，声明从此只是初值。
pub fn init_disabled(nodes : Array[Node]) -> Array[String] {
  let out : Array[String] = []
  for n in nodes {
    let mut off = false
    if n.kind == "Button" || n.kind == "Checkbox" || n.kind == "Switch" {
      // `enabled` 写 false 才算禁用；不写或写 true 都是可用（与 Box.en 的口径一致）
      off = !bool_field(n.fields, "enabled", true)
    }
    if off {
      out.push(n.id)
    }
  }
  out
}

///|
/// M2-G：这一屏的**初态**。`render` 把它连同几何一起回给宿主，宿主照抄即可；
/// 之后一律由 `hidden`/`selected`/`checked`/`disabled` 段接管，不再有第二处「初始」。
pub fn init_state(nodes : Array[Node]) -> UiState {
  {
    hidden: init_hidden(nodes),
    selected: init_selected(nodes),
    scroll: [],
    value: [],
    checked: init_checked(nodes),
    disabled: init_disabled(nodes),
    unknown: [],
    drag: [],
  }
}

///|
/// M2-F：AST 里有没有这个 id。`show` 用它区分「目标不存在」（走不通）与「目标存在但被藏」。
fn has_node(nodes : Array[Node], id : String) -> Bool {
  for n in nodes {
    if n.id == id {
      return true
    }
  }
  false
}

///|
/// M2-F：从 target 往上走，收集**真正挡路**的祖先（在 hidden 里的那些）。
/// 只收挡路的，不是把整个 hidden 清空——否则 `show:body` 会顺手放出别的面板（S15 钉这条）。
fn blocking_ancestors(nodes : Array[Node], target : String, hidden : Array[String]) -> Array[String] {
  let out : Array[String] = []
  let mut cur = target
  let mut steps = 0
  while steps <= nodes.length() {
    let mut pid = ""
    let mut found = false
    for n in nodes {
      if n.id == cur {
        pid = n.parent
        found = true
      }
    }
    if !found || pid == "" {
      return out
    }
    if in_list(hidden, pid) {
      out.push(pid)
    }
    cur = pid
    steps = steps + 1
  }
  out
}

///|
/// 单个动词。只认下面 6 个，不认识的**不执行**，由调用方如实报 handled=false。
/// 未知目标也不报错：隐藏一个不存在的 id 是空操作，不是错误（页面可能在数据到达前就点了）。
fn apply_step(
  nodes : Array[Node],
  action : String,
  st : UiState,
) -> (Bool, UiState) {
  let (verb, target) = split_verb(action)
  if verb == "unselect" {
    return (true, { hidden: st.hidden, selected: [], scroll: st.scroll, value: st.value, checked: st.checked, disabled: st.disabled, unknown: st.unknown, drag: st.drag })
  }
  if target == "" {
    return (false, st)
  }
  // M2-L：三个开关动词。与 select/unselect 的区别是**不互斥**——开关可以全开。
  if verb == "check" || verb == "uncheck" || verb == "togglecheck" {
    // 目标必须是真实存在的 Checkbox/Switch。对 Button 用 togglecheck 不假装有语义，
    // 目标不存在也不静默成功——与 show 同纪律（S26d/S26e）。
    let mut is_switch = false
    let mut exists = false
    for n in nodes {
      if n.id == target {
        exists = true
        if n.kind == "Checkbox" || n.kind == "Switch" {
          is_switch = true
        }
      }
    }
    if !exists || !is_switch {
      return (false, st)
    }
    let was_on = in_list(st.checked, target)
    let want_on = if verb == "check" {
      true
    } else if verb == "uncheck" {
      false
    } else {
      !was_on
    }
    let next : Array[String] = []
    for c in st.checked {
      if c != target {
        next.push(c)
      }
    }
    if want_on {
      next.push(target)
    }
    // 幂等：值没变也报成功（`check` 一个已经开着的开关不是错误）
    return (
      true,
      {
        hidden: st.hidden,
        selected: st.selected,
        scroll: st.scroll,
        value: st.value,
        checked: next,
        disabled: st.disabled,
        unknown: st.unknown,
        drag: st.drag,
      },
    )
  }
  // M2-M：`disable` / `enable` 改的是「按不按得动」，不是「开不开」。
  // 目标必须是真实存在的 Button/Checkbox/Switch——`Slider`/`Tabs`/`TextField` 没有 enabled 字段，
  // 对它们用这两个动词不假装有语义（与 disable 动词对 Text 的纪律一致）。
  if verb == "disable" || verb == "enable" {
    let mut is_able = false
    let mut exists = false
    for n in nodes {
      if n.id == target {
        exists = true
        if n.kind == "Button" || n.kind == "Checkbox" || n.kind == "Switch" {
          is_able = true
        }
      }
    }
    if !exists || !is_able {
      return (false, st)
    }
    let was_off = in_list(st.disabled, target)
    let want_off = if verb == "disable" {
      true
    } else {
      false
    }
    // 幂等：值没变也算成功（disable 一个已经禁用的按钮不是错误）
    let _ = was_off
    let next : Array[String] = []
    for c in st.disabled {
      if c != target {
        next.push(c)
      }
    }
    if want_off {
      next.push(target)
    }
    return (
      true,
      {
        hidden: st.hidden,
        selected: st.selected,
        scroll: st.scroll,
        value: st.value,
        checked: st.checked,
        disabled: next,
        unknown: st.unknown,
        drag: st.drag,
      },
    )
  }
  if verb == "hide" {
    let next : Array[String] = []
    for h in st.hidden {
      next.push(h)
    }
    if !in_list(next, target) {
      next.push(target)
    }
    return (true, { hidden: next, selected: st.selected, scroll: st.scroll, value: st.value, checked: st.checked, disabled: [], unknown: st.unknown, drag: st.drag })
  }
  if verb == "show" {
    // M2-F：`show` 的语义从「删掉 hidden 里的这个 id」改成「让它真的可见」。
    // 两种情况必须区分开，否则 handled 会给「什么也没发生」发绿卡（实验实测过）：
    //   1) 目标不在 AST 里 → 走不通，整串失败（原子性照旧），不许装成功；
    //   2) 目标自己没被藏、但祖先在 hidden 里 → 连带把挡路的祖先从 hidden 去掉
    //      （对称于 hide 的「连带整棵子树」，见规格卡 §4）。
    if !has_node(nodes, target) {
      return (false, st)
    }
    let blocked = blocking_ancestors(nodes, target, st.hidden)
    let kept : Array[String] = []
    for h in st.hidden {
      if h != target && !in_list(blocked, h) {
        kept.push(h)
      }
    }
    return (true, { hidden: kept, selected: st.selected, scroll: st.scroll, value: st.value, checked: st.checked, disabled: [], unknown: st.unknown, drag: st.drag })
  }
  if verb == "toggle" {
    let kept : Array[String] = []
    let mut had = false
    for h in st.hidden {
      if h == target {
        had = true
      } else {
        kept.push(h)
      }
    }
    if !had {
      kept.push(target)
    }
    return (true, { hidden: kept, selected: st.selected, scroll: st.scroll, value: st.value, checked: st.checked, disabled: [], unknown: st.unknown, drag: st.drag })
  }
  if verb == "select" {
    return (true, select_one(nodes, st, target))
  }
  if verb == "tselect" {
    if in_list(st.selected, target) {
      return (true, drop_selected(st, target))
    }
    return (true, select_one(nodes, st, target))
  }
  if verb == "scrollto" || verb == "scrollby" {
    // 目标形如 `feed=40`，且必须是滚动容器：滚一个不存在的容器没有可解释的结果，
    // 这里不能像 hide 那样当空操作（藏不存在的 id 只是数据还没到，滚不存在的容器是调用方写错了）。
    match target.find("=") {
      None => return (false, st)
      Some(i) => {
        let cid = target[:i].to_owned()
        let mut is_sc = false
        for n in nodes {
          if n.id == cid && n.kind == "ScrollView" {
            is_sc = true
          }
        }
        match to_int(target[i + 1:].to_owned()) {
          None => return (false, st)
          Some(v) => {
            if !is_sc {
              return (false, st)
            }
            let next : Array[(String, Int)] = []
            let mut cur = 0
            for e in st.scroll {
              if e.0 == cid {
                cur = e.1
              } else {
                next.push(e)
              }
            }
            let nv = if verb == "scrollto" {
              v
            } else {
              cur + v
            }
            next.push((cid, nv))
            return (true, { hidden: st.hidden, selected: st.selected, scroll: next, value: st.value, checked: st.checked, disabled: st.disabled, unknown: st.unknown, drag: st.drag })
          }
        }
      }
    }
  }
  (false, st)
}

///|
/// 动作串：`;` 分隔多步（`select:tab_b;show:pa_b;hide:pa_a`）。
/// **原子性**：任何一步走不通，整串都不执行、状态原样返回——
/// 执行一半的界面比不执行更难查，所以宁可全不做。
pub fn apply_action(
  nodes : Array[Node],
  action : String,
  st : UiState,
) -> (Bool, UiState) {
  let mut cur = st
  for part in action.split(";") {
    let step = part.to_owned()
    if step != "" {
      let (ok, next) = apply_step(nodes, step, cur)
      if !ok {
        return (false, st)
      }
      cur = next
    }
  }
  (true, cur)
}

///|
/// 一次点击的全部结论。几何（boxes）与状态（state）一起回，宿主不必自己拼。
pub struct Dispatch {
  hit : Bool
  id : String
  kind : String
  handler : String
  action : String
  handled : Bool
  /// M2-J：命中了、但被 `en == false` 的盒拦下（吞掉点击、不冒泡给祖先）。
  /// 与「命中但没有动作的组件」区分：那种情况 `blocked=false`、`handler=""`。
  blocked : Bool
  state : String
  boxes : Array[Box]
}

///|
/// 沿命中链从叶到根找第一个有 `on_tap` 的节点：返回 (handler, action)。
/// 找不到给 ("","")——「没人接这个点击」是合法结果，不是错误。
fn find_handler(nodes : Array[Node], path : Array[String]) -> (String, String) {
  let mut handler = ""
  let mut action = ""
  let mut i = path.length() - 1
  while i >= 0 {
    if handler == "" {
      let pid = path[i]
      for n in nodes {
        if n.id == pid {
          match field_raw(n.fields, "on_tap") {
            Some(a) => {
              let v = unquote(a)
              if v != "" {
                handler = n.id
                action = v
              }
            }
            None => ()
          }
        }
      }
    }
    i = i - 1
  }
  (handler, action)
}

///|
/// 分派：状态 → 重挂可见节点 → 布局 → 标选中 → 命中 → 沿 path 叶到根找 on_tap → 执行 → 再布局
pub fn dispatch(
  nodes : Array[Node],
  state : String,
  x : Int,
  y : Int,
) -> Dispatch {
  let st0 = parse_state(state)
  // M2-C：值在布局**之前**注入——回显会改文本宽度，所以它必须参与测量，不能事后改盒
  let visible = with_drag(with_values(filter_hidden(nodes, st0.hidden), st0.value), st0.drag)
  // 先按无滚动布局，再钳位（能滚多远取决于几何），最后才平移——顺序不能换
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
  let boxes = mark_press(nodes, mark_hover(nodes, mark_focus(nodes, mark_view(apply_scroll(base, st.scroll), st.selected, st.checked, st.disabled), parse_focus(encode_state(st))), parse_hover(encode_state(st))), parse_press(encode_state(st)))
  match hit_test(boxes, x, y) {
    None => {
      // 点空不改状态——但钳位后的值要如实回（宿主递了越界偏移，这里已经改成合法的了）
      let out : Dispatch = {
        hit: false,
        id: "",
        kind: "",
        handler: "",
        action: "",
        handled: false,
        blocked: false,
        state: encode_state(st),
        boxes,
      }
      out
    }
    Some(h) => {
      let path = hit_path(boxes, x, y)
      // M2-J：命中链上（叶到根）遇到第一个 `en == false` 的盒就**吞掉这次点击**。
      // 为什么是吞掉而不是跳过继续往上找：`hit_path` 是根→叶，从末尾往前走。
      // 若这里「跳过禁用节点继续找」，父容器的 on_tap 就会被执行——
      // 这正是实验的第四条事实（卡片可点 + 卡里一个禁用的删除按钮 = 误触即删）。
      // 所以顺序是「先看有没有人被禁用，再谈谁接这个点击」。
      //
      // M2-AI：`ld == true`（提交中）走**同一个出口**，不新增第二套拦截语义。
      // 两个来源、一个结果：宿主只判 `blocked` 就够了，不必分辨「为什么不能点」——
      // 而分辨的结果也只有一个，就是「什么都别做」。
      // 为什么 loading 必须拦：它的存在意义就是「请求已经发出去了，别再来一下」，
      // 不拦就等于写不写都一样（D95 的起点读数：busy 与 idle 逐字段相同，state 照样变）。
      let mut blocker = ""
      let mut bi = path.length() - 1
      while bi >= 0 && blocker == "" {
        let pid = path[bi]
        for b in boxes {
          if b.id == pid && (!b.en || b.ld) {
            blocker = pid
          }
        }
        bi = bi - 1
      }
      if blocker != "" {
        let mut bkind = ""
        for b in boxes {
          if b.id == blocker {
            bkind = b.kind
          }
        }
        // 没执行就是没执行：handler/action 一律空串，状态一个字不动，boxes 用当前这版。
        let out : Dispatch = {
          hit: true,
          id: blocker,
          kind: bkind,
          handler: "",
          action: "",
          handled: false,
          blocked: true,
          state: encode_state(st),
          boxes,
        }
        return out
      }
      // M2-L：开关的翻转是**控件本体语义**，不是业务动作——所以不需要写 `on_tap`。
      // 为什么与 Button 不同：Button 点一下要做什么，只有页面知道（提交/删除/跳转），
      // 所以必须显式写 `on_tap`；而 Checkbox/Switch 点一下就是「把我翻过来」，
      // 这是它作为控件的定义，不是页面的事。让宿主写 `on_tap: "togglecheck:cb"` 等于
      // 强迫他把自己的 id 抄一遍，抄错就静默不生效。
      //
      // 顺序刻意放在 blocker 之后、find_handler 之前：
      // 1) 禁用优先——`enabled:false` 的开关点了不许翻（A27 钉这条）；
      // 2) 翻转与 on_tap 可以并存——先翻，再跑页面自己的动作（`on_tap` 若存在）。
      let mut st_after_toggle = st
      let mut toggled = false
      let mut hkind = ""
      for b in boxes {
        if b.id == h.id {
          hkind = b.kind
        }
      }
      if hkind == "Checkbox" || hkind == "Switch" {
        let (ok, ns) = apply_step(nodes, "togglecheck:" + h.id, st)
        if ok {
          st_after_toggle = ns
          toggled = true
        }
      }
      // M2-AB：段点击 = `Tabs` 的**控件本体育义**，与 Checkbox/Switch 的翻转同构。
      //
      // 为什么不让页面写 `on_tap: "select:<自己的id>"`：那等于强迫宿主把段的 id 抄一遍，
      // 抄错就静默不生效（M2-L 对 Checkbox 的原话，A175 的起点实测就是这句的实证：
      // 段上不写 on_tap 时 `hit=true kind=Button handled=false`——点了个哑块）。
      // 而且每加一段要改两处（一条子行 + 一处动作串），段是数据这件事被搅成「段自带动作」。
      //
      // 为什么不新增 `tabto:` 动词：`select:<段 id>` 已经能表达「把哪一段选上」，
      // 再加一个按序号的入口就是「同一能力的第二个入口」——M2-I 收口过的那类问题
      // （同父互斥在 `select_one` 里只有一处实现，第二个入口必然分叉）。
      //
      // 判据是「父是不是 Tabs」，不是「段是不是 Button」：段长什么样归 Tabs 管，
      // 将来段要换成图标按钮/文字块，这一条不用再改（E98：段是节点，不是一种组件）。
      let mut st_after_own = st_after_toggle
      let mut tabbed = false
      let mut tab_owner = ""
      // 这里没有 `if !toggled && h.parent != ""` 守卫，两条都经不起用例（变异 AB-14）：
      // - `!toggled`：不可达。blocked 早已 `return`，而 `toggled` 只对 Checkbox/Switch 成立；
      //   真要让 Tabs 下的 Checkbox 只翻不切，那是另一种语义，当前没有样本要求（A184 钉的是两义并存）。
      // - `h.parent != ""`：被 `kind_of` 的 `None` 兜住——顶层节点 `parent` 是空串，查不到 kind。
      // 不可达的分支一律删（E87：不可达的防御等于没有判据）。
      let mut pk = ""
      for n in nodes {
        if n.id == h.parent {
          pk = n.kind
        }
      }
      if pk == "Tabs" {
        let (tok, tns) = apply_step(nodes, "select:" + h.id, st_after_toggle)
        if tok {
          st_after_own = tns
          tabbed = true
          tab_owner = h.parent
        }
      }
      // M2-M / M2-AB：`on_change` —— 本体育义落地之后，跑**声明它的那个节点**的动作。
      //
      // 谁是「它」：开关读**自己**（`Checkbox`/`Switch` 是控件，声明写在它身上），
      // 段读**父**（段是数据，声明写在 `Tabs` 上，段自己不带声明）。
      // 这条区分要写死：让段也去读自己的 on_change，等于承认「段是一种控件」，
      // 与 E98「段是节点」冲突。
      //
      // 为什么在本体育义之后：标签就是「change」，它该看到**变化之后**的状态
      // （S27h 用自指的 `check:agree` 分辨这个顺序：先 toggle 再 check 幂等 → 终态 on；
      //  反过来则 check 成 on 又被 toggle 翻成 off）。
      // 为什么在 on_tap 之前：on_tap 是页面自己的业务动作，on_change 是控件的副作用，
      // 副作用先落地，业务动作看到的是「副作用已经生效」的世界。
      // 失败不回滚本体育义（S27f / A178）：翻转与切段是控件语义，on_change 是附加副作用——
      // 宿主写错一个 id，不该让用户点了没反应（那样更问不出问题）。
      let change_id = if toggled {
        h.id
      } else if tabbed {
        tab_owner
      } else {
        ""
      }
      let mut st_after_change = st_after_own
      if change_id != "" {
        let mut ocv = ""
        for n in nodes {
          if n.id == change_id {
            ocv = str_field(n.fields, "on_change")
          }
        }
        if ocv != "" {
          let (cok, craw) = apply_action(nodes, ocv, st_after_own)
          if cok {
            st_after_change = craw
          }
        }
      }
      // M2-X：`×` 是合成盒，它自己不带任何声明——动作写在它的父 Dialog 的 `on_close` 上。
      //
      // 为什么不给盒加第 29 个字段 `act`：`on_close` 已经在节点上，`dispatch` 手里就有 `nodes`，
      // 搬进盒里是一次**纯冗余的传播**，代价是 96 个盒的逐字节形态全动一遍、5 处盒复制点全补，
      // 收益为零。E86 的反面正是这条：补字段必须先证明「不补就做不到」。
      //
      // 为什么 `handler` 报叉自己的 id 而不是 Dialog 的 id：`handler` 的语义是「谁接住了这一下」，
      // 用户点的是叉。对话框因此被关掉是 `action` 的效果。分开才问得清
      // 「叉被点了但没关」与「对话框自己接了点击」。
      let (handler, action) = if h.kind == "Close" {
        let mut act = ""
        for n in visible {
          if n.id == h.parent {
            act = str_field(n.fields, "on_close")
          }
        }
        if act == "" {
          ("", "")
        } else {
          (h.id, act)
        }
      } else {
        find_handler(visible, path)
      }
      let (handled, next_raw) = if handler == "" {
        // 没有 on_tap：本体育义（翻转 / 切段）本身已经算「处理了」，
        // 两者都没有才是真的什么也没做
        (toggled || tabbed, st_after_change)
      } else {
        // M2-F：传**完整 AST**，不是过滤后的可见树。`show` 要回答两个问题——目标到底存不存在、
        // 它的祖先里谁被藏着——这两件事在过滤后的树上问不出来（被藏的恰好都被摘掉了）。
        let (aok, araw) = apply_action(nodes, action, st_after_change)
        (aok || toggled || tabbed, araw)
      }
      let base2 = layout_screen(with_drag(with_values(filter_hidden(nodes, next_raw.hidden), next_raw.value), next_raw.drag))
      let next : UiState = {
        hidden: next_raw.hidden,
        selected: next_raw.selected,
        scroll: clamp_scroll(base2, next_raw.scroll),
        value: next_raw.value,
        checked: next_raw.checked,
        disabled: next_raw.disabled,
        unknown: next_raw.unknown,
        drag: next_raw.drag,
      }
      let out : Dispatch = {
        hit: true,
        id: h.id,
        kind: h.kind,
        handler,
        action,
        handled,
        blocked: false,
        state: encode_state(next),
        boxes: mark_press(nodes, mark_hover(nodes, mark_focus(nodes, mark_view(apply_scroll(base2, next.scroll), next.selected, next.checked, next.disabled), parse_focus(encode_state(next))), parse_hover(encode_state(next))), parse_press(encode_state(next))),
      }
      out
    }
  }
}


