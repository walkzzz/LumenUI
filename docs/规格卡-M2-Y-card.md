# 规格卡 M2-Y：`Card.radius` / `Card.elevation`（API 1.27.0）

> 立项依据：`audit_m2x.json`（1.26.0）BLIND 13 条，`Card.radius` 与 `Card.elevation` 相邻且同属
> 「一个组件的两块外观参数」，一段可收两个。
> 方法论：CSIV（controlled-sdd-tdd-cybernetics-engineering）。判据编号接 E94 → **E95**。

## §1 起点实测（`exp_m2y.cjs`，1.26.0）

| 写法 | `rejected` | Card 盒键数 | 盒内 `radius` | 盒表 |
| --- | --- | --- | --- | --- |
| 不写 | 0 | 28 | `-1` | 基准（3 盒） |
| `radius: 0` | 0 | 28 | `-1` | **与基准逐字节相同** |
| `radius: 24` | 0 | 28 | `-1` | 同上 |
| `radius: 64` | 0 | 28 | `-1` | 同上 |
| `elevation: 0` | 0 | 28 | `-1` | 同上 |
| `elevation: 12` | 0 | 28 | `-1` | 同上 |
| `elevation: 24` | 0 | 28 | `-1` | 同上 |

闸门完备（越界与非卡片都被拒）：

| 写法 | 诊断 |
| --- | --- |
| `radius: -1` / `65` / `1.5` | `E1b` + `E2` |
| `elevation: -1` / `25` / `heavy` | `E1b` + `E2` |
| `Text { radius: 8 }` | `E1a`（Text 无字段 radius） |

两侧源码审计：`canvas` 里 `elevation` **0** 次、`shadow` **0** 次；`paint_layout.py` 同样 0 / 0。
两个后端都**有** `Card` 分支，只是画的是写死的白底 + 1px 边框 + 8 圆角。

**结论**：**第十一例「闸门认、链路不认」**，一次收两个字段。

## §2 两个字段的形态不一样，这是本段的主要设计张力

| | `Card.radius` | `Card.elevation` |
| --- | --- | --- |
| 盒字段 | **复用既有的 `radius`**（Image 已在用，`-1` = 没写） | **必须新加**（盒里没有任何字段能表达它） |
| 语义 | 「这个盒的圆角半径」 | 「这个盒浮起多高」 |
| 是否动几何 | 否 | 否（阴影画在盒外，不参与布局） |
| 跨端可等值吗 | **可以**（画圆角矩形是确定性的） | **不可以**（canvas `shadowBlur` 与 Pillow 高斯模糊的核不同） |

所以一段里同时出现「零新增字段」与「必须加第 29 个字段」两种情形。
上一段（M2-X）刚论证过「不给盒加第 29 个字段 `act`」——**那条的理由是「纯冗余传播」**，
不是「第 29 个字段有害」。这里 `elevation` 在 `nodes` 上读不到绘制层要的东西（`dispatch`
不需要它，`drawKind` 需要它），所以必须进盒。E86 的反面依旧成立：先证明「不补就做不到」。

## §3 口径

### 3.1 `Card.radius` 复用 `radius`

- 不写 → 盒 `radius = -1`（与现在完全一致，E86 不破）。
- 写了 → 盒 `radius = 原值`（0..64）。
- 绘制层已有 `radius` 的处理（Image 那段），Card 分支改成读同一个值。
- **`-1` 的语义不变**：`-1` = 没写 = 用默认 8。

### 3.2 `Card.elevation` 新字段：序号、值域、缺省

- 盒第 **29** 字段，接在 `mask` 之后，名字 `elev`（4 字母，和 `frac`/`prog` 同风格）。
- 类型 `Int`，域 `0..24`；**缺省 `-1`**（= 没写 = 用默认 2）。
  为什么不用 0 当缺省：`elevation: 0` 是**有意义的显式值**（「我要它贴平」），
  与「没写」必须能分开——这是 E89（哨兵落在合法域之外）的正面用例，`-1` 落在 `0..24` 之外。
- `elev` 只在 `Card` 上有值，其余 kind 恒 `-1`（同 `mask` 只 Dialog 有的口径）。

### 3.3 阴影的绘制口径（这是本段的真难点）

`elevation` 是「高度」不是「像素」。两端必须各自把它翻译成**可比的**结果：

| | canvas | Pillow |
| --- | --- | --- |
| 手段 | `ctx.shadowColor/shadowBlur/shadowOffsetY` | 画一张黑色圆角图，高斯模糊后贴到盒下方 |
| 参数 | `blur = e * 0.9 * S`，`offsetY = e * 0.35 * S`，`alpha = min(0.30, 0.06 + e * 0.010)` | 同公式，`ImageFilter.GaussianBlur(e * 0.45 * S)` |
| 是否逐像素相同 | **否** | **否** |

**新判据 E95**：凡「两端的实现机理不同」的绘制属性（阴影、模糊、渐变），
准出判据**只许**判三件事，禁止判等值：

1. **存在性**：`elev > 0` 时盒下方外侧必须有「比底色暗」的像素；`elev == 0` 时必须一个都没有。
2. **单调性**：同一端内，`elev` 越大，阴影外侧的「暗度积分」越大（允许非严格）。
3. **边界性**：阴影不许溢进盒内部（盒内 `elev` 变了像素不变），也不许横向铺满整屏。

禁止项：`assert canvas_px == pillow_px`（这是给「同一算法的两个实现」用的，
不是给「两种不同机理」用的）；把某个具体像素值写进判据。

### 3.4 限制（成文进契约）

- 阴影**不参与命中**（命中矩形仍是盒的四坐标，与 `mask` 口径一致）。
- 阴影**不参与布局**（`sizeof` 不读 `elev`；盒子几何与不写时逐字节相同）。
- `elevation` 只在 `Card` 上生效，其余组件写了被 `E1a` 拒（已实测）。
- **不做**「多层阴影 / 内阴影 / 彩色阴影」——`elevation` 只是一个高度标量。

## §4 判据设计

### 4.1 用例（先红）

| 编号 | 断言 |
| --- | --- |
| A142 | `Card { radius: 24 }` → 盒 `radius == 24` |
| A143 | 不写 `radius` → 盒 `radius == -1`（E86：不动既有） |
| A144 | `Card { elevation: 12 }` → 盒 `elev == 12`；不写 → `elev == -1`；`elevation: 0` → `elev == 0`（三态可分） |
| A145 | 非 Card 写 `elevation` 被 `E1a` 拒（闸门不动，防「顺手放宽」） |
| A146 | `elev` 与 `radius` 都**不改几何**：四坐标与不写时逐项相同 |
| A147 | 语料 `03_detail` 的卡片：本段给它写 `elevation: 3` 后，盒 `elev == 3` 且其余盒逐字节不变 |
| A148 | `Card` 的 `radius` 与 `Image` 的 `radius` **互不干扰**：同屏各写各的值，各自盒里是各自的值 |
| A149 | `elev` 第 29 字段的**位置**：键序列 `…,mask,elev`（契约驱动，不钉总数） |

### 4.2 门禁

`check_api` 第 33 段（33a–33j）：

- 33a `radius: 24` 进盒
- 33b 不写 → `-1`（不改既有）
- 33c `elev` 三态（`-1` / `0` / `12`）
- 33d 非 Card 写 `elevation` 仍 `E1a`
- 33e 两侧都有 `Card` 的阴影实现（源码审计，弱）
- 33f **行为**：把 `drawBox` 拎出来喂假 ctx，`elev > 0` 时必须出现 `shadowBlur`/`shadowColor` 赋值，`elev == 0` 时一次都没有
- 33g `elev` 不改几何（与 A146 同源，但走 JSON）
- 33h 契约含 E95 与三条限制
- 33i 语料 `03_detail` 的 `elev`
- 33j `28f` 的语义更新：`radius` 允许出现在 `Image` 与 `Card` 上（**这条是本段必须改的老判据**，见 §4.5）

`check_paint`（P56–P60）：

- P56 `elevation: 0` 卡片下方外侧**没有**暗像素（基准）
- P57 `elevation: 12` 同位置**有**暗像素（存在性）
- P58 `elevation: 24` 的暗度积分 > `elevation: 12`（单调性）
- P59 `elevation: 12` 的**盒内**像素与 `elevation: 0` 逐点相同（边界性）
- P60 `radius: 24` 的角上留白、`radius: 0` 的角上是填充（圆角真的生效）

P56–P59 用同一份声明、只翻 `elevation` 一个值（控制变量）。

### 4.3 变异（`mut_m2y.py`）

| # | 变异 | 应该红在哪 |
| --- | --- | --- |
| 1 | `radius` 不读声明（恒 -1） | A142 / 33a |
| 2 | `elev` 缺省填 0（哨兵塌陷） | A144 / 33c |
| 3 | `elev` 不校验 kind（所有 kind 都吃） | A145 |
| 4 | canvas 不设 `shadowBlur` | 33f |
| 5 | canvas 的 `blur` 写成常数（不读 `elev`） | P58（单调性） |
| 6 | Pillow 阴影偏移成 0（只模糊不偏移） | P57（存在性可能仍绿 → 看实测） |
| 7 | Pillow 阴影溢进盒内 | P59 |
| 8 | `elev` 参与 `sizeof`（几何被改） | A146 / 33g |
| 9 | `radius` 只在 Image 上读（Card 恒 -1） | P60 |
| 10 | 阴影 alpha 与 `elev` 无关（常数） | P58 |

### 4.4 新判据 E95

> **跨端机理不同时，判据只许判存在性、单调性、边界性，不许判等值。**

来自本段的实测约束：canvas 的 `shadowBlur` 是「真实阴影」，Pillow 侧是高斯模糊，
两者在边缘处的像素分布必然不同。若照 M2-J 的「两侧同表」思路去写
「逐像素相同」，这条判据**永远红**，于是它会被放宽到「看着差不多」——
那就等于没有判据。正确做法是把判据的**目标**从「一致」改成「同向」：

| 判据类型 | 适用 | 不适用 |
| --- | --- | --- |
| 逐像素等值 | 同一算法的两个实现（色板、圆角、进度条填充） | 不同机理（阴影、模糊、渐变） |
| 存在性 + 单调性 + 边界性 | 不同机理 | — |

**怎么算违反**：写 `assert img_canvas.getpixel(p) == img_pillow.getpixel(p)` 去判阴影；
把「阴影某点的具体 RGB」写进判据；用「肉眼看着差不多」代替单调性断言。

### 4.5 撞红预判（本段必须处理的两处）

1. **`check_api` 28f**：现在的语义是「非 Image 盒不许带 `radius`」。Card 合法带 `radius` 后
   这条立刻红。改法：语义更新为「`radius` 只许出现在 `Image` 与 `Card` 上」，
   并且**仍然**抓「Close/Button/Text 带 radius」（M2-X 的 MUT-6 就是靠它抓到的）。
2. **加第 29 个字段**：`m2k A23/A24`、`m2l A25`、`m2p A42/A43` 这类「钉盒尾巴」的用例
   在 M2-W 已经被改成 `box_field`/`fieldBefore`，理论上不再红；但
   `check_api` 的 `shapeOk` 依赖契约 `renderShape.boxes` 模板，**必须同时改契约**，
   否则形状判据会红在「键序列不符」而不是「值不对」。这条要在动手前先跑一次确认。

## §5 版本与影响面

| 项 | 1.26.0 | 1.27.0 |
| --- | --- | --- |
| `API_VERSION` | `"1.26.0"` | `"1.27.0"` |
| 盒字段 | 28 | **29**（`elev`） |
| `dispatchRules` | 42 | **44**（E95 + 阴影三条限制） |
| 11 屏盒合计 | 97 | **97**（不新增盒，只加字段） |
| 语料 `03_detail` | 卡片无阴影 | **`elevation: 3`**（唯一一处语料变更） |
| 用例 | 258 + 81 | 约 **266 + 89** |
| 审计 BLIND | 13 | **11**（两个字段一起转 VISION） |

**盒数不变而字段数 +1**：这是「补字段」的形态，所以 **E86 必须逐字节守住**——
既有 97 个盒的四坐标与其余 28 个字段一个都不能动。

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
