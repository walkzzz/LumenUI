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
            if n == "Named" {
              // M2-V：名字必须在色板里。**校验也读 `palette()`**——与 `named_ink` 同一份，
              // 否则「能过闸门的名字」会多于「真能解析的名字」，多出来的那部分就是
              // 「写了没反馈」（本项目最贵的一类缺陷，且这一条还是我们自己造的）。
              match first_quoted(raw) {
                Some(nm) =>
                  if is_named_color(nm) {
                    None
                  } else {
                    Some(
                      "`\{spec.name}` 的语义色 `\{nm}` 不在色板内（可用：primary/on_primary/secondary/surface/on_surface/surface_variant/on_surface_variant/outline/error/on_error/danger/warning）",
                    )
                  }
                None => Some("`\{spec.name}` 的 `Named(...)` 缺名字")
              }
            } else {
              None
            }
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
      // M2-Z：E3 跨字段判定要用的两个值。**只有单字段校验通过才记**——
      // 否则 `active: 33` 会同时报 E1b（值域）与 E3（越界），一条坏值两个错。
      let mut count_v : Int? = None
      let mut active_v : Int? = None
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
              None =>
                if p.kind == "Tabs" && k == "count" {
                  count_v = to_int(rawv)
                } else if p.kind == "Tabs" && k == "active" {
                  active_v = to_int(rawv)
                }
            }
          }
        }
      }
      if id == "" {
        diags.push({ code: "E1a", line: ln, msg: "\{p.kind} 缺少必填字段 `id`" })
      }
      // M2-Z：E3 跨字段约束。逐字段域校验（E1b）拦不住「各自合法、合起来无意义」：
      // `count: 2, active: 5` 两个值都在域内（0..32 / 1..32），合起来却说
      // 「2 个槽位里第 5 个是活动的」。这类声明必须在声明侧拒（**E96**）——
      // 一旦放到绘制层，就是让绘制层去钳位一个「本来就不该存在」的索引，
      // 而钳位分支永远得不到合法输入、也就永远不会被用例证明。
      //
      // 两条边界：
      // 1. **只对 Tabs**：其它组件的「跨字段」各有各的语义（Slider 的 min/max 等），
      //    本段不为它们开口子，也不假装已经覆盖；
      // 2. **只在单字段都通过时判**：值域错报 E1b，不叠加 E3。
      if p.kind == "Tabs" {
        match (count_v, active_v) {
          (Some(n), Some(a)) =>
            if a >= n {
              diags.push({
                code: "E3",
                line: ln,
                msg: "Tabs 的 `active: \{a}` 越界：`count: \{n}` 只有 \{n} 个槽位（下标 0..\{n - 1}）",
              })
            }
          (None, Some(a)) =>
            diags.push({
              code: "E3",
              line: ln,
              msg: "Tabs 写了 `active: \{a}` 却没有 `count`：活动槽位需要槽位数才成立",
            })
          _ => ()
        }
      }
      if parent.length() > 0 && !known_ids.contains(parent) {
        diags.push({ code: "E2", line: ln, msg: "父级 `\{parent}` 尚未挂载，进入延迟队列" })
      }
      (Some({ kind: p.kind, id, parent, fields: p.fields }), diags)
    }
  }
}

///|
/// M2-I：同一 `parent_id` 下只允许一个 `selected: true`。
///
/// 为什么要在闸门这一侧收口：`select:` 动作是**同父互斥**的（`select_one` 只保留
/// `parent(s) != par` 的），而 `selected: true` 声明此前完全不互斥——同父写两个，
/// 首帧两个都亮，点一下才自动收敛。所有交互用例都会绿，坏的只有首帧（与 D24 同型）。
/// 同一个概念的两个入口不许给两个答案，所以声明侧对齐动作侧。
///
/// 三处刻意留下的边界：
/// 1. **顶层不参与**（`parent` 为空串）：屏幕上没有「顶层选中组」这个概念；
/// 2. **只拦源码声明**：宿主手写 `state=selected=a,b` 仍然合法，点一下即收敛——
///    闸门管的是语料，不是运行时状态（要做就得在 `decode_state` 里归一，另一件事）；
/// 3. **不校验组件类型**：`Text` 写 `selected: true` 也能过，那是另一条口子。
fn selected_true(node : Node) -> Bool {
  for (k, v) in node.fields {
    if k == "selected" {
      return unquote(v) == "true"
    }
  }
  false
}

///|
/// 报错时要说清「谁先占了组」——只写「某处冲突」等于让人自己猜。
fn owner_of(owner : Array[(String, String)], parent : String) -> String {
  for p in owner {
    if p.0 == parent {
      return p.1
    }
  }
  ""
}

///|
pub fn check_file(lines : Array[String]) -> CheckResult {
  let ids : Array[String] = []
  let kinds : Array[(String, String)] = []
  let diags : Array[Diag] = []
  let nodes : Array[Node] = []
  // 已被占用的选中组（parent id）与占位者（node id），用来在报错时说清「谁先占了组」
  let sel_groups : Array[String] = []
  let sel_owner : Array[(String, String)] = []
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
      if d.code == "E0" || d.code == "E1a" || d.code == "E1b" || d.code == "E1c" ||
        d.code == "E3" {
        // M2-Z：`E3`（跨字段约束）与 E1a/E1b 同级——它拒的是**声明本身自相矛盾**，
        // 不是「还没准备好」（那是 E2 的软失败）。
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
        } else if nd.parent != "" && selected_true(nd) && in_list(sel_groups, nd.parent) {
          // 同父撞车：后出现的整行被拒（先写先赢），并说清被谁挡住
          rejected = rejected + 1
          diags.push({
            code: "E-SELGROUP",
            line: ln,
            msg: "父级 `\{nd.parent}` 下已有 selected:true 的 `\{owner_of(sel_owner, nd.parent)}`，同一组只能有一个选中项",
          })
        } else {
          mounted = mounted + 1
          nodes.push(nd)
          ids.push(nd.id)
          kinds.push((nd.id, nd.kind))
          if nd.parent != "" && selected_true(nd) {
            sel_groups.push(nd.parent)
            sel_owner.push((nd.parent, nd.id))
          }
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

