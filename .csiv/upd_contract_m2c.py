#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-C：api-contract 升 1.6.0（+lumen_input / ph / inputShape / 输入规则）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
p = ROOT / "schema" / "api-contract.json"
d = json.loads(p.read_text(encoding="utf-8"))

d["apiVersion"] = "1.6.0"
d["exports"] = [
    "lumen_version", "lumen_render", "lumen_layout", "lumen_check",
    "lumen_corpus", "lumen_hittest", "lumen_dispatch", "lumen_input",
]
d["renderShape"]["boxes"] = "array<{id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph}>"
d["dispatchShape"]["state"] = (
    "string 紧凑状态串 v4，如 hidden=panel_b;selected=tab_a;scroll=feed:68;value=mail:a~4b.c；"
    "无状态为空串。段序固定 hidden→selected→scroll→value"
)
d["dispatchRules"].append(
    "状态串 v4：+value 段（id:文本）。值内的 ~ ; , : = 依次转义成 ~0 ~1 ~2 ~3 ~4——"
    "不用百分号编码，因为状态串会整条进 URL，%3B 会被 URL 解码回 ; 再被拆段"
)
d["dispatchRules"].append(
    "值是状态不是声明：渲染前 with_values 把值注入 TextField 的 value 字段，布局核与绘制层看不到状态"
)
d["dispatchRules"].append(
    "文本输入不走 dispatch（它要坐标）：走 lumen_input(source,state,target,text)，text 是输入之后的整串，光标与 IME 归宿主"
)
d["dispatchRules"].append(
    "max_chars 按码点截断（MoonBit String 是 UTF-16，按码元截会把 emoji 切出半个代理对）；0 = 不限"
)
d["dispatchRules"].append(
    "text_from 绑定：绑到存在的 TextField 且该字段没值 → 空串；绑到不存在的 id → 保留声明文本（让错误看得见）"
)
d["inputShape"] = {
    "handled": "bool 目标存在且是 TextField、且 on_change（若有）执行成功才为 true",
    "target": "string 调用方给的字段 id，原样回显",
    "text": "string 调用方给的原文（未截断），便于宿主比对；截断后的值看 state",
    "state": "string 状态串 v4（含 value 段，已按 max_chars 截断）",
    "boxes": "array 注入值之后重排的几何（每个盒带 sel/vis/clip/ph）",
}
d["inputRules"] = [
    "text 是「这次输入之后的整串」，不是增量：库里不做「在位置 n 插一个字符」",
    "目标不是 TextField 或不存在 → handled=false 且 state 与入参逐字节相同（不吞已有值、不顺手改别的字段）",
    "on_change 动作失败 → 整次输入回滚（不允许「字进去了、钩子没跑」）",
    "所有 TextField 都可输入，on_change 不是可输入的前提；它只是输入生效后的额外动作",
    "输入不改几何，除非有节点用 text_from 绑定了该字段——回显会改文本宽度，必须重排",
]

p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"apiVersion": d["apiVersion"], "exports": len(d["exports"]),
                  "dispatchRules": len(d["dispatchRules"]), "inputRules": len(d["inputRules"])},
                 ensure_ascii=False))
