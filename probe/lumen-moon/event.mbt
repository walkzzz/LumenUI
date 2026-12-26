///|
/// M1-D 事件执行器：把「命中 → 冒泡找处理者 → 执行动作 → 重排几何」做成库内一条链。
/// 页面只负责把坐标和状态串递进来、把回来的盒表画出来，不自己判语义。
///
/// 状态串故意用紧凑编码（`hidden=a,b`）而不是 JSON：
/// 现在只需要「哪些 id 被隐藏」，引一个 JSON 解析器进来是给自己找活；
/// 等真需要复杂状态再升级，届时改 apiVersion。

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
/// 解析状态串：`hidden=a,b` → ["a","b"]；空串或无该键 → []
pub fn parse_hidden(state : String) -> Array[String] {
  let out : Array[String] = []
  let prefix = "hidden="
  if state.length() >= prefix.length() &&
    state[:prefix.length()].to_owned() == prefix {
    let rest = state[prefix.length():].to_owned()
    for part in rest.split(",") {
      let s = part.to_string()
      if s != "" {
        out.push(s)
      }
    }
  }
  out
}

///|
/// 反向编码：[] → ""（空状态就是空串，不留 `hidden=` 这种尾巴）
pub fn hidden_state(hidden : Array[String]) -> String {
  if hidden.length() == 0 {
    return ""
  }
  let mut s = "hidden="
  let mut first = true
  for h in hidden {
    if !first {
      s = s + ","
    }
    first = false
    s = s + h
  }
  s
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
/// 执行一个动作串 `verb:target`。只认 hide / show / toggle 三个动词——
/// 不认识的动词**不执行**，由调用方如实报 handled=false（不许静默当成功）。
pub fn apply_action(
  action : String,
  hidden : Array[String],
) -> (Bool, Array[String], String) {
  let mut verb = action
  let mut target = ""
  let mut seen = false
  for part in action.split(":") {
    let s = part.to_string()
    if !seen {
      verb = s
      seen = true
    } else {
      target = s
    }
  }
  if target == "" {
    return (false, hidden, action)
  }
  let next : Array[String] = []
  for h in hidden {
    next.push(h)
  }
  if verb == "hide" {
    if !in_list(next, target) {
      next.push(target)
    }
    return (true, next, action)
  }
  if verb == "show" {
    let kept : Array[String] = []
    for h in next {
      if h != target {
        kept.push(h)
      }
    }
    return (true, kept, action)
  }
  if verb == "toggle" {
    if in_list(next, target) {
      let kept : Array[String] = []
      for h in next {
        if h != target {
          kept.push(h)
        }
      }
      return (true, kept, action)
    }
    next.push(target)
    return (true, next, action)
  }
  (false, hidden, action)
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
/// 分派：隐藏态 → 重挂可见节点 → 布局 → 命中 → 沿 path 叶到根找第一个有 on_tap 的节点 → 执行 → 再布局
pub fn dispatch(
  nodes : Array[Node],
  state : String,
  x : Int,
  y : Int,
) -> Dispatch {
  let hidden = parse_hidden(state)
  let visible = filter_hidden(nodes, hidden)
  let boxes = layout_screen(visible)
  match hit_test(boxes, x, y) {
    None => {
      let out : Dispatch = {
        hit: false,
        id: "",
        kind: "",
        handler: "",
        action: "",
        handled: false,
        state,
        boxes,
      }
      out
    }
    Some(h) => {
      let path = hit_path(boxes, x, y)
      let (handler, action) = find_handler(visible, path)
      let (handled, next_hidden) = if handler == "" {
        (false, hidden)
      } else {
        let (ok_a, nh, _) = apply_action(action, hidden)
        (ok_a, nh)
      }
      let out : Dispatch = {
        hit: true,
        id: h.id,
        kind: h.kind,
        handler,
        action,
        handled,
        state: hidden_state(next_hidden),
        boxes: layout_screen(filter_hidden(nodes, next_hidden)),
      }
      out
    }
  }
}


