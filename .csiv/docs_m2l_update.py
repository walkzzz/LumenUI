import io

p = r"D:\forMoonbit365\LumenUI\设计概要.md"
s = io.open(p, encoding="utf-8").read()
rep = [
    ("`apiVersion 1.13.0`", "`apiVersion 1.14.0`"),
    ("**`gate`（七道统一入口）**", "**`gate`（八道统一入口，第 0 道 `build_js`）**"),
    ("11 份规格卡 + 准出判据（E1–E62）", "12 份规格卡 + 准出判据（E1–E67）"),
    ("（含 `mut_m2k.py`、`exp_m2k3.mjs`、`checked.html`、`cov_m2k.sh`）",
     "（含 `mut_m2k.py`、`mut_m2l_sandbox.py`（隔离副本变异）、`exp_m2l.mjs`、`checked.html`、`cov_m2k.sh`）"),
    ("moon test                                        # 126/126",
     "moon test                                        # 140/140"),
    ("moon test -p walkzzz/lumen-moon/cmd/api          # 53/53（foreign_library 包必须显式 -p）",
     "moon test -p walkzzz/lumen-moon/cmd/api          # 57/57（foreign_library 包必须显式 -p）"),
    ("python tools/gate.py            # 七道全绿才算完（M2-H 统一入口，M2-J 加第 7 道 check_paint）",
     "python tools/gate.py            # 八道全绿才算完（M2-L 加第 0 道 build_js：先重建产物再验）"),
]
for a, b in rep:
    if a not in s:
        print("MISS:", a[:60])
    else:
        s = s.replace(a, b, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("done")
