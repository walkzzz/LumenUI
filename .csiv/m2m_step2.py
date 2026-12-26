# -*- coding: utf-8 -*-
"""M2-M 实现第二部分：init_disabled + init_state 七字段。"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\event.mbt"
s = io.open(P, encoding="utf-8").read()


def rep(old, new, label):
    global s
    if old not in s:
        print("MISS", label)
        return
    s = s.replace(old, new, 1)
    print("OK  ", label)


rep(
    "///|\n"
    "/// M2-G：这一屏的**初态**。`render` 把它连同几何一起回给宿主，宿主照抄即可；\n"
    "/// 之后一律由 `hidden`/`selected`/`checked` 段接管，不再有第二处「初始」。\n"
    "pub fn init_state(nodes : Array[Node]) -> UiState {\n"
    "  {\n"
    "    hidden: init_hidden(nodes),\n"
    "    selected: init_selected(nodes),\n"
    "    scroll: [],\n"
    "    value: [],\n"
    "    checked: init_checked(nodes),\n"
    "    unknown: [],\n"
    "  }\n"
    "}",

    "///|\n"
    "/// M2-M：声明了 `enabled: false` 的组件折成初态 `disabled` 段。\n"
    "/// 只有 `Button` / `Checkbox` / `Switch` 有这个字段（schema 层已限），其余组件不看。\n"
    "///\n"
    "/// 与 `init_checked` 的分工：`init_checked` 决定「开着的」，这里决定「按不动的」。\n"
    "/// 两者都由 `mark_*` 在出盒表时**覆盖**声明，声明从此只是初值。\n"
    "pub fn init_disabled(nodes : Array[Node]) -> Array[String] {\n"
    "  let out : Array[String] = []\n"
    "  for n in nodes {\n"
    "    let mut off = false\n"
    "    if n.kind == \"Button\" || n.kind == \"Checkbox\" || n.kind == \"Switch\" {\n"
    "      // `enabled` 写 false 才算禁用；不写或写 true 都是可用（与 Box.en 的口径一致）\n"
    "      off = !bool_field(n.fields, \"enabled\", true)\n"
    "    }\n"
    "    if off {\n"
    "      out.push(n.id)\n"
    "    }\n"
    "  }\n"
    "  out\n"
    "}\n"
    "\n"
    "///|\n"
    "/// M2-G：这一屏的**初态**。`render` 把它连同几何一起回给宿主，宿主照抄即可；\n"
    "/// 之后一律由 `hidden`/`selected`/`checked`/`disabled` 段接管，不再有第二处「初始」。\n"
    "pub fn init_state(nodes : Array[Node]) -> UiState {\n"
    "  {\n"
    "    hidden: init_hidden(nodes),\n"
    "    selected: init_selected(nodes),\n"
    "    scroll: [],\n"
    "    value: [],\n"
    "    checked: init_checked(nodes),\n"
    "    disabled: init_disabled(nodes),\n"
    "    unknown: [],\n"
    "  }\n"
    "}",

    "init_disabled + init_state",
)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
