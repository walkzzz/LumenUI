# -*- coding: utf-8 -*-
"""M2-M 实现第一部分：event.mbt —— UiState 七字段、disabled 段、init_disabled、disable/enable 动词、on_change 执行。"""
import io
import re

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\event.mbt"
s = io.open(P, encoding="utf-8").read()
orig = s


def rep(old, new, label):
    global s
    if old not in s:
        print("MISS", label)
        return
    s = s.replace(old, new, 1)
    print("OK  ", label)


# 1) UiState 加 disabled（排在 checked 之后）
rep(
    "  checked : Array[String]\n"
    "  /// M2-L：不认识的段原样留着。",
    "  checked : Array[String]\n"
    "  /// M2-M：被禁用的组件（`Button`/`Checkbox`/`Switch` 的 id 集合）。**与 `hidden` 完全同构**：\n"
    "  /// 列出来的就是禁用的，空集合不写段。\n"
    "  /// 为什么必须进状态：`Box.en` 原来只读声明 `enabled`（`enabled_of`），于是「勾选同意 → 提交可用」\n"
    "  /// 这条链路在结构上无法表达——宿主改不了声明。这是 M2-G 修 `sel`、M2-L 修 `on` 之后同一个病第三次出现。\n"
    "  /// **危险的默认**：这一段缺失 = 没有任何人被禁用 = 全可用。宿主必须把 render 回的 state 递回来。\n"
    "  disabled : Array[String]\n"
    "  /// M2-L：不认识的段原样留着。",
    "UiState.disabled",
)

# 2) parse_state：加 local 与分支、返回七字段
rep(
    "  let checked : Array[String] = []\n  let unknown : Array[String] = []",
    "  let checked : Array[String] = []\n  let disabled : Array[String] = []\n  let unknown : Array[String] = []",
    "parse_state local",
)
rep(
    '          } else if key == "scroll" {',
    '          } else if key == "disabled" {\n'
    '            // M2-M：集合语义，与 hidden 一样——列出来的是禁用的。重复 id 只收一次。\n'
    '            for v in vals {\n'
    '              if !in_list(disabled, v) {\n'
    '                disabled.push(v)\n'
    '              }\n'
    '            }\n'
    '          } else if key == "scroll" {',
    "parse_state disabled 分支",
)
rep(
    "  { hidden, selected, scroll, value, checked, unknown }",
    "  { hidden, selected, scroll, value, checked, disabled, unknown }",
    "parse_state 返回七字段",
)

# 3) encode_state：disabled 段排在 checked 之后
rep(
    '  let mut sc = ""\n  let mut first = true\n  for e in st.scroll {',
    '  // M2-M：disabled 段与 hidden/selected/checked 同类（一组「处于某状态的 id」），\n'
    '  // 排在它们之后、scroll/value 之前。\n'
    '  if st.disabled.length() > 0 {\n'
    '    if s != "" {\n'
    '      s = s + ";"\n'
    '    }\n'
    '    s = s + "disabled=" + join_list(st.disabled)\n'
    '  }\n'
    '  let mut sc = ""\n  let mut first = true\n  for e in st.scroll {',
    "encode_state disabled 段",
)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("第一部分写入，变化:", s != orig)
