# -*- coding: utf-8 -*-
"""README M2-N 段里「Slider 拖动还没做」这句已过时（M2-Q 做掉了），按行改。"""
import io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, "probe", "lumen-moon", "README.md")
with io.open(p, encoding="utf-8") as f:
    lines = f.read().split("\n")

for i, s in enumerate(lines):
    if s.startswith("**这一族还没做**：`Slider` 拖动（`Slider.value` 的「收了没人读」已由 M2-P 做掉"):
        # 两行合并成一行：删掉拖动，保留 Button.loading 等
        nxt = lines[i + 1]
        assert "拖动本身" in nxt, nxt
        lines[i] = "**这一族还没做**：" + nxt.replace("拖动本身：`drag` 动词 + 连续 hit-test + `step` 吸附）· ", "")
        del lines[i + 1]
        print("patched at line", i + 1)
        break
else:
    print("not found")

with io.open(p, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines))
