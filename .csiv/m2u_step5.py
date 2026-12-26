# -*- coding: utf-8 -*-
"""M2-U step5：给第 29 段补 29k（主轴偏移基准 = 内容区，扣 padding）。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()
assert "29k" not in s
SEG = r'''// 29k 主轴偏移的基准是**内容区**（扣 padding 与 title 高），不是整个盒子。
//     这一条是 MUT-9 的靶子：`free = h - total`（整盒）而不是 `ch - total`（内容区）。
{
  const doc = [
    'Column { id: "root", width: Px(300), height: Px(300), padding: 20, align: Center }',
    'Image { id: "a", parent_id: "root", width: Px(60), height: Px(40), src: "p" }',
    'Image { id: "b", parent_id: "root", width: Px(60), height: Px(40), src: "p" }',
  ].join('\n');
  const a = s29Box(doc, 'a');
  // 内容区 y∈[20,280) 高 260；total=80 → free=180 → off=90 → a.y=20+90=110。
  // 若在整盒里算：free=220 → off=110 → a.y=130。两个值必须是可分辨的。
  a.y === 110
    ? ok(`29k 主轴偏移在内容区内算：a.y=${a.y}`)
    : bad(`29k 基准错：a.y=${a.y}（应 110；按整盒算会得 130）`);
}

'''
anchor = "// 29j 缺省不回归"
i = s.index(anchor)
s = s[:i] + SEG + s[i:]
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("已加 29k")
