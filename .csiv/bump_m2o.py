# -*- coding: utf-8 -*-
"""M2-O 版本 bump：1.16.0 -> 1.17.0 + schema default + 契约文案。"""
import io
import json

ROOT = r"D:\forMoonbit365\LumenUI"

# ---------- 1. 代码侧版本字面量 ----------
for rel in [
    r"probe\lumen-moon\cmd\api\api.mbt",
    r"probe\lumen-moon\cmd\api\m2k_wbtest.mbt",
    r"probe\lumen-moon\cmd\api\m2l_wbtest.mbt",
    r"tools\check_api.mjs",
]:
    p = ROOT + "\\" + rel
    s = io.open(p, encoding="utf-8").read()
    n = s.count("1.16.0")
    s = s.replace("1.16.0", "1.17.0")
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print(f"{rel}: 替换 {n} 处")

# ---------- 2. 契约 ----------
C = ROOT + r"\schema\api-contract.json"
d = json.load(io.open(C, encoding="utf-8"))
d["apiVersion"] = "1.17.0"
d["note"] = (
    "1.17.0（M2-O）：盒里的 `tone` 从「只有 Button 有」扩到 `ProgressBar` / `Badge` 的 `tone4`。"
    "此前 `Badge`/`ProgressBar` 的 `tone` 字段闸门严格校验（`tone: Danger2` 整行拒）、"
    "五种写法盒表却**逐字节相同**、两侧颜色写死（Badge #ef4444、ProgressBar 主色）。"
    "口径：产物 `tone` 是**颜色角色**不是声明枚举（守 ADR-008），角色集 = variant4 ∪ tone4 = "
    "primary/secondary/ghost/neutral/warning/danger；Button 读 `variant`，ProgressBar/Badge 读 `tone`，"
    "其余组件空串。越域由闸门挡（`Button { tone: … }` → `E1a: Button 无字段 tone`），因此不写越域校验、不做大小写归一化。"
    "缺省必须与改动前像素一致：ProgressBar 缺省 primary、Badge 缺省 danger（= #ef4444），"
    "两个缺省同时写进 lumen-schema 的 `default`，由门禁断言「盒表缺省 == schema default」，"
    "否则 default 只是文档不是契约。`ProgressBar` 的**槽恒灰**（灰 = 未填充，不是「中性」），只有填充段吃 tone。"
    "`tone` 不进状态串、不影响布局。"
)
# boxes 描述里的 tone 段：追加角色集与来源
old_tail = "末尾 `prog` 是 ProgressBar 的进度千分比（0..1000，其余恒 0）。"
new_tail = (
    "`tone` = 颜色角色（绘制语汇，不是声明枚举）：`primary|secondary|ghost|neutral|warning|danger`；"
    "Button 由 `variant` 折出（primary/secondary/ghost/danger），ProgressBar 与 Badge 由 `tone` 折出"
    "（primary/neutral/warning/danger），其余组件为空串。缺省 = ProgressBar `primary`、Badge `danger`"
    "（与改 tone 之前的像素一致）。**同名的 `tone` 在两类组件上来源不同，宿主不要按 kind 之外的东西猜**；"
    "末尾 `prog` 是 ProgressBar 的进度千分比（0..1000，其余恒 0）。"
)
assert old_tail in d["renderShape"]["boxes"]
d["renderShape"]["boxes"] = d["renderShape"]["boxes"].replace(old_tail, new_tail)

d["dispatchRules"].append(
    "盒里的 `tone` 是颜色角色（primary/secondary/ghost/neutral/warning/danger 或空串）："
    "Button 读 `variant`、ProgressBar/Badge 读 `tone`、其余组件恒空串；越域写法由语法闸门整行拒（E1a），"
    "所以 `tone` 一定落在角色集内。它是声明值，不进状态串，也不影响布局。"
)
d["dispatchRules"].append(
    "`tone` 的缺省由 schema 的 `default` 定，不由绘制层定：ProgressBar 缺省 `Primary`（主色）、"
    "Badge 缺省 `Danger`（#ef4444，即引入 tone 之前的颜色）。这两条必须与盒表实测缺省一致，"
    "门禁会对不上就红——否则 default 只是文档。"
)
json.dump(d, io.open(C, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
print("契约 apiVersion=1.17.0，dispatchRules=", len(d["dispatchRules"]))

# ---------- 3. lumen-schema 的 default ----------
S = ROOT + r"\schema\lumen-schema.json"
sd = json.load(io.open(S, encoding="utf-8"))
want = {"ProgressBar": "Primary", "Badge": "Danger"}
for comp in sd["components"]:
    if comp["name"] in want:
        for f in comp["fields"]:
            if f["name"] == "tone":
                f["default"] = want[comp["name"]]
                print(f"{comp['name']}.tone default = {want[comp['name']]}")
json.dump(sd, io.open(S, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
print("lumen-schema 已写 default")
