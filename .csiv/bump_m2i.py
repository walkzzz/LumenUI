"""M2-I 契约升版：1.10.0 → 1.11.0。

升版理由（可观察行为变了，不是形状变了）：同一段语料里写两个 `selected: true`，
`rejected` 从 0 变 1、盒表少一个、diags 多一条 `E-SELGROUP`。
宿主若按旧契约解释，会把「整行被拒」当成「布局丢了一个按钮」——所以必须升版。
"""
import json
import io

P = r"D:\forMoonbit365\LumenUI\schema\api-contract.json"
d = json.load(io.open(P, encoding="utf-8"))
assert d["apiVersion"] == "1.10.0", d["apiVersion"]
d["apiVersion"] = "1.11.0"

d["renderShape"]["rejected"] = (
    "int 未进盒表的行数。两类原因合计：① 语法/闸门（E0/E1a/E1b/E1c）；"
    "② 语义冲突（E-SELGROUP：同一 parent_id 下第二个 `selected: true`）。"
    "两类都是「整行不挂载」，宿主看到 rejected>0 就该去看 diags，不许猜哪一行被丢了"
)
d["renderShape"]["diags"] = (
    "array<{code,line,msg}> 码表：E0 行不可解析 / E1a 未知组件或未知字段 / "
    "E1b 字段值不合法 / E1c 引用不成立 / E2 已知但暂未实现（deferred） / "
    "E-SELGROUP 同父重复 selected（msg 会点名占位者 id 与父 id）"
)
d["note"] = (
    "1.11.0 起 `rejected` 包含语义冲突（E-SELGROUP），不只是语法错误；"
    "宿主（页面 / node 门禁）必须先用 lumen_version() 与 apiVersion 比对；"
    "不一致即拒绝使用产物，不许猜。改导出签名或 JSON 形状时必须同时改这里与 cmd/api 的 API_VERSION。"
)

io.open(P, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("apiVersion ->", d["apiVersion"])
