# -*- coding: utf-8 -*-
"""M2-Q step1：UiState 加 drag 段（结构落地），并加 with_drag 语义函数。"""
import io, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "probe", "lumen-moon")

def rd(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()

def wr(p, s):
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)

def rep(s, old, new, tag):
    if old not in s:
        print("MISS", tag)
        sys.exit(1)
    if s.count(old) != 1:
        print("DUP", tag, s.count(old))
        sys.exit(1)
    return s.replace(old, new)

# ---------------- event.mbt ----------------
p = os.path.join(LIB, "event.mbt")
s = rd(p)

# 1 struct 字段：插在 disabled 之后（unknown 之前）
s = rep(s,
"""  /// M2-L：不认识的段原样留着。""",
"""  /// M2-Q：正在被拖的滑块（id → 盒内千分比 `[0,1000]`）。**瞬态**：
  /// 宿主 pointermove 时反复写同一段、只改数字；抬手时把这段删掉就是「拖动结束」——
  /// 不另设「dragend」事件，因为「段在不在」本身就够表达了。
  ///
  /// 它是 `value` 段的**上游**：存在时覆盖同 id 的 `value`。理由是精度——
  /// 手指的位置是千分比，刻度值要经过 `step` 吸附才是值；拿吸附后的值反推位置会丢手指信息。
  /// **危险面**：`drag` 与 `value` 可能不一致（宿主只改一个）。定死以 `drag` 为准，
  /// 且 `with_drag` 每次都会把结果写回节点 `value`，所以「不一致」不会漏到绘制层。
  drag : Array[(String, Int)]
  /// M2-L：不认识的段原样留着。""", "struct.drag")

# 2 parse_state：局部变量
s = rep(s,
"""  let unknown : Array[String] = []""",
"""  let drag : Array[(String, Int)] = []
  let unknown : Array[String] = []""", "parse.let")

# 3 parse_state：drag 分支（插在 scroll 分支后、unknown 分支前）
s = rep(s,
"""          } else {
            // M2-L：不认识的段留着，不替宿主删。""",
"""          } else if key == "drag" {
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
            // M2-L：不认识的段留着，不替宿主删。""", "parse.branch")

# 4 parse_state：返回
s = rep(s,
"  { hidden, selected, scroll, value, checked, disabled, unknown }",
"  { hidden, selected, scroll, value, checked, disabled, drag, unknown }", "parse.ret")

# 5 encode_state：drag 段（value 之后、unknown 之前）。0 不省——「拖到最左」是有意义的状态
s = rep(s,
"""  // M2-L：未知段接在最后，原样写回。""",
"""  // M2-Q：drag 段排在 value 之后。**与 scroll 不同，`0` 不省**——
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
  // M2-L：未知段接在最后，原样写回。""", "encode.drag")

# 6 has_drag helper：放在 has_val 旁边
s = rep(s,
"""///|
pub fn parse_state(state : String) -> UiState {""",
"""///|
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
pub fn parse_state(state : String) -> UiState {""", "has_drag")

# 7 dispatch 链：with_values 之后加 with_drag
s = s.replace(
    "let visible = with_values(filter_hidden(nodes, st0.hidden), st0.value)",
    "let visible = with_drag(with_values(filter_hidden(nodes, st0.hidden), st0.value), st0.drag)")
s = s.replace(
    "let base2 = layout_screen(with_values(filter_hidden(nodes, next_raw.hidden), next_raw.value))",
    "let base2 = layout_screen(with_drag(with_values(filter_hidden(nodes, next_raw.hidden), next_raw.value), next_raw.drag))")

wr(p, s)
print("event.mbt ok")

# ---------------- input.mbt ----------------
p = os.path.join(LIB, "input.mbt")
s = rd(p)

s = rep(s,
"""///|
/// 一次输入的结果。几何与状态一起回，宿主不必自己拼。""",
"""///|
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
            if cand > hi {
              hi
            } else if cand < lo {
              lo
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
/// 一次输入的结果。几何与状态一起回，宿主不必自己拼。""", "with_drag")

# lookup_drag helper（照 lookup_val）
s = rep(s,
"""///|
/// 状态注入：TextField 的 value 换状态值；""",
"""///|
fn lookup_drag(drags : Array[(String, Int)], id : String) -> Int? {
  for d in drags {
    if d.0 == id {
      return Some(d.1)
    }
  }
  None
}

///|
/// 状态注入：TextField 的 value 换状态值；""", "lookup_drag")

# input.mbt 内两处链与字面量
s = s.replace(
    "let base = layout_screen(with_values(visible, st.value))",
    "let base = layout_screen(with_drag(with_values(visible, st.value), st.drag))")

wr(p, s)
print("input.mbt ok")

# ---------------- 全局字面量补 drag 字段 ----------------
targets = []
for fn in os.listdir(LIB):
    if fn.endswith(".mbt"):
        targets.append(os.path.join(LIB, fn))
for sub in ("cmd/api", "cmd/web"):
    d = os.path.join(LIB, *sub.split("/"))
    for fn in os.listdir(d):
        if fn.endswith(".mbt"):
            targets.append(os.path.join(d, fn))

for p in targets:
    s = rd(p)
    o = s
    s = s.replace("unknown: st.unknown }", "unknown: st.unknown, drag: st.drag }")
    s = s.replace("unknown: st.unknown,\n", "unknown: st.unknown,\n        drag: st.drag,\n")
    s = s.replace("unknown: st0.unknown,", "unknown: st0.unknown,\n    drag: st0.drag,")
    s = s.replace("unknown: next_raw.unknown,", "unknown: next_raw.unknown,\n        drag: next_raw.drag,")
    s = s.replace("unknown: [] }", "unknown: [], drag: [] }")
    s = s.replace("unknown: [],", "unknown: [],\n    drag: [],")
    if s != o:
        wr(p, s)
        print("padded", os.path.relpath(p, LIB))
