///|
/// 校验层：L1 语法 → L2 白名单 → L3 字段/类型/枚举/范围 → L4 结构 → L5 配额
pub struct Node {
  kind : String
  id : String
  parent : String
  fields : Array[(String, String)]
}

///|
pub struct CheckResult {
  mounted : Int
  rejected : Int
  deferred : Int
  diags : Array[Diag]
  /// 单趟解析的结论：这一趟挂上来的节点。`mount_nodes` 只是它的视图，
  /// 不再第二次扫文本——否则「诊断」与「几何」来自两次解析。
  nodes : Array[Node]
}

///|
fn is_digit(c : UInt16) -> Bool {
  c >= 48 && c <= 57
}

///|
fn to_int(raw : String) -> Int? {
  if raw.length() == 0 {
    return None
  }
  let mut i = 0
  let mut neg = false
  if raw[0] == 45 {
    neg = true
    i = 1
  }
  if i >= raw.length() {
    return None
  }
  let mut acc = 0
  while i < raw.length() {
    let c = raw[i]
    if !is_digit(c) {
      return None
    }
    acc = acc * 10 + (c.to_int() - 48)
    i = i + 1
  }
  if neg {
    Some(-acc)
  } else {
    Some(acc)
  }
}

///|
fn is_number(raw : String) -> Bool {
  if raw.length() == 0 {
    return false
  }
  let mut i = 0
  if raw[0] == 45 {
    i = 1
  }
  let mut digits = 0
  let mut dots = 0
  while i < raw.length() {
    let c = raw[i]
    if is_digit(c) {
      digits = digits + 1
    } else if c == 46 {
      dots = dots + 1
    } else {
      return false
    }
    i = i + 1
  }
  digits > 0 && dots <= 1
}

///|
fn call_name(raw : String) -> String? {
  match raw.find("(") {
    Some(i) => Some(raw[0:i].to_owned())
    None => None
  }
}

///|
fn is_quoted(raw : String) -> Bool {
  raw.length() >= 2 && raw[0] == 34
}

///|
fn unquote(raw : String) -> String {
  if raw.length() >= 2 && raw[0] == 34 {
    let mut end = raw.length()
    if raw[end - 1] == 34 {
      end = end - 1
    }
    return raw[1:end].to_owned()
  }
  raw
}

///|
/// 枚举归一化（N1）：`Fit::Cover` → `Cover`，取最后一个 `::` 之后的部分
fn last_segment(raw : String) -> String {
  let mut last = -1
  let mut i = 0
  while i + 1 < raw.length() {
    if raw[i] == 58 && raw[i + 1] == 58 {
      last = i
    }
    i = i + 1
  }
  if last < 0 {
    raw
  } else {
    raw[last + 2:].to_owned()
  }
}

///|
fn check_value(spec : FSpec, raw : String) -> String? {
  match spec.k {
    KStr =>
      if is_quoted(raw) {
        None
      } else {
        Some("`\{spec.name}` 需要字符串字面量，实际 `\{raw}`")
      }
    KInt =>
      match to_int(raw) {
        None => Some("`\{spec.name}` 需要整数，实际 `\{raw}`")
        Some(v) =>
          if v < spec.lo || v > spec.hi {
            Some("`\{spec.name}` = \{v} 越界，应在 [\{spec.lo}, \{spec.hi}]")
          } else {
            None
          }
      }
    KFloat =>
      if is_number(raw) {
        None
      } else {
        Some("`\{spec.name}` 需要数值，实际 `\{raw}`")
      }
    KBool =>
      if raw == "true" || raw == "false" {
        None
      } else {
        Some("`\{spec.name}` 需要 true/false，实际 `\{raw}`")
      }
    KEnum => {
      let val = last_segment(unquote(raw))
      if spec.opts.contains(val) {
        None
      } else {
        Some("`\{spec.name}` 不接受 `\{val}`，可选：\{spec.opts.join(", ")}")
      }
    }
    KLen =>
      if is_number(raw) {
        None
      } else {
        match call_name(raw) {
          Some(n) =>
            if ["Pct", "Px", "Vw", "Vh"].contains(n) {
              None
            } else {
              Some("`\{spec.name}` 的长度构造器 `\{n}` 不在白名单 [Pct, Px, Vw, Vh]")
            }
          None => Some("`\{spec.name}` 需要长度值，实际 `\{raw}`")
        }
      }
    KColor =>
      match call_name(raw) {
        Some(n) =>
          if ["Rgb", "Rgba", "Named"].contains(n) {
            None
          } else {
            Some("`\{spec.name}` 的颜色构造器 `\{n}` 不在白名单 [Rgb, Rgba, Named]")
          }
        None =>
          if is_quoted(raw) {
            None
          } else {
            Some("`\{spec.name}` 需要颜色值，实际 `\{raw}`")
          }
      }
    KStyle =>
      if is_quoted(raw) || raw.length() > 0 {
        None
      } else {
        Some("`\{spec.name}` 需要样式值")
      }
    KAnim => {
      let val = unquote(raw)
      let set = if spec.opts.is_empty() { anims() } else { spec.opts }
      if set.contains(val) || is_quoted(raw) {
        None
      } else {
        Some("`\{spec.name}` 不接受动画 `\{val}`")
      }
    }
    KBind =>
      if raw.length() > 0 {
        None
      } else {
        Some("`\{spec.name}` 需要绑定名")
      }
  }
}

///|
/// 校验单行；E0/E1 级 diag 表示该行被拒，E2 表示延迟挂载（保留）
pub fn check_line(
  raw : String,
  ln : Int,
  known_ids : Array[String],
  known_kinds : Array[(String, String)],
) -> (Node?, Array[Diag]) {
  let (pl, d0) = parse_line(raw, ln)
  if d0.length() > 0 {
    return (None, d0)
  }
  match pl {
    None => (None, [])
    Some(p) => {
      let diags : Array[Diag] = []
      if !is_component(p.kind) {
        return (
          None,
          [{ code: "E1c", line: ln, msg: "未知组件 `\{p.kind}`（不在 10 组件封闭集内）" }],
        )
      }
      let specs = match fields_of(p.kind) {
        Some(s) => s
        None => return (None, [{ code: "E1c", line: ln, msg: "无字段表：\{p.kind}" }])
      }
      let mut id = ""
      let mut parent = ""
      for pair in p.fields {
        let k = pair.0
        let rawv = pair.1
        if k == ".." {
          continue
        }
        match find_spec(specs, k) {
          None =>
            diags.push({ code: "E1a", line: ln, msg: "\{p.kind} 无字段 `\{k}`" })
          Some(spec) => {
            if k == "id" {
              id = unquote(rawv)
            }
            if k == "parent_id" {
              parent = unquote(rawv)
            }
            match check_value(spec, rawv) {
              Some(m) => diags.push({ code: "E1b", line: ln, msg: m })
              None => ()
            }
          }
        }
      }
      if id == "" {
        diags.push({ code: "E1a", line: ln, msg: "\{p.kind} 缺少必填字段 `id`" })
      }
      if parent.length() > 0 && !known_ids.contains(parent) {
        diags.push({ code: "E2", line: ln, msg: "父级 `\{parent}` 尚未挂载，进入延迟队列" })
      }
      (Some({ kind: p.kind, id, parent, fields: p.fields }), diags)
    }
  }
}

///|
pub fn check_file(lines : Array[String]) -> CheckResult {
  let ids : Array[String] = []
  let kinds : Array[(String, String)] = []
  let diags : Array[Diag] = []
  let nodes : Array[Node] = []
  let mut mounted = 0
  let mut rejected = 0
  let mut deferred = 0
  let mut ln = 1
  for raw in lines {
    let (node, ds) = check_line(raw, ln, ids, kinds)
    let mut fatal = false
    let mut soft = false
    for d in ds {
      diags.push(d)
      if d.code == "E0" || d.code == "E1a" || d.code == "E1b" || d.code == "E1c" {
        fatal = true
      }
      if d.code == "E2" {
        soft = true
      }
    }
    match node {
      Some(nd) =>
        if fatal {
          rejected = rejected + 1
        } else {
          mounted = mounted + 1
          nodes.push(nd)
          ids.push(nd.id)
          kinds.push((nd.id, nd.kind))
          if soft {
            deferred = deferred + 1
          }
        }
      None =>
        if fatal {
          rejected = rejected + 1
        }
    }
    ln = ln + 1
  }
  { mounted, rejected, deferred, diags, nodes }
}

