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
      // M2-AA 把这段**整块下移到结构层**（`check_file` 循环之后）：`Tabs` 成为容器后，
      // 「合法槽位数」不再只由 `count` 决定——有子实体时段数就是子数，而子行还在后面。
      // 在逐行阶段判，只能判出「active 无 count」，却判不出「active 超过子数」，
      // 两条规则分居两处必然漂移。所以：逐行阶段不碰 Tabs 的跨字段约束，
      // 统一由循环后的结构层一次判完（见 `check_file` 末尾；Tabs 的 `count`/`active`
      // 一致性全部在那里，本函数不再对 Tabs 做任何跨字段判定）。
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
/// M2-AA / M2-AB：结构层的判定（`E3` 跨字段、`E1d` 挂载合法性）都要报行号，
/// 而 `Node` 里没有行号。用一个「id → 行号」小表把行号带到循环之后，
/// 比给 `Node` 加字段便宜得多（加字段会动到所有构造点与两侧的 `Node` 字面量）。
fn line_of(lines : Array[(String, Int)], id : String) -> Int {
  for p in lines {
    if p.0 == id {
      return p.1
    }
  }
  0
}

///|
pub fn check_file(lines : Array[String]) -> CheckResult {
  let ids : Array[String] = []
  let kinds : Array[(String, String)] = []
  let diags : Array[Diag] = []
  let nodes : Array[Node] = []
  // M2-AA / M2-AB：id → 行号（结构层报错要用；`E3` 与 `E1d` 都在这层判）
  let id_lines : Array[(String, Int)] = []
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
          id_lines.push((nd.id, ln))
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
  // M2-AA / M2-Z：`Tabs` 的槽位一致性，**全部**在结构层一次判完。
  //
  // 为什么必须在**循环之后**：合法槽位数不再只由 `count` 决定。有段实体时
  // 槽位数就是子节点数，而子行排在父行后面——逐行阶段「子数」无从谈起。
  // 为什么仍归 `E3`：每一条都是「两个各自合法的东西合起来矛盾」——
  // `count: 2` 合法、3 个子合法、一起就自相矛盾（E96：跨字段约束属闸门职责，
  // 不许下移绘制层去钳位一个本来就不该存在的段数/活动下标）。
  // 为什么**有子**时 `count` 可选：段位置由子盒给出，`count` 已无信息量，
  // 写了就是冗余的第二真源，所以只校验「写了就必须对」；**无子**时保留 1.28.0
  // 旧语义（画 N 个空槽），四条旧规则一条不减，1.28.0 的像素与用例零回归。
  let keep : Array[Node] = []
  let mut rejected2 = rejected
  for nd in nodes {
    let mut cdecl : Int? = None
    let mut adecl : Int? = None
    if nd.kind == "Tabs" {
      for (k, v) in nd.fields {
        if k == "count" {
          cdecl = to_int(v)
        }
        if k == "active" {
          adecl = to_int(v)
        }
      }
    }
    let mut kids = 0
    if nd.kind == "Tabs" {
      for o in nodes {
        if o.parent == nd.id {
          kids = kids + 1
        }
      }
    }
    let mut bad = false
    let ln = line_of(id_lines, nd.id)
    if nd.kind == "Tabs" {
      if kids > 0 {
        // 有段实体：段数 = 子数
        match cdecl {
          Some(c) =>
            if c != kids {
              diags.push({
                code: "E3",
                line: ln,
                msg: "Tabs 的 `count: \{c}` 与真实段数 \{kids} 不一致：有段实体时段数就是子数，`count` 要么不写，要么必须相等",
              })
              bad = true
            }
          None => ()
        }
        match adecl {
          Some(a) =>
            if a >= kids {
              diags.push({
                code: "E3",
                line: ln,
                msg: "Tabs 的 `active: \{a}` 越界：本组只有 \{kids} 个段（下标 0..\{kids - 1}）",
              })
              bad = true
            }
          None => ()
        }
      } else {
        // 无段实体：1.28.0 旧语义
        match (cdecl, adecl) {
          (Some(n), Some(a)) =>
            if a >= n {
              diags.push({
                code: "E3",
                line: ln,
                msg: "Tabs 的 `active: \{a}` 越界：`count: \{n}` 只有 \{n} 个槽位（下标 0..\{n - 1}）",
              })
              bad = true
            }
          // M2-AA 撤掉了 M2-Z 的「有 `active` 无 `count` → E3」那一条（缺陷 D77）。
          // 它把一个**跨行事实**当成**单行事实**来判：单独一行 `Tabs { active: 0 }`
          // 有没有段、有没有槽位，逐行阶段根本不知道。而项目的 P8 铁律是
          // 「合法程序的每一行都必须能单行通过」——真实语料一写 `Tabs { active: 0 }`
          // （段由子给出、不写 count），这条就立刻误伤，把合法程序拒掉一行。
          // 现在：`active` 的合法性只跟「有效槽位数」比，而有效槽位数在整屏阶段
          // 才确定（有子=子数、无子=count）；无子又无 count 时 `active` 是无意义声明，
          // 不拒（`tabs`/`tab` 仍为 -1，画面上没有槽位可指）。这条欠账记在规格卡 §7。
          _ => ()
        }
      }
    }
    if !bad {
      keep.push(nd)
    } else {
      rejected2 = rejected2 + 1
    }
  }
  // M2-AB：`E1d` —— 非容器不许挂子。
  //
  // 为什么必须在这层（结构层）：判的不是「这一行自己合法不合法」，而是
  // 「这一行的父是谁、父能不能装子」。父行可能排在子行后面（合法写法），
  // 逐行阶段看得见的只有前面几行。
  //
  // 为什么不能继续靠「静默丢弃」（1.29.0 以前的真相）：`mounted` 照算、盒表少一个，
  // 每一步都在报成功。D78 是 `Tabs` 的个例，这一条是**整族**：`Button`/`Text`/
  // `ListTile`/`Slider` 挂子全都静默消失（M2-AB 起点实验第 5 组）。
  //
  // 为什么「父不存在」不走这条：那是 `E2` 软失败——父可能还没来（骨架先画、数据后到），
  // 这条子**可能**是合法程序的一部分，不能拒。两者语义不同，不许合并。
  //
  //
  // 为什么一趟就够（不是「迭代到不动点」）：判据只看「父的 kind」，而父都在同一批 `keep`
  // 里，所以 `A→B→C` 这种链在**同一趟**里会同时命中 B 与 C（B 的父是 A=叶子，C 的父是
  // B=叶子）。第一版写成了不动点迭代（`gone` + `while changed`），变异 AB-9 关掉连带后
  // A182 仍然全绿——连带分支不可达。不可达的分支等于没有判据，删掉（E87：宁可少写，
  // 不要写一条钉不住的防御）。
  let containers = ["Column", "Row", "Stack", "ScrollView", "Dialog", "Card", "Tabs"]
  let kinds2 : Array[(String, String)] = []
  for nd in keep {
    kinds2.push((nd.id, nd.kind))
  }
  let cur : Array[Node] = []
  let mut rejected3 = rejected2
  for nd in keep {
    let mut drop = false
    let mut why = ""
    if nd.parent != "" {
      match kind_of(kinds2, nd.parent) {
        Some(pk) =>
          if !containers.contains(pk) {
            drop = true
            why = "父级 `\{pk}` 不是容器，不能挂子节点（容器只有 Column/Row/Stack/ScrollView/Dialog/Card/Tabs）"
          }
        None => ()
      }
    }
    if drop {
      diags.push({ code: "E1d", line: line_of(id_lines, nd.id), msg: why })
      rejected3 = rejected3 + 1
    } else {
      cur.push(nd)
    }
  }
  { mounted: mounted - (rejected3 - rejected), rejected: rejected3, deferred, diags, nodes: cur }
}

///|
/// id → kind 小表查值（结构层用）。查不到给 `None`——
/// 「父还没来」与「父是叶子」是两件事，调用方必须能分开（前者走 `E2`，后者走 `E1d`）。
fn kind_of(m : Array[(String, String)], id : String) -> String? {
  for p in m {
    if p.0 == id {
      return Some(p.1)
    }
  }
  None
}

