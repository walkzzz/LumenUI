#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-C：给 UiState 加 value 段（parse/encode + 所有构造点）。"""
import io
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "probe" / "lumen-moon" / "event.mbt"
s = p.read_text(encoding="utf-8")

s = s.replace("""  scroll : Array[(String, Int)]
}""", """  scroll : Array[(String, Int)]
  /// M2-C：输入框的值（字段 id → 文本）。值不落在节点声明上，落在状态里——
  /// 渲染前由 with_values 注入，宿主可随时覆盖、可回放、可截图。
  value : Array[(String, String)]
}""")

s = s.replace("""  let scroll : Array[(String, Int)] = []
  for seg in state.split(";") {""", """  let scroll : Array[(String, Int)] = []
  let value : Array[(String, String)] = []
  for seg in state.split(";") {""")

s = s.replace("""          } else if key == "scroll" {""", """          } else if key == "value" {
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
          } else if key == "scroll" {""")

s = s.replace("""  { hidden, selected, scroll }
}""", """  { hidden, selected, scroll, value }
}""")

s = s.replace("""  if sc != "" {
    if s != "" {
      s = s + ";"
    }
    s = s + "scroll=" + sc
  }
  s
}""", """  if sc != "" {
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
}""")

s = s.replace("""  encode_state({ hidden, selected: [], scroll: [] })""",
              """  encode_state({ hidden, selected: [], scroll: [], value: [] })""")

pairs = [
    ("{ hidden: st.hidden, selected: kept, scroll: st.scroll }",
     "{ hidden: st.hidden, selected: kept, scroll: st.scroll, value: st.value }"),
    ("{ hidden: st.hidden, selected: [], scroll: st.scroll }",
     "{ hidden: st.hidden, selected: [], scroll: st.scroll, value: st.value }"),
    ("{ hidden: next, selected: st.selected, scroll: st.scroll }",
     "{ hidden: next, selected: st.selected, scroll: st.scroll, value: st.value }"),
    ("{ hidden: kept, selected: st.selected, scroll: st.scroll }",
     "{ hidden: kept, selected: st.selected, scroll: st.scroll, value: st.value }"),
    ("{ hidden: st.hidden, selected: st.selected, scroll: next }",
     "{ hidden: st.hidden, selected: st.selected, scroll: next, value: st.value }"),
    ("{ hidden: st0.hidden, selected: st0.selected, scroll: clamp_scroll(base, st0.scroll) }",
     "{ hidden: st0.hidden, selected: st0.selected, scroll: clamp_scroll(base, st0.scroll), value: st0.value }"),
    ("{ hidden: next_raw.hidden, selected: next_raw.selected, scroll: clamp_scroll(base2, next_raw.scroll) }",
     "{ hidden: next_raw.hidden, selected: next_raw.selected, scroll: clamp_scroll(base2, next_raw.scroll), value: next_raw.value }"),
]
for a, b in pairs:
    s = s.replace(a, b)

# 去重辅助
s = s.replace("""///|
/// 一份界面状态：现在只有「谁被隐藏」「谁被选中」。""", """///|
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
/// 一份界面状态：现在只有「谁被隐藏」「谁被选中」。""")

p.write_text(s, encoding="utf-8", newline="\n")
print("patched event.mbt")
