---

### M2-Y `Card.radius` + `Card.elevation`（API 1.27.0）

**目标**：把 `Card` 的两块外观参数接到链路上——圆角读声明值，浮起高度真的画出阴影。

**起点实测（第十一例，`.csiv/exp_m2y.cjs`）**：七种写法（不写 / `radius` 0·24·64 /
`elevation` 0·12·24）与不写**盒表逐字节相同**；`Card` 盒 `radius` 恒 `-1`、
`elevation` 无字段承接；两侧源码 `elevation`/`shadow` 各 **0 次**。

**顺手测出的一件计划外的事**：`corpus()` 的 11 屏里**一个 `Card` 都没有**。
于是两侧的 `case 'Card'` 从 M0 起**没有被任何一条像素判据画过**——
`check_paint` 画的是自建长图，`canvas_live.png` 画的是语料，两处都没有 Card。
这意味着：只接盒字段，这两个字段能通过全部门禁而**屏幕上一个像素都不变**。

#### 口径

| | `Card.radius` | `Card.elevation` |
| --- | --- | --- |
| 盒字段 | 复用 `radius`（零新增） | 新增 `elev`（第 29 个） |
| 哨兵 | `-1` = 没写（默认 12） | `-1` = 没写（无阴影） |
| `0` | 合法：直角 | 合法：显式贴平 |
| 理由 | 圆角是同一个纯绘制属性、用户拼写都是 `radius` | `elevation: 0` 是有意义的显式值，哨兵必须落在域外（E89） |

**为什么 `Close` 不加 `act` 而 `Card` 要加 `elev`**：`on_close` 已在节点上、
`dispatch` 手里就有 `nodes`（搬进盒是冗余传播）；`elevation` 要给**绘制层**读，
而绘制层看不到 `nodes`（不补字段就做不到）。同时把契约第 42 条「不加第 29 字段」
收窄成「不额外加一个 `act` 字段」——原句把一条关于冗余的结论写成了关于序号的禁令。

**绘表**（两端各自翻译「高度」，契约第 44 条）：

```
blur   = elev * 0.9  * S   ↔  Pillow 高斯半径 elev * 0.45 * S
offsetY= elev * 0.35 * S   ↔  矩形整体下移 round(elev * 0.35 * S)
alpha  = min(0.30, 0.06 + elev * 0.010)   （两侧同值）
圆角    = radius >= 0 ? radius : 12
```

三条限制：阴影**不参与命中**、**不参与布局**（不撑大盒、不新增盒）、
**不做**多层/内阴影/彩色阴影。

一条实现事实（MUT-7 逼出来的）：**阴影必须在盒之前铺**，否则被盒的不透明填充盖成「一层灰」。

#### 新判据 E95

两端机理不同（浏览器 `shadowBlur` vs 高斯模糊贴黑图），同一份 `elevation: 8` 的像素
**必然不同**。若照「两侧同表」写「逐像素相同」，这条判据从写下那天就红、永远修不好，
最后被放宽成「看着差不多」——等于没有判据但占住了位置。

E95：**只判存在性 / 单调性 / 边界性，禁止判等值**。仍然判等值的是纯几何那一半
（`radius` → `arcTo` 半径，33i）。E95 不是「跨端就放宽」，是「跨端**且机理不同**才换判法」。

#### 实现落点

| 文件 | 改动 |
| --- | --- |
| `layout.mbt` | `Box` 加 `elev`（第 29 字段，带哨兵理由的注释）；`radius_of` 扩到 `Image`+`Card`；新增 `elev_of`；emit 构造 + JSON 序列化 + 3 处复制点；`Close` 合成盒 `elev: -1` |
| `scroll.mbt` | 2 处复制点补 `elev` |
| `cmd/api/api.mbt` | `API_VERSION = "1.27.0"` |
| `assets/render/lumen_canvas.js` | `case 'Card'` 读 `radius`/`elev`，`elev>0` 时 `save`+shadow+`restore` |
| `tools/paint_layout.py` | `card_radius()`、`card_shadow()`（高斯模糊 + alpha 缩放 + `alpha_composite`），`paint_box` 里在 `draw_box` **之前**调用 |
| `schema/api-contract.json` | 1.27.0 / 盒 29 字段 / `dispatchRules` 42→44（E95 + 三条限制）/ 第 42 条措辞收窄 |
| `tools/check_api.mjs` | 28f 改三张白名单；第 33 段 33a–33j（10 条，含两条假 `ctx` 行为判据） |
| `tools/check_paint.py` | P56–P62（7 条） |
| `tools/check_tests.py` | 258→267、81→84 |

**语料零改动**（11 屏仍 97 盒）。规格卡原计划「`03_detail` 加 `elevation: 3`」实测
要么新增盒、要么改父链，两条都动既有盒 → 按 E86 撤下，真样本由自建屏给。

#### 用例

- lib `m2y_wbtest.mbt`：A142 `radius` 进盒 / A143 不写仍哨兵 / A144 `elev` 三态可分 /
  A145 非 Card 写 `elevation` 拒 `E1a` / A146 两字段都不改几何 /
  A147 `elev` 不参与布局 / A148 Card 与 Image 的 `radius` 互不干扰 /
  A149 非 Card 恒 `-1` / **A153 绕过闸门直喂 `Node` 也不吃 `elevation`**。
- `cmd/api/m2y_wbtest.mbt`：A150 三态穿过边界 / A151 `Card.radius` 穿出去 /
  A152 阴影不参与命中。

#### 变异 10 条：首轮 6 CAUGHT / 4 MISS

| # | 首轮 | 真因 | 处置 |
| --- | --- | --- | --- |
| MUT-3 | MISS | 语料没 Card + 闸门拦住非 Card → 用例全绿 | 补 **A153**（绕过闸门），同 A123 口径 |
| MUT-6 | MISS | P61 取样离边缘 18px，只剩「有没有阴影」 | 改到**贴身 6px**：比值 10.85 vs **1.18** |
| MUT-7 | MISS | **等价变异**：阴影画在盒前、盒把它盖掉，「溢进盒内」不可观测 | 换成「阴影画在盒之后」→ CAUGHT（盒内 255→203） |
| MUT-10 | MISS | P57 的积分同时被 blur 驱动，任一常数仍单调 | 补 **P62** 峰值：e24 52 / e4 17（常数时 31/31） |

MUT-5 还逼出一次判据改造：33g 原本只测 `elev=12`，改成**成对** `12/4` 判 `21.6/7.2`。

**修后 10/10 CAUGHT。**

#### 撞红与纠错 6 处

1. **盒复制点实为 5 处**（`layout.mbt` 3 + `scroll.mbt` 2），我只 grep 了前者，
   靠 `moon test` 的 `Record fields elev are undefined` 才发现。
2. **PowerShell 的 `-replace` 带 `` `r`n `` 对 LF 文件静默失效**——不报错、不提示、返回原文。
   改用 Python 幂等脚本（按 `\r?\n` 匹配）。
3. 幂等脚本又把 `layout.mbt` 插出连续两行 `elev: b.elev,`，手动收掉。
4. `check_api` 33 段 `yBox(extra, id)` 的 `id` 没给默认值 → `find(id === undefined)` 恒 false
   → 段开头 `TypeError`。
5. P62 峰值取样把**标题墨**算进去（e24 / e4 都是 223 = `INK` 的均值差）→ 只看盒外两条带。
6. P61 取样位置（见 MUT-6）。

#### 度量

`moon test` **267** + `cmd/api` **84**（默认包集 270）；`check_api` **214 项 / 33 段**；
`check_paint` **62 项**；11 屏 **97 盒**（29 字段）；`gate.py` 8 道全绿；变异 **10/10**；
覆盖率 merged **1286/1416 = 0.9082**（新增 5 行可测代码全被覆盖）；
变更覆盖率 **c=1.0**（6/6 measurable）；审计 **BLIND 13→11**（两字段同时转 VISION）、
VISION 52→54、SKIP 10 不变；**H=0.3445 healthy**；
台账 **103 条 / 98 闭**（本段新增 5 条，全部当段关闭）。
