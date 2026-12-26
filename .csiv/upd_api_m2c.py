#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-C：api.mbt 升 1.6.0、入口注入状态值、导出 lumen_input。"""
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "probe" / "lumen-moon" / "cmd" / "api" / "api.mbt"
s = p.read_text(encoding="utf-8")


def sub(a, b):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b, 1)


sub('const API_VERSION : String = "1.5.0"', 'const API_VERSION : String = "1.6.0"')

sub("""///   lumen_dispatch(source, state, x, y) -> {hit,id,kind,handler,action,handled,state,boxes:[...]}（M1-D）""",
    """///   lumen_dispatch(source, state, x, y) -> {hit,id,kind,handler,action,handled,state,boxes:[...]}（M1-D）
///   lumen_input(source, state, target, text) -> {handled,target,text,state,boxes:[...]}（M2-C）""")

sub("""  let boxes = @lib.apply_scroll(@lib.layout_screen(r.nodes), [])
  "{\\"version\\":\\"" + API_VERSION""",
    """  // M2-C：无状态调用也要注入一遍（空值表 = 用声明里的初始 value，text_from 显示空）
  let boxes = @lib.apply_scroll(@lib.layout_screen(@lib.with_values(r.nodes, [])), [])
  "{\\"version\\":\\"" + API_VERSION""")

sub("""pub fn lumen_layout(source : String) -> String {
  let nodes = @lib.mount_nodes(split_lines(source))
  let boxes = @lib.apply_scroll(@lib.layout_screen(nodes), [])
  @lib.layout_json(boxes)
}""",
    """pub fn lumen_layout(source : String) -> String {
  let nodes = @lib.mount_nodes(split_lines(source))
  let boxes = @lib.apply_scroll(@lib.layout_screen(@lib.with_values(nodes, [])), [])
  @lib.layout_json(boxes)
}""")

sub("""  // 命中必须和渲染看同一份几何：过 apply_scroll，否则半行没有 clip，会压住下面的兄弟盒。
  let boxes = @lib.apply_scroll(@lib.layout_screen(r.nodes), [])""",
    """  // 命中必须和渲染看同一份几何：过 apply_scroll，否则半行没有 clip，会压住下面的兄弟盒。
  let boxes = @lib.apply_scroll(@lib.layout_screen(@lib.with_values(r.nodes, [])), [])""")

sub("""/// 内置 8 屏语料原文，宿主页面不必重复抄用例。""",
    """/// 输入事件（M2-C）：`text` 是这次输入之后的整串，宿主负责光标与 IME。
/// 目标不是 TextField、或 on_change 失败时 handled=false 且 state 与入参逐字节相同。
pub fn lumen_input(source : String, state : String, target : String, text : String) -> String {
  let r = @lib.check_file(split_lines(source))
  let d = @lib.input(r.nodes, state, target, text)
  "{\\"handled\\":" + (if d.handled { "true" } else { "false" }) +
  ",\\"target\\":\\"" + jesc(d.target) + "\\",\\"text\\":\\"" + jesc(d.text) +
  "\\",\\"state\\":\\"" + jesc(d.state) + "\\",\\"boxes\\":" +
  @lib.layout_json(d.boxes) + "}"
}

/// 内置 11 屏语料原文，宿主页面不必重复抄用例。""")

p.write_text(s, encoding="utf-8", newline="\n")
print("patched api.mbt")
