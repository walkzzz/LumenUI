"""M2-J 契约升版：1.11.0 → 1.12.0（形状 + 行为都变了）。"""
import json
import io

P = r"D:\forMoonbit365\LumenUI\schema\api-contract.json"
d = json.load(io.open(P, encoding="utf-8"))
assert d["apiVersion"] == "1.11.0", d["apiVersion"]

d["apiVersion"] = "1.12.0"

boxes = d["renderShape"]["boxes"]
assert boxes.endswith(",tone}>"), boxes
d["renderShape"]["boxes"] = boxes[: -len(",tone}>")] + ",tone,en}>" + (
    "。`en` = 能不能点：只有 Button 读 `enabled`（写 false → false，不写或 true → true），"
    "非 Button 恒 true——**`en == true` 不代表这个组件支持禁用**，宿主/绘制层要先看 kind"
)

# dispatchShape 在原顺序上加 blocked（放在 handled 之后，与实现一致）
old = d["dispatchShape"]
new = {}
for k, v in old.items():
    new[k] = v
    if k == "handled":
        new["blocked"] = (
            "bool 命中了、但被 `en == false` 的盒拦下：动作不执行、且**不冒泡给祖先**。"
            "此时 handler/action 均空串、state 与入参逐字节相同。"
            "`blocked=false` 且有 hit 表示「命中了但没人接这个点击」"
        )
d["dispatchShape"] = new

d["note"] = (
    "1.12.0 起：① `boxes` 多 `en`；② `dispatch` 多 `blocked`；"
    "③ `enabled: false` 的按钮会**吞掉点击**（不执行、不冒泡）——这三条都是宿主可观察的行为变化。"
    "宿主必须先用 lumen_version() 与 apiVersion 比对；不一致即拒绝使用产物，不许猜。"
    "改导出签名或 JSON 形状时必须同时改这里与 cmd/api 的 API_VERSION。"
)

io.open(P, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("apiVersion ->", d["apiVersion"])
print("dispatchShape ->", list(d["dispatchShape"].keys()))
print("boxes ->", d["renderShape"]["boxes"][:120])
