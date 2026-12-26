# -*- coding: utf-8 -*-
"""M2-N：契约升 1.16.0，盒表字段加 prog；API_VERSION 同步。"""
import io, json, re

C = r"D:\forMoonbit365\LumenUI\schema\api-contract.json"
d = json.load(io.open(C, encoding="utf-8"))

d["apiVersion"] = "1.16.0"
d["note"] = (
    "1.16.0（M2-N）：盒表多一个 `prog`——`ProgressBar` 的进度千分比（0..1000），"
    "接在盒 JSON 末尾（`on` 之后）。此前 `ProgressBar` 两侧绘制都写死 0.4，`value`/`total` "
    "收了没人读（实验：value=0/40/100 盒表逐字节相同）。口径：`total` 不写按 100；"
    "`total <= 0` 给 0（除零保护）；`(value*1000 + total/2)/total` 四舍五入后钳 [0,1000]；"
    "非 ProgressBar 恒 0（含 Slider——它可交互，值归 state 不归声明）。"
    "**这个整数就是真相**：两侧绘制只许 `w*prog/1000`，不许自己再算比例，否则各自舍入会让"
    "「盒表与像素同源」变成巧合。`prog` 不参与布局，不进状态串（它是声明值不是运行态）。"
)

# renderShape.boxes
rs = d["renderShape"]
old = rs["boxes"]
rs["boxes"] = old.rstrip("。") + "；末尾 `prog` 是 ProgressBar 的进度千分比（0..1000，其余恒 0）。"
if not rs["boxes"].endswith("。"):
    rs["boxes"] = rs["boxes"] + "。"

# 加两条规则（render 与 dispatch 各一，input 因为它也回盒）
d["dispatchRules"].append(
    "盒里的 `prog` 是 ProgressBar 的进度千分比（0..1000）：`total` 不写按 100、`total<=0` 给 0、"
    "`value>total` 钳 1000、其余组件恒 0；它是声明值，不进状态串，也不影响布局。"
)
d["inputRules"].append(
    "`input` 回的盒同样带 `prog`，且与同声明的 `render` 逐字节一致（输入不改进度）。"
)

io.open(C, "w", encoding="utf-8", newline="\n").write(
    json.dumps(d, ensure_ascii=False, indent=2) + "\n"
)
print("contract:", d["apiVersion"], "dispatchRules", len(d["dispatchRules"]), "inputRules", len(d["inputRules"]))

# API_VERSION
A = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\api.mbt"
s = io.open(A, encoding="utf-8").read()
assert 'const API_VERSION : String = "1.15.0"' in s
io.open(A, "w", encoding="utf-8", newline="\n").write(
    s.replace('const API_VERSION : String = "1.15.0"', 'const API_VERSION : String = "1.16.0"', 1)
)
print("API_VERSION = 1.16.0")
