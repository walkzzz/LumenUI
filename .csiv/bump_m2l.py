# -*- coding: utf-8 -*-
"""M2-L：契约升 1.14.0（checked 段 + 三个开关动词 + 自动翻转 + 未知段保留）。"""
import io
import json
import re

P = r"D:\forMoonbit365\LumenUI\schema\api-contract.json"
d = json.load(io.open(P, encoding="utf-8"))

d["apiVersion"] = "1.14.0"
d["note"] = (
    "1.14.0（M2-L）：状态串升 v5——加 `checked` 段（列出来的就是开着的，集合语义、不与 `selected` 共享互斥），"
    "并加**未知段保留**规则（宿主递进来库不认识的段，原样回写，库无权替宿主删段）。`boxes[].on` 从此由 state 决定："
    "`mark_checked` 覆盖声明侧 `on_of`，`on_of` 只服务 `init_checked`（把 `Checkbox.checked` / `Switch.on` 折成初态）。"
    "新增三个动词 `check:target` / `uncheck:target` / `togglecheck:target`（幂等；target 必须是 Checkbox/Switch，"
    "否则整步走不通）。新增**自动翻转**：点中 Checkbox/Switch 直接翻，不要求写 `on_tap`；顺序是 "
    "blocker(`en==false`) → toggle → on_tap。空 state 等于「一个都没勾」——与 M2-G 在 `sel` 上的结论同构，"
    "state 是唯一真相，宿主必须把 render 回的 state 递回。"
    "上一版 1.13.0（M2-K）：`boxes` 末位加 `on`，只做声明侧初态与首帧绘制，点一下不翻转。"
)

d["renderShape"]["state"] = (
    "string 这一帧使用的紧凑状态串 v5（段序 hidden→selected→checked→scroll→value，未知段接末尾）。"
    "首帧由声明折出：`visible:false` → hidden、`selected:true` → selected、`Checkbox.checked`/`Switch.on` → checked。"
    "宿主必须把它原样递回 lumen_dispatch，否则首次点击会把「初始不可见 / 初始选中 / 初始已开」全部重置"
)

d["dispatchShape"]["state"] = (
    "string 紧凑状态串 v5，如 hidden=panel_b;selected=tab_a;checked=agree;scroll=feed:68;value=mail:a~4b.c；"
    "无状态为空串。段序固定 hidden→selected→checked→scroll→value，**未知段原样接在末尾**"
)

d["dispatchShape"]["handled"] = (
    "bool 动作是否被真正执行。注意：点中 Checkbox/Switch 会**自动翻转**，即便没写 on_tap 也算 handled=true"
)

d["dispatchRules"] = [
    r.replace("键只有 hidden / selected / scroll", "键只有 hidden / selected / checked / scroll")
    if r.startswith("状态串 v3") else r
    for r in d["dispatchRules"]
]
d["dispatchRules"][2] = (
    "动词只认 hide/show/toggle/select/tselect/unselect/check/uncheck/togglecheck，形式 verb:target"
    "（unselect 无 target）；未知动词不执行且 handled=false。"
    "check/uncheck/togglecheck 的 target 必须是 Checkbox 或 Switch，否则整步走不通"
)
d["dispatchRules"][6] = (
    "选中只是视图属性：几何由布局核算，sel / on 由 mark_view（mark_selected + mark_checked）事后标，不参与排版。"
    "`on` 恒由 state 的 checked 段决定，声明侧 `checked`/`on` 只是初值"
)

NEW = [
    "状态串 v5：+checked 段（逗号分隔的 id 集合）。列出来的就是开着的；空集合不写段。"
    "checked 与 selected 是两件事：selected 同父互斥选一个，checked 可全开，两组互不影响",
    "自动翻转：点中 Checkbox 或 Switch 时，先过 blocker（en==false 就地吞掉），再翻转 checked 集合，最后才找 on_tap。"
    "没有 on_tap 时翻转本身就使 handled=true；有 on_tap 时动作照常执行，两者都做",
    "未知段保留：parse_state 认不出的段原样存进 unknown，encode_state 接在末尾原样回写。"
    "库不替宿主删段（宿主可能自己塞了业务状态）；代价是不报诊断，强诊断留给 dispatchShape.diags",
    "check/uncheck/togglecheck 幂等：check 已在集合里仍 handled=true 且 state 不变；uncheck 不在集合里仍 handled=true",
]
d["dispatchRules"].extend(NEW)

json.dump(d, io.open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
io.open(P, "a", encoding="utf-8").write("\n")
print("apiVersion =", d["apiVersion"], "| dispatchRules =", len(d["dispatchRules"]))
