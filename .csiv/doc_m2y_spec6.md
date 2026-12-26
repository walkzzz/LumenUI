## §6 回填（按实测，2026-12-26 · 提交前）

§5 的三处预判与实测不符，逐条更正（原文保留在上，本节为准）：

| §5 原写 | 实测 | 处置 |
| --- | --- | --- |
| 语料 `03_detail` 加 `elevation: 3`（「唯一一处语料变更」） | **不成立**：`03_detail` 没有 Card；塞一个 Card 进任何一屏都要新增盒并让既有盒下移 | **语料零改动**（11 屏仍 97 盒）。真样本改由 `check_paint` 自建屏给（P56–P62，同 P52 范式） |
| 用例约 **266 + 89** | **267 + 84** | 多 1 条（A153）、cmd/api 少 5 条（A150–A152 三条 + 复用既有 helper） |
| 两处必撞红（28f + 契约键序列） | 28f 如期撞红（改三张白名单）；**契约键序列没有红**——`shapeOk`/`fieldBefore`/`lastField` 全部跟随契约模板，加字段只改契约即自动跟随（M2-X 那次改造的回报） | — |

### §6.1 实际改动清单

| 文件 | 改动 | 行数 |
| --- | --- | --- |
| `probe/lumen-moon/layout.mbt` | `Box`+`elev`（带哨兵理由注释）、`radius_of` 扩 Card、`elev_of`、emit、JSON、3 处复制、Close `elev:-1` | +36 |
| `probe/lumen-moon/scroll.mbt` | 2 处复制点 | +2 |
| `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION` 1.27.0 | +3 |
| `probe/lumen-moon/m2y_wbtest.mbt` | **新**，A142–A149 + A153 | 145 |
| `probe/lumen-moon/cmd/api/m2y_wbtest.mbt` | **新**，A150–A152 | 61 |
| `assets/render/lumen_canvas.js` | `case 'Card'` 重写（radius + elev + save/restore） | +20 |
| `tools/paint_layout.py` | `ImageFilter` import、`card_radius`、`card_shadow`、Card 分支、`paint_box` 顺序 | +57 |
| `schema/api-contract.json` | 1.27.0、29 字段、44 规则、第 42 条措辞收窄 | +6 / −1 |
| `tools/check_api.mjs` | 28f 重写 + 第 33 段 33a–33j | +169 / −8 |
| `tools/check_paint.py` | P56–P62 + `card_paint()` | +157 / −1 |
| `tools/check_tests.py` | 267 / 84 | +2 / −2 |
| `.gitignore` | `card_boxes_*` / `card_paint_*` | +2 |
| 11 份 `layout_*.json` | 重生成（每屏 +1 行字段） | 各 +1 |

### §6.2 撞红与纠错（6 处，全文见 `probe/lumen-moon/README.md` 的 `### M2-Y`）

1. 盒复制点实为 5 处（`layout.mbt` 3 + `scroll.mbt` 2），只 grep 了前者。
2. PowerShell 带 `` `r`n `` 的 `-replace` 对 LF 文件**静默失效** → 改 Python 幂等脚本。
3. 幂等脚本把 `layout.mbt` 插出重复的 `elev` 行。
4. `check_api` 33 段 `yBox` 的 `id` 参数缺默认值。
5. P62 峰值取样算进了标题墨。
6. P61 取样离边缘 18px，判不出方向。

### §6.3 变异（`mut_m2y.py`，10/10 CAUGHT，首轮 6/10）

首轮 4 条 MISS 的真因与处置：

| # | 真因 | 处置 |
| --- | --- | --- |
| MUT-3 | 语料没 Card + 闸门拦住非 Card 写 `elevation` → 用例测不到 | 补 A153（绕过闸门直喂 `Node`） |
| MUT-6 | P61 取样离边缘 18px → 只剩「有没有阴影」 | 改到贴身 6px（10.85 vs 1.18） |
| MUT-7 | **等价变异**：阴影被盒的不透明填充盖掉，不可观测 | 换成「阴影画在盒之后」（E90） |
| MUT-10 | P57 积分同时被 blur 驱动 | 补 P62 峰值不透明度 |

另：MUT-5 逼出 33g 从单点改**成对** `elev=12/4`。

### §6.4 门禁数字（实测）

```
moon test                     267 / 267（默认包集 270 全绿）
moon test -p cmd/api           84 / 84
check_api                     214 项 / 33 段 · RESULT OK
check_paint                    62 项 · 红 0
check_pages                    pages=3 errors=0
check_ledger                   103 条 / 98 闭 · RESULT OK
gate.py                        8 道全绿
11 屏盒合计                     97（29 字段）
覆盖率 merged                   1286/1416 = 0.9082（新增 5 行可测代码全被覆盖）
变更覆盖率 c                    1.0（6/6 measurable，0 uncovered）
审计                            BLIND 11 / VISION 54 / SKIP 10
度量                            H=0.3445 healthy（p=1.0 c=1.0 e=0.0127 d=4.91 τ=0.2848）
变异                            10 / 10 CAUGHT
```

### §6.5 与规格卡的偏差（全表）

| 项 | 规格卡 | 实现 | 原因 |
| --- | --- | --- | --- |
| 语料变更 | `03_detail` 加 `elevation: 3` | 零变更 | 塞 Card 会动既有盒（E86） |
| 用例数 | 266 + 89 | 267 + 84 | A153 新增；cmd/api 侧 3 条够用 |
| 判据 P 编号 | P56–P60（5 条） | **P56–P62（7 条）** | 变异首轮逼出 P61（方向性）、P62（峰值） |
| 33 段条数 | 33a–33j（10 条） | 33a–33j（10 条） | 与预期一致 |
| E95 写入位置 | `docs/准出判据.md` | 同（+54 行） | — |
| 设计概要小节 | §13V（或 §13W） | **§13V**（+163 行，9 小节） | — |
