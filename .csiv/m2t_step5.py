# -*- coding: utf-8 -*-
"""M2-T 契约更新：apiVersion 1.22.0、boxes 模板插 fit/radius、dispatchRules 36→37。

按 JSON 结构改（不手拼字符串），写回保持 2 空格缩进与 ensure_ascii=False——
契约里全是中文，转义成 \\u 会让人没法读 diff。
"""
import io
import json

P = "schema/api-contract.json"
d = json.load(io.open(P, encoding="utf-8"))

assert d["apiVersion"] == "1.21.0", d["apiVersion"]
d["apiVersion"] = "1.22.0"

tpl = d["renderShape"]["boxes"]
assert "src,size,wt,ink" in tpl
d["renderShape"]["boxes"] = tpl.replace("src,size,wt,ink", "src,fit,radius,size,wt,ink")

rules = d["dispatchRules"]
assert len(rules) == 36, len(rules)
rules.append(
    "`Image` 的 `fit` / `radius` 折成盒字段 `fit` / `radius`：`fit` 是库侧规范化的小写值 "
    "`cover|contain|fill`，**空串 = 没写**（缺省表现是铺满）；`radius` 是 0..128 的像素值，"
    "**`-1` 必须是没写的哨兵**——`0` 是合法的「直角」，拿 0 当哨兵会让「没写」与「要直角」不可区分（E89）。"
    "两者都**不改几何**（布局核不读它们），圆角钳到 `min(w,h)/2` 是绘制层的边界纠正、盒里保留声明值。"
    "绘制只有两档可见差异：`contain` 缩进框内居中，`cover`/`fill` 铺满——纯色占位块没有内容与宽高比，"
    "`cover` 与 `fill` 画出来逐像素相同，**不承诺可区分**（盒子层面可区分）"
)

io.open(P, "w", encoding="utf-8", newline="\n").write(
    json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("apiVersion", d["apiVersion"], "dispatchRules", len(rules))
print("boxes 模板片段:", "src,fit,radius,size" in d["renderShape"]["boxes"])
