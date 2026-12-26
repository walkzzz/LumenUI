# -*- coding: utf-8 -*-
"""M2-R step2：版本 1.20.0 + 契约（boxes 模板加 sub/tr、dispatchRules 加一条）。"""
import io, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PM = os.path.join(ROOT, "probe", "lumen-moon")


def sub1(s, old, new, why):
    n = s.count(old)
    assert n == 1, "%s: 期望 1 处，实际 %d" % (why, n)
    return s.replace(old, new)


# ---------- 1) API_VERSION ----------
p = os.path.join(PM, "cmd", "api", "api.mbt")
s = io.open(p, encoding="utf-8").read()
s = sub1(s, 'const API_VERSION : String = "1.19.0"', 'const API_VERSION : String = "1.20.0"', "API_VERSION")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# 老版本断言的用例（读契约的那两处会自动跟随，这里改的是硬写的地方）
for name in ("m2k_wbtest.mbt", "m2l_wbtest.mbt"):
    p = os.path.join(PM, "cmd", "api", name)
    s = io.open(p, encoding="utf-8").read()
    n = s.count('"1.19.0"')
    if n:
        s = s.replace('"1.19.0"', '"1.20.0"')
        io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print(name, "bumped", n)

# ---------- 2) 契约 ----------
p = os.path.join(ROOT, "schema", "api-contract.json")
c = json.load(io.open(p, encoding="utf-8"))
c["apiVersion"] = "1.20.0"

old_tmpl = "array<{id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec,tone,en,on,prog,frac}>"
new_tmpl = "array<{id,kind,parent,x,y,w,h,depth,label,sub,tr,src,size,sel,vis,clip,ph,sec,tone,en,on,prog,frac}>"
boxes = c["renderShape"]["boxes"]
assert boxes.startswith(old_tmpl), boxes[:80]
c["renderShape"]["boxes"] = boxes.replace(old_tmpl, new_tmpl, 1).replace(
    "`frac` 两端先钳死再折算",
    "`sub` / `tr` 是 `ListTile` 的副行与尾随（其余组件恒空串）：它们只来自声明、不进状态串，"
    "`tr` 只影响绘制、不改几何；`sub` **非空**时该盒高度 64（否则 48）——高度由布局核决定，"
    "绘制层只许跟随（E85）。尾随的右锚点按 `len*12` 的整数估算，两侧必须同式（E79）。"
    "`frac` 两端先钳死再折算",
    1,
)
c["dispatchRules"].append(
    "`ListTile` 的 `subtitle`/`trailing` 只进盒表的 `sub`/`tr`、不进状态串：副行让高度从 48 变 64"
    "（布局核决定，绘制层跟随，E85），尾随只改绘制、不改几何。副行与尾随都不吃 tone/en/on——"
    "它们是「同一行的次级文字」，不是独立状态。空串 ≡ 不写。"
)
io.open(p, "w", encoding="utf-8", newline="\n").write(
    json.dumps(c, ensure_ascii=False, indent=1) + "\n"
)
print("contract ok: dispatchRules", len(c["dispatchRules"]))
