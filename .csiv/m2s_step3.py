# -*- coding: utf-8 -*-
"""M2-S 第 3 步：把第 27 段（Text.weight / color）插进 check_api.mjs，
并在契约里补一条对应规则。"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.path.join(ROOT, "tools", "check_api.mjs")
CTR = os.path.join(ROOT, "schema", "api-contract.json")
SEG = os.path.join(ROOT, ".csiv", "m2s_seg27.js")


def rd(p):
    return io.open(p, encoding="utf-8").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


# 1) 契约补规则（36 条）
d = json.loads(rd(CTR))
rule = (
    "`Text` 的 `weight` / `color` 折成盒字段 `wt` / `ink`：`wt=0` 表示没写（E86），"
    "`ink` 是库侧解析好的 `#rrggbb`（`Named(...)` 由库色表翻译，E87），"
    "绘制层只许用具体值、不许出现声明名"
)
if rule not in d["dispatchRules"]:
    d["dispatchRules"].append(rule)
wr(CTR, json.dumps(d, ensure_ascii=False, indent=2) + "\n")
print("dispatchRules =", len(d["dispatchRules"]))
print("apiVersion   =", d["apiVersion"])

# 2) 插段
s = rd(API)
anchor = "console.log(fail === 0 ? 'RESULT OK'"
assert s.count(anchor) == 1
seg = rd(SEG)
assert "第 27 段" not in s
wr(API, s.replace(anchor, seg + anchor))
print("check_api.mjs += 第 27 段（%d 行）" % seg.count("\n"))
