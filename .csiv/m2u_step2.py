# -*- coding: utf-8 -*-
"""M2-U step2：把第 38 条 dispatchRule 改回字符串（与其余 37 条同型）。"""
import io
import json

P = r"D:\forMoonbit365\LumenUI\schema\api-contract.json"
d = json.load(io.open(P, encoding="utf-8"))
r = d["dispatchRules"]
assert isinstance(r[-1], dict), "最后一条已是字符串，无需处理"
o = r[-1]
r[-1] = (
    "38. `Row`/`Column` 的 `align` 是**九宫格**（TopLeft..BottomRight），**两个轴都生效**："
    "交叉轴决定每个子在交叉轴上靠哪（`Row` 看竖直、`Column` 看水平，早已落地）；"
    "主轴决定整排/整列一起靠哪（`Row` 看水平、`Column` 看竖直，M2-U 补齐）。"
    "主轴偏移：`total = Σ子尺寸 + spacing*(n-1)`（n=子数，n<=1 时不含 spacing）；"
    "`free = max(内容区尺寸 - total, 0)`（**先夹 0**：溢出时偏移恒 0，绝不产生负偏移）；"
    "`off = free * k / 2`（整数除法，k = 水平/竖直成分的 0/1/2）。"
    "偏移基准是**内容区**（已扣 padding 与 title 高），不是整个盒子。"
    "`align` 不写时 k=0，盒与 1.22.0 逐字节相同。"
    "`align` 只存在于 Row/Column；Card/Dialog 虽有 `title` 但没有 `align`，"
    "所以「带 title 的容器主轴偏移」在协议里不可达（用例 A105 因此改测 padding）。"
)
io.open(P, "w", encoding="utf-8", newline="\n").write(
    json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("dispatchRules", len(r), "末条类型", type(r[-1]).__name__)
