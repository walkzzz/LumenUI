#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-D：把首屏真输入（01_login 迁 TextField）写进判据/概要/README。"""
from pathlib import Path

root = Path(__file__).resolve().parent.parent


def patch(rel, pairs, must=True):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    for a, b in pairs:
        if must:
            assert a in s, (rel, a[:60])
        s = s.replace(a, b, 1)
    p.write_text(s, encoding="utf-8", newline="\n")
    print("patched", rel)


# ---- 准出判据 ----
patch("docs/准出判据.md", [
    ("| P1 | 基准语料首过率 | **≥ 95%**（98 行最多 4 行失败） |",
     "| P1 | 基准语料首过率 | **≥ 95%**（101 行最多 4 行失败） |"),
    ("11/11 屏逐字段与 native 一致（含 vis/clip/ph）+ 97/98 逐行闸门 + E1c/E0 负例",
     "11/11 屏逐字段与 native 一致（含 vis/clip/ph）+ 100/101 逐行闸门 + E1c/E0 负例"),
])

p = root / "docs/准出判据.md"
s = p.read_text(encoding="utf-8")
s = s.rstrip("\n") + """

## 附：M2-D 增量判据（2026-12-26 追加，不改上面任何一条的阈值）

| 编号 | 判据 | 阈值 | 测法（已实测的按实际输出写） |
|---|---|---|---|
| E35 | 首屏输入可见且不震布局 | `node tools\\check_api.mjs` 输出 `PASS 首屏真输入框：phone/pwd 是 TextField（占位符 "手机号（11 位）"），回显为空` 与 `PASS 首屏输入可见：回显 20→132px，其余 7 盒几何未变` | `01_login` 的两个框 kind 必须是 `TextField`、初始 `ph=true`、回显空串；`lumen_input(…,'phone','13800138000')` 后 `state=value=phone:13800138000`、框与回显同步、其余 7 盒 `x/y/w/h` 逐个相等 |
| E36 | 首屏 `max_chars` 按码点生效 | `moon test -p walkzzz/lumen-moon/cmd/api` 内 A09 通过（12 位手机号 → 11 位；40 位密码 → 32 位） | 超限输入被截断且 `handled` 仍为 true；截断口径与 E32 相同（码点，不切代理对） |
| E37 | 首屏按钮可执行且幂等 | 同上输出 `PASS 首屏登录按钮：handled=true、10→9 盒、重复点仍是 9（幂等）` | 点 `submit` → `handled=true`、`state=hidden=hint`、盒表 10→9；再点一次状态与盒数都不变（不许「每点一次少一个」）。反向验证：动作串写回未知动词 `do_login` → `handled=false`、`rc=2` |
"""
p.write_text(s, encoding="utf-8", newline="\n")
print("appended E35-E37")

# ---- 设计概要 ----
patch("设计概要.md", [
    ("| **M2-C** | 「点得动」之后是「填得进」：状态串唯一空着的维度是值 |",
     "| **M2-C** | 「点得动」之后是「填得进」：状态串唯一空着的维度是值 |"),
])

p = root / "设计概要.md"
s = p.read_text(encoding="utf-8")
anchor = "| **M2-C** | 「点得动」之后是「填得进」"
i = s.index(anchor)
j = s.index("\n", s.index("\n", i) + 1)  # 该行结束
row = ("\n| **M2-D** | 受控输入只在「为验证而造的屏」里成立，真实首屏还挂着假输入框（D17 欠账） | "
       "`01_login` 的 `phone`/`pwd` 从 `ListTile` 换 `TextField`，加一行 `账号：<text_from phone>` 回显；"
       "`submit` 的 `on_tap` 换成可执行 `hide:hint`；**API 版本不动**（只改语料，宿主无需重协商） | "
       "11 屏 100 盒、101 行；首屏输入后回显 20→132px 且其余 7 盒几何不变；点登录 10→9 盒且幂等 | E35–E37 |")
s = s[:j] + row + s[j:]

# 缺陷账 D22
s = s.replace("### 8.1 五条最值钱的教训",
              "| D22 | 受控输入上线了，但真实首屏还是假的 | M2-C 只在 `11_form`（为验证新造的屏）上验了输入；`01_login` 的「手机号/密码」仍是 `ListTile` + `focus_phone` 假装的 | `01_login` 迁 `TextField` + 回显行；`submit` 换可执行动词；门禁加第 12 段（12a–12c）专门盯首屏。教训：**能力必须落到用户真会打开的屏上**，只在自造用例屏里成立不算交付 |\n\n### 8.1 五条最值钱的教训",
              1)

# 门禁矩阵数字
s = s.replace("| `moon test`（91）+ `moon test -p cmd/api`（38） |",
              "| `moon test`（96）+ `moon test -p cmd/api`（41） |", 1)
s = s.replace("| `node tools\\check_api.mjs` | 11 段：版本协商、11 屏逐字段一致（含 `vis`/`clip`/`ph`）、逐行闸门 97/98",
              "| `node tools\\check_api.mjs` | 12 段：版本协商、11 屏逐字段一致（含 `vis`/`clip`/`ph`）、逐行闸门 100/101", 1)
s = s.replace("、**受控输入 11a–11h** |",
              "、受控输入 11a–11h、**首屏真输入 12a–12c** |", 1)

# §14 复现数字
s = s.replace("moon test                                        # 91/91",
              "moon test                                        # 96/96", 1)
s = s.replace("moon test -p walkzzz/lumen-moon/cmd/api          # 38/38（foreign_library 包必须显式 -p）",
              "moon test -p walkzzz/lumen-moon/cmd/api          # 41/41（foreign_library 包必须显式 -p）", 1)

# §14 文件地图的组件/字段与屏规模
s = s.replace("`schema\\lumen-schema.json` | 字段契约唯一事实源（**21 组件 / 324 字段**",
              "`schema\\lumen-schema.json` | 字段契约唯一事实源（**21 组件 / 324 字段**", 1)

p.write_text(s, encoding="utf-8", newline="\n")
print("patched 设计概要")

# ---- README ----
p = root / "probe/lumen-moon/README.md"
s = p.read_text(encoding="utf-8")
s = s.replace("moon test                                        # 91/91",
              "moon test                                        # 96/96", 1)
s = s.replace("moon test -p walkzzz/lumen-moon/cmd/api          # 38/38",
              "moon test -p walkzzz/lumen-moon/cmd/api          # 41/41", 1)
s = s.replace("node tools\\check_api.mjs                         # 11 段 · 11 屏 97 盒 · RESULT OK",
              "node tools\\check_api.mjs                         # 12 段 · 11 屏 100 盒 · RESULT OK", 1)
s = s.rstrip("\n") + """

## M2-D 首屏真输入（API 版本不动）

```powershell
moon test                                        # 96/96
moon test -p walkzzz/lumen-moon/cmd/api          # 41/41
node tools\\check_api.mjs                         # 12 段 · 11 屏 100 盒 · RESULT OK
python tools\\check_tests.py                      # 96 / cmd-api 41
python tools\\check_pages.py                      # pages=3 errors=0
```

M2-C 把受控输入做出来了，但只有一个「为验证而造」的第 11 屏在用。`01_login` 的「手机号/密码」
仍然是 `ListTile` + `on_tap: focus_phone`（未知动词 → `handled=false`）——看着像输入框，点了一点反应都没有。
这一段就干一件事：把首屏换成真框。

- `phone` / `pwd` 改 `TextField`（`max_chars` 11 / 32），加一行 `Row { "账号：" + Text(text_from: phone) }` 回显。
- `submit` 的 `on_tap` 从 `do_login`（未知动词）换成 `hide:hint`：首屏点得动，状态可回读，**这不是登录实现**。
- **API 版本仍是 1.6.0**：没有新导出、新字段、新动词，宿主代码一行都不用改。改语料就升版本号，
  等于逼宿主做一次无意义的重协商。
- 语料 98 → 101 行，盒 97 → 100（`01_login` 7 → 10）。

```powershell
# 证据：首屏初始态 vs 输入后（脚本打一次字）
chrome --headless=new --window-size=760,940 --screenshot=assets\\render\\login_initial.png `
  "file:///D:/forMoonbit365/LumenUI/assets/render/play.html#01_login"
chrome --headless=new --window-size=760,940 --screenshot=assets\\render\\login_typed.png `
  "file:///D:/forMoonbit365/LumenUI/assets/render/play.html?type=phone:13800138000#01_login"
```

坑：`live.html` 是逐屏渐进绘制的，`--virtual-time-budget=6000` 有时只截到第一屏（28KB 那张），
要 15000–20000 才稳；判据是图里能看到 11 个 `figcaption`（或 stats 行写「屏数 11 · 盒合计 100」）。
"""
p.write_text(s, encoding="utf-8", newline="\n")
print("patched README")
