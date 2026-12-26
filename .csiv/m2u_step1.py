# -*- coding: utf-8 -*-
"""M2-U：版本 1.22.0 -> 1.23.0，契约加第 38 条 dispatchRule，盒仍 27 字段。"""
import io
import json
import re

ROOT = r"D:\forMoonbit365\LumenUI"

# 1) MoonBit 侧版本
p = ROOT + r"\probe\lumen-moon\cmd\api\api.mbt"
s = io.open(p, encoding="utf-8").read()
s2 = s.replace('"1.22.0"', '"1.23.0"')
io.open(p, "w", encoding="utf-8", newline="\n").write(s2)
print("api.mbt 版本改动", s != s2)

# 2) 两处硬写版本（旧用例）
for rel in [r"\probe\lumen-moon\cmd\api\m2k_wbtest.mbt", r"\probe\lumen-moon\cmd\api\m2l_wbtest.mbt"]:
    p = ROOT + rel
    s = io.open(p, encoding="utf-8").read()
    s2 = s.replace("1.22.0", "1.23.0")
    io.open(p, "w", encoding="utf-8", newline="\n").write(s2)
    print(rel, "改动", s != s2)

# 3) 契约
p = ROOT + r"\schema\api-contract.json"
d = json.load(io.open(p, encoding="utf-8"))
d["apiVersion"] = "1.23.0"
rules = d["dispatchRules"]
assert len(rules) == 37, len(rules)
rules.append({
    "id": 38,
    "kind": "Row/Column",
    "field": "align",
    "rule": "align 是九宫格枚举（TopLeft..BottomRight），两个轴都要生效：交叉轴决定每个子在交叉轴上靠哪（Row 看 cross_y、Column 看 cross_x，早已落地），主轴决定整排/整列一起靠哪（Row 看 cross_x、Column 看 cross_y，M2-U 补齐）。"
            "主轴偏移：total = Σ子尺寸 + spacing*(n-1)（n=子数，n<=1 时不含 spacing）；free = max(内容区尺寸 - total, 0)（先夹 0，溢出时偏移恒 0，绝不产生负偏移）；off = free * k / 2（整数除法，k = cross_x/​cross_y 的 0/1/2）。"
            "偏移基准是内容区（已扣 padding 与 title 高），不是整个盒子。align 不写时 k=0，盒与改前逐字节相同。"
            "align 只存在于 Row/Column；Card/Dialog 虽然有 title 但没有 align 字段，所以「带 title 的容器主轴偏移」在协议里不可达（A105 因此改测 padding）。",
})
io.open(p, "w", encoding="utf-8", newline="\n").write(
    json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("契约 apiVersion", d["apiVersion"], "dispatchRules", len(d["dispatchRules"]))
