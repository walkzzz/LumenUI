# -*- coding: utf-8 -*-
"""M2-L：把七处 mark_selected 调用换成 mark_view（多带 checked 参数）。"""
import io
import os

LM = r"D:\forMoonbit365\LumenUI\probe\lumen-moon"

PAIRS = [
    # 四参版本：形参名不同，逐个对齐
    ("mark_selected(apply_scroll(base, st.scroll), st.selected)",
     "mark_view(apply_scroll(base, st.scroll), st.selected, st.checked)"),
    ("mark_selected(apply_scroll(base2, next.scroll), next.selected)",
     "mark_view(apply_scroll(base2, next.scroll), next.selected, next.checked)"),
    ("mark_selected(apply_scroll(base, next.scroll), next.selected)",
     "mark_view(apply_scroll(base, next.scroll), next.selected, next.checked)"),
    ("mark_selected(apply_scroll(layout_screen(with_values(filter_hidden(nodes, st0.hidden), [])), []), st0.selected)",
     "mark_view(apply_scroll(layout_screen(with_values(filter_hidden(nodes, st0.hidden), [])), []), st0.selected, st0.checked)"),
    ("@lib.mark_selected(@lib.apply_scroll(@lib.layout_screen(@lib.with_values(@lib.filter_hidden(r.nodes, st0.hidden), [])), []), st0.selected)",
     "@lib.mark_view(@lib.apply_scroll(@lib.layout_screen(@lib.with_values(@lib.filter_hidden(r.nodes, st0.hidden), [])), []), st0.selected, st0.checked)"),
    ("@lib.mark_selected(@lib.apply_scroll(@lib.layout_screen(@lib.with_values(@lib.filter_hidden(nodes, st0.hidden), [])), []), st0.selected)",
     "@lib.mark_view(@lib.apply_scroll(@lib.layout_screen(@lib.with_values(@lib.filter_hidden(nodes, st0.hidden), [])), []), st0.selected, st0.checked)"),
]

FILES = ["event.mbt", "input.mbt", "render.mbt", "scroll.mbt", os.path.join("cmd", "main", "main.mbt"), os.path.join("cmd", "web", "main.mbt"),
         os.path.join("cmd", "api", "api.mbt")]

for f in FILES:
    p = os.path.join(LM, f)
    s = io.open(p, encoding="utf-8").read()
    n = 0
    for old, new in PAIRS:
        if old in s:
            s = s.replace(old, new)
            n += 1
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    left = s.count("mark_selected(")
    print(f"{f}: 替换 {n} 处，mark_selected( 剩 {left}")
