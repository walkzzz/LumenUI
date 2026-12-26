#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-C：layout.mbt 加 Box.ph、TextField 缺省尺寸、label 取 value/placeholder、JSON 输出 ph。"""
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "probe" / "lumen-moon" / "layout.mbt"
s = p.read_text(encoding="utf-8")


def sub(a, b):
    global s
    assert a in s, a[:60]
    s = s.replace(a, b, 1)


sub("""  /// M2-B 最近的滚动容器 id（空串 = 不裁）。绘制层按它裁，布局核不做像素级裁剪。
  clip : String
}""", """  /// M2-B 最近的滚动容器 id（空串 = 不裁）。绘制层按它裁，布局核不做像素级裁剪。
  clip : String
  /// M2-C：label 显示的是占位符而不是值（绘制层据此画灰字），只对 TextField 有意义。
  ph : Bool
}""")

# TextField 的 label：有值取值，无值取占位符
sub("""///|
/// 叶子默认宽度（无 width 字段时）""", """///|
/// TextField 的显示文本：有值显示值，无值显示占位符（此时盒 ph=true，绘制层画灰）。
/// 单独一支而不并进 label_of：`value` 在 Slider/ProgressBar 上是数字，混进去会把滑块的 label 改坏。
fn field_text(fields : Array[(String, String)]) -> (String, Bool) {
  let v = str_field(fields, "value")
  if v != "" {
    (v, false)
  } else {
    (str_field(fields, "placeholder"), true)
  }
}

///|
/// 叶子默认宽度（无 width 字段时）""")

sub("""    label: label_of(node.fields),""", """    label: if node.kind == "TextField" {
      let (t, _) = field_text(node.fields)
      t
    } else {
      label_of(node.fields)
    },
    ph: node.kind == "TextField" && field_text(node.fields).1,""")

sub("""  } else if kind == "Toast" {
    160
  } else {
    avail
  }
}""", """  } else if kind == "Toast" {
    160
  } else if kind == "TextField" {
    avail
  } else {
    avail
  }
}""")

sub("""  } else if kind == "Toast" {
    40
  } else {
    avail
  }
}""", """  } else if kind == "Toast" {
    40
  } else if kind == "TextField" {
    44
  } else {
    avail
  }
}""")

sub("""      ",\\"clip\\":\\"" +
      esc(b.clip) +
      "\\"}\"""", """      ",\\"clip\\":\\"" +
      esc(b.clip) +
      "\\",\\"ph\\":" +
      (if b.ph { "true" } else { "false" }) +
      "}\"""")

p.write_text(s, encoding="utf-8", newline="\n")
print("patched layout.mbt")
