///|
/// M2-C 受控输入：值存状态、渲染前注入、上限按码点截、回显走 text_from。
///
/// 三件事分得很开，避免互相污染：
/// 1. 编解码（`esc_val` / `unesc_val`）只认分隔符，不认节点；
/// 2. 注入（`with_values`）在布局之前把状态写回节点字段——布局核与绘制层看不到「状态」；
/// 3. 事件（`apply_input` / `input`）只认 TextField，且 on_change 失败要整次回滚。

///|
/// 值里的分隔符转义：`~`→`~0`、`;`→`~1`、`,`→`~2`、`:`→`~3`、`=`→`~4`。
/// 不用百分号编码的原因见规格卡 §5：状态串会整条进 URL，`%3B` 会被 URL 解码回 `;` 再被拆开。
fn esc_val(s : String) -> String {
  let mut out = ""
  for c in s.iter() {
    if c == '~' {
      out = out + "~0"
    } else if c == ';' {
      out = out + "~1"
    } else if c == ',' {
      out = out + "~2"
    } else if c == ':' {
      out = out + "~3"
    } else if c == '=' {
      out = out + "~4"
    } else {
      out = out + c.to_string()
    }
  }
  out
}

///|
/// 反向解码。按码点遍历而不是按码元切片——逐码元复制会把代理对切成孤立的一半。
/// 不认识的 `~X` 与结尾孤立 `~` 原样保留：脏输入既不炸也不吞字。
fn unesc_val(s : String) -> String {
  let mut out = ""
  let mut pend = false
  for c in s.iter() {
    if pend {
      if c == '0' {
        out = out + "~"
      } else if c == '1' {
        out = out + ";"
      } else if c == '2' {
        out = out + ","
      } else if c == '3' {
        out = out + ":"
      } else if c == '4' {
        out = out + "="
      } else {
        out = out + "~" + c.to_string()
      }
      pend = false
    } else if c == '~' {
      pend = true
    } else {
      out = out + c.to_string()
    }
  }
  if pend {
    out = out + "~"
  }
  out
}

///|
/// 扩展字素簇的常用子集（M2-BB，借 CUI 文本硬化）：
/// Extend/组合附加符、变体选择符、肤色修饰、键帽组合符、ZWJ 序列、区域指示符对、CRLF。
/// 不是完整 UAX #29（没有完整 Unicode 属性表）：覆盖 emoji 组合与常见组合音标；
/// 覆盖不到的码点仍按「每码点一簇」保守处理。
fn is_grapheme_extend(cp : Int) -> Bool {
  (cp >= 0x0300 && cp <= 0x036F) ||
  (cp >= 0x0483 && cp <= 0x0489) ||
  (cp >= 0x0591 && cp <= 0x05BD) || cp == 0x05BF ||
  (cp >= 0x05C1 && cp <= 0x05C2) || (cp >= 0x05C4 && cp <= 0x05C5) || cp == 0x05C7 ||
  (cp >= 0x0610 && cp <= 0x061A) || (cp >= 0x064B && cp <= 0x065F) || cp == 0x0670 ||
  (cp >= 0x06D6 && cp <= 0x06DC) || (cp >= 0x06DF && cp <= 0x06E4) ||
  (cp >= 0x06E7 && cp <= 0x06E8) || (cp >= 0x06EA && cp <= 0x06ED) ||
  (cp >= 0x1AB0 && cp <= 0x1AFF) || (cp >= 0x1DC0 && cp <= 0x1DFF) ||
  (cp >= 0x20D0 && cp <= 0x20FF) || (cp >= 0xFE20 && cp <= 0xFE2F) ||
  (cp >= 0xFE00 && cp <= 0xFE0F) || (cp >= 0xE0100 && cp <= 0xE01EF) ||
  (cp >= 0x1F3FB && cp <= 0x1F3FF)
}

///|
fn is_regional_indicator(cp : Int) -> Bool {
  cp >= 0x1F1E6 && cp <= 0x1F1FF
}

///|
/// 把字符串按扩展字素簇切成数组。零宽连接符（U+200D）与它后面的码点并入当前簇
/// （覆盖 emoji ZWJ 序列）；连续的 Regional Indicator 两个一组（国旗）；CRLF 算一簇。
pub fn grapheme_clusters(s : String) -> Array[String] {
  let cs : Array[Char] = []
  for c in s.iter() {
    cs.push(c)
  }
  let out : Array[String] = []
  let n = cs.length()
  let mut i = 0
  while i < n {
    let mut j = i + 1
    if cs[i].to_int() == 13 && j < n && cs[j].to_int() == 10 {
      j = j + 1
    } else {
      let mut ri = if is_regional_indicator(cs[i].to_int()) { 1 } else { 0 }
      let mut after_zwj = false
      let mut go = true
      while j < n && go {
        let cp = cs[j].to_int()
        if after_zwj {
          j = j + 1
          after_zwj = false
          ri = if is_regional_indicator(cp) { 1 } else { 0 }
        } else if cp == 0x200D {
          j = j + 1
          after_zwj = true
        } else if is_grapheme_extend(cp) {
          j = j + 1
        } else if is_regional_indicator(cp) && ri == 1 {
          j = j + 1
          ri = 2
        } else {
          go = false
        }
      }
    }
    let mut seg = ""
    for k in i..<j {
      seg = seg + cs[k].to_string()
    }
    out.push(seg)
    i = j
  }
  out
}

///|
/// 长度上限：按**扩展字素簇**截（M2-BB，取代 M2-C 的「按码点」：码点会把
/// `e + U+0301`、国旗、肤色修饰、ZWJ 家庭 emoji 拆成多个「字」；单码点簇与旧行为完全一致）。
/// max <= 0 表示不限（字段语义），超长才动。
pub fn trunc_chars(s : String, max : Int) -> String {
  if max <= 0 {
    return s
  }
  if s.char_length().to_int() <= max {
    return s
  }
  let clusters = grapheme_clusters(s)
  if clusters.length() <= max {
    return s
  }
  let mut out = ""
  for i in 0..<max {
    out = out + clusters[i]
  }
  out
}

///|
/// 值表查找：值表可能被脏输入塞进重复 id，取第一条（与 parse_state 的去重口径一致）。
fn lookup_val(values : Array[(String, String)], id : String) -> String? {
  for p in values {
    if p.0 == id {
      return Some(p.1)
    }
  }
  None
}

///|
/// 状态值表写入：空值等于「字段被清空」，整条删掉（与 encode 不写空值同一条口径）。
fn set_val(values : Array[(String, String)], id : String, v : String) -> Array[(String, String)] {
  let out : Array[(String, String)] = []
  for p in values {
    if p.0 != id {
      out.push(p)
    }
  }
  if v != "" {
    out.push((id, v))
  }
  out
}

///|
/// 替换一个字段值（字段值一律存**带引号**的原始形态，下游 str_field/int_field 才认）。
fn set_field(
  fields : Array[(String, String)],
  key : String,
  val : String,
) -> Array[(String, String)] {
  let out : Array[(String, String)] = []
  let mut hit = false
  for p in fields {
    if p.0 == key {
      out.push((key, "\"" + val + "\""))
      hit = true
    } else {
      out.push(p)
    }
  }
  if !hit {
    out.push((key, "\"" + val + "\""))
  }
  out
}

///|
fn lookup_drag(drags : Array[(String, Int)], id : String) -> Int? {
  for d in drags {
    if d.0 == id {
      return Some(d.1)
    }
  }
  None
}

///|
/// 状态注入：TextField 的 value 换状态值；带 `text_from` 的节点把文本换成被绑字段的当前值。
///
/// 绑定口径分两种，别混：
/// - 绑到一个**存在的 TextField**、但那个字段现在没值 → 空串（绑定就是「显示那个字段现在是什么」）；
/// - 绑到一个**不存在的 id**（写错了/字段没挂上）→ 保留声明文本，让错误看得见，而不是静默变空。
///
/// 没绑的节点原样返回——**这是「输入通常不重排」的实现基础**。
pub fn with_values(nodes : Array[Node], values : Array[(String, String)]) -> Array[Node] {
  let out : Array[Node] = []
  for n in nodes {
    let mut fields = n.fields
    // M2-P：Slider 也吃 state 的 `value` 段——它的值是数字字符串，`set_field` 直接设即可
    // （闸门管的是源码，state 注入不过闸门）。没有这一支，`frac` 就只能来自声明，
    // 拖动段落地时得再改一次；有了它，拖动只需要往 `value` 段里写数。
    if n.kind == "TextField" || n.kind == "Slider" {
      match lookup_val(values, n.id) {
        Some(v) => fields = set_field(fields, "value", v)
        None => ()
      }
    } else {
      let from = str_field(n.fields, "text_from")
      if from != "" {
        let mut is_field = false
        for m in nodes {
          if m.id == from && m.kind == "TextField" {
            is_field = true
          }
        }
        if is_field {
          let v = match lookup_val(values, from) {
            Some(x) => x
            None => ""
          }
          fields = set_field(fields, "text", v)
        }
      }
    }
    out.push({ kind: n.kind, id: n.id, parent: n.parent, fields })
  }
  out
}

///|
/// M2-Q：拖动注入。把「盒内千分比」翻成**刻度值**再写回节点 `value`，
/// 后续 `frac_of` 会重算出吸附后的比例——所以最终 `frac` 与输入比例允许不相等（E81）。
///
/// 三件事全在这里，因为只有这里同时握有「比例」和「组件的三个字段」：
/// 1. `min/max` 反解：`raw = lo + round(frac * span / 1000)`；
/// 2. `step` 吸附：`v = lo + round((raw - lo) / step) * step`；
/// 3. 钳位：`[lo, hi]`。
///
/// 退化区间（`hi <= lo`）给 `lo`，与 `frac_of` 同口径——不许把 0 宽的量程当满格。
/// 非 `Slider` 的条目**什么也不做**（但段仍留在状态里，库不替宿主删数据）。
///
/// **为什么是比例不是坐标**（E80）：坐标要几何才折得出值，而几何在布局之后、
/// 状态解析在布局之前。宿主手里有盒表，算比例是纯几何；比例 → 值要 `min/max/step`，
/// 那是组件语义。边界就切在这里——几何归宿主，语义归库（ADR-008 同一条线）。
pub fn with_drag(nodes : Array[Node], drags : Array[(String, Int)]) -> Array[Node] {
  if drags.length() == 0 {
    return nodes
  }
  let out : Array[Node] = []
  for n in nodes {
    let mut fields = n.fields
    if n.kind == "Slider" {
      match lookup_drag(drags, n.id) {
        Some(frac) => {
          let lo = int_field(n.fields, "min", 0)
          let hi = int_field(n.fields, "max", 100)
          let step = int_field(n.fields, "step", 1)
          let v = if hi <= lo {
            lo
          } else {
            let span = hi - lo
            let raw = lo + (frac * span + 500) / 1000
            let off = raw - lo
            let snapped = if step <= 1 { off } else { ((off + step / 2) / step) * step }
            let cand = lo + snapped
            // 只钳上界：`cand < lo` 不可能发生（`off >= 0`、`snapped >= 0`、`step >= 1`），
            // 写一个永不执行的分支等于留一块没人能证明对的代码（与 `prog_of` 只钳上界同一条理由）。
            // 上界**会**被踩到：吸附是向上取整，`min:0 max:10 step:6` + frac 1000 时
            // raw=10 → snapped=12 → cand=12 > hi。
            if cand > hi {
              hi
            } else {
              cand
            }
          }
          fields = set_field(fields, "value", v.to_string())
        }
        None => ()
      }
    }
    out.push({ kind: n.kind, id: n.id, parent: n.parent, fields })
  }
  out
}

///|
/// 一次输入的结果。几何与状态一起回，宿主不必自己拼。
pub struct InputResult {
  handled : Bool
  target : String
  text : String
  state : String
  boxes : Array[Box]
}

///|
/// 输入事件：`text` 是「这次输入之后的整串」，不是增量——光标与 IME 归宿主管。
///
/// 失败面三条（都由用例钉住）：
/// 1. target 不是 TextField 或不存在 → handled=false，状态**字面不变**；
/// 2. on_change 动作失败 → 整次输入回滚（不允许「字进去了、钩子没跑」）；
/// 3. max_chars 超限 → 截断后生效（handled 仍为 true，回包给的是截断值）。
pub fn apply_input(
  nodes : Array[Node],
  st : UiState,
  target : String,
  text : String,
) -> (Bool, UiState) {
  let mut node : Node? = None
  for n in nodes {
    if n.id == target && n.kind == "TextField" {
      node = Some(n)
    }
  }
  match node {
    None => (false, st)
    Some(n) => {
      let max = int_field(n.fields, "max_chars", 0)
      let v = trunc_chars(text, max)
      let next_val = set_val(st.value, target, v)
      let draft : UiState = {
        hidden: st.hidden,
        selected: st.selected,
        scroll: st.scroll,
        value: next_val,
        checked: st.checked,
        disabled: st.disabled,
        unknown: st.unknown,
        drag: st.drag,
      }
      let hook = str_field(n.fields, "on_change")
      if hook == "" {
        (true, draft)
      } else {
        let (ok, after) = apply_action(nodes, hook, draft)
        if ok {
          (true, after)
        } else {
          (false, st)
        }
      }
    }
  }
}

///|
/// 输入入口：校验 → 注入 → 布局 → 钳滚动 → 标选中。几何与状态必然同源（同一次布局）。
pub fn input(nodes : Array[Node], state : String, target : String, text : String) -> InputResult {
  let st0 = parse_state(state)
  let visible = filter_hidden(nodes, st0.hidden)
  let (handled, raw) = apply_input(visible, st0, target, text)
  let st = if handled { raw } else { st0 }
  let base = layout_screen(with_drag(with_values(visible, st.value), st.drag))
  let next : UiState = {
    hidden: st.hidden,
    selected: st.selected,
    scroll: clamp_scroll(base, st.scroll),
    value: st.value,
    checked: st.checked,
    disabled: st.disabled,
    unknown: st.unknown,
        drag: st.drag,
  }
  let boxes = mark_press(nodes, mark_hover(nodes, mark_focus(nodes, mark_view(apply_scroll(base, next.scroll), next.selected, next.checked, next.disabled), parse_focus(encode_state(next))), parse_hover(encode_state(next))), parse_press(encode_state(next)))
  {
    handled,
    target,
    text,
    state: encode_state(next),
    boxes,
  }
}
