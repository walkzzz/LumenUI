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
    let s = p.to_string()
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
}

///|
pub fn parse_state(state : String) -> UiState {
  let hidden : Array[String] = []
  let selected : Array[String] = []
  let scroll : Array[(String, Int)] = []
  let value : Array[(String, String)] = []
  for seg in state.split(";") {
    let s = seg.to_string()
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
          }
        }
      }
    }
  }
  { hidden, selected, scroll, value }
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
  s
}

///|
/// v1 兼容入口：老宿主/老用例只认 `hidden=`。
pub fn parse_hidden(state : String) -> Array[String] {
  parse_state(state).hidden
}

///|
pub fn hidden_state(hidden : Array[String]) -> String {
  encode_state({ hidden, selected: [], scroll: [], value: [] })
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
  { hidden: st.hidden, selected: kept, scroll: st.scroll, value: st.value }
}

///|
fn drop_selected(st : UiState, target : String) -> UiState {
  let kept : Array[String] = []
  for s in st.selected {
    if s != target {
      kept.push(s)
    }
  }
  { hidden: st.hidden, selected: kept, scroll: st.scroll, value: st.value }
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
/// M2-G：这一屏的**初态**。`render` 把它连同几何一起回给宿主，宿主照抄即可；
/// 之后一律由 `hidden`/`selected` 段接管，不再有第二处「初始」。
pub fn init_state(nodes : Array[Node]) -> UiState {
  { hidden: init_hidden(nodes), selected: init_selected(nodes), scroll: [], value: [] }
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
    return (true, { hidden: st.hidden, selected: [], scroll: st.scroll, value: st.value })
  }
  if target == "" {
    return (false, st)
  }
  if verb == "hide" {
    let next : Array[String] = []
    for h in st.hidden {
      next.push(h)
    }
    if !in_list(next, target) {
      next.push(target)
    }
    return (true, { hidden: next, selected: st.selected, scroll: st.scroll, value: st.value })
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
    return (true, { hidden: kept, selected: st.selected, scroll: st.scroll, value: st.value })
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
    return (true, { hidden: kept, selected: st.selected, scroll: st.scroll, value: st.value })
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
            return (true, { hidden: st.hidden, selected: st.selected, scroll: next, value: st.value })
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
    let step = part.to_string()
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
  let visible = with_values(filter_hidden(nodes, st0.hidden), st0.value)
  // 先按无滚动布局，再钳位（能滚多远取决于几何），最后才平移——顺序不能换
  let base = layout_screen(visible)
  let st : UiState = {
    hidden: st0.hidden,
    selected: st0.selected,
    scroll: clamp_scroll(base, st0.scroll),
    value: st0.value,
  }
  let boxes = mark_selected(apply_scroll(base, st.scroll), st.selected)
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
      let mut blocker = ""
      let mut bi = path.length() - 1
      while bi >= 0 && blocker == "" {
        let pid = path[bi]
        for b in boxes {
          if b.id == pid && !b.en {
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
      let (handler, action) = find_handler(visible, path)
      let (handled, next_raw) = if handler == "" {
        (false, st)
      } else {
        // M2-F：传**完整 AST**，不是过滤后的可见树。`show` 要回答两个问题——目标到底存不存在、
        // 它的祖先里谁被藏着——这两件事在过滤后的树上问不出来（被藏的恰好都被摘掉了）。
        apply_action(nodes, action, st)
      }
      let base2 = layout_screen(with_values(filter_hidden(nodes, next_raw.hidden), next_raw.value))
      let next : UiState = {
        hidden: next_raw.hidden,
        selected: next_raw.selected,
        scroll: clamp_scroll(base2, next_raw.scroll),
        value: next_raw.value,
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
        boxes: mark_selected(apply_scroll(base2, next.scroll), next.selected),
      }
      out
    }
  }
}


