# 规格卡 M2-AL：图表语义编译——把 flint-chart 的思想落到盒表

- 任务：M2-AL（新方向第一条；前一条 M2-AK 已收口 `eac6f2f` + `567fa32`）
- 目标：在「图表绘制」领域引入 flint-chart 的核心思想——**作者声明语义，编译器推导视觉配置**——
  但把编译终点从「后端语法」改成**盒表**，使图表的每一根柱、每一条刻度都成为可判对象。
- 版本：`1.32.0 → 1.33.0`（新导出 + 盒字段 32 → 34 + 新错误码 `E4`）

## §1 起点审计

### §1.1 flint-chart 三份材料（读过，未落纸的部分在此）

| 材料 | 要点 |
| :--- | :--- |
| README | spec 短、编译器厚。spec = `data` + `semantic_types` + `chart_spec` + 可选 `theme_spec` / `interaction_spec`；编译器解析各部分并组装成后端完整规格。52 种图 × 5 后端（Vega-Lite / ECharts / Chart.js / Plotly / 原生 Excel）。语义类型如 `Rank` / `YearMonth` / `Delta` / `Temperature`（带 domain、unit），编译器由此推解析、刻度、轴、格式化、配色。主题可 `{ extends:'economist', id:'our-brand', ink:{series:{single:'#6b3fa0'}} }`。交互折成 **semantic events**（brush / hover / legend toggle）交回应用。另有 MCP server、agent-skills、Python port、MIT。 |
| 论文 2607.20775 | 「Flint: A Semantics-Driven Data Visualization Intermediate Language」（cs.HC，2026-07-22）。提出**分层数据语义模型**：作者结构化声明字段「含义」，编译器据此推导合适的可视化配置；对照「从表层数据表示推断默认配置」的脆弱做法；产出库无关配置并翻译到多个目标语法。 |
| 演示站 | 浏览器里编辑 spec、即时看多后端渲染结果——即「同一份语义、多种视觉产物」。 |

### §1.2 我们的差异点（这才是能抄的地方）

flint 的编译链是 `语义 → 视觉配置 → 后端语法 → 像素`，但它在「后端语法」处就交棒了：
**它保证「看起来对」，不保证「可证」**。本项目已有的三段链是
`编译 → 盒 → 像素`，其中像素段已积累 109 项判据（P0–P109）。

所以本段不做「再实现一个图表库」，而是**把 flint 的编译段搬到盒表之前**：

```
             flint                          M2-AL
  语义 ──▶ 视觉配置 ──▶ 后端语法 ──▶ 像素      语义 ──▶ 盒表 ──▶ 像素 ──▶ 判据
                          ▲ 交棒在此                              ▲ 这一段是本项目已有的资产
```

盒表是唯一真相（ADR-008 的一贯口径）：柱子的**矩形本身就是数据**，
于是「柱高是否等于 `value / vmax × plotH`」不是审美问题，是一条可以打红的判据。
flint 的 52 种图 × 5 后端是「广度」；本段取的是「深度」——**一条能被证伪的柱**。

### §1.3 现状读数（本段起点，实测）

- `probe/lumen-moon/` 无 `chart.mbt`；`lumen_canvas.js` 22 个 `case` 里没有任何图表分支；
  `check_paint.py` **109 项**判据无一涉及图表；语料 12 屏 102 盒，0 个图表元素。
- MoonBit 侧字宽只有保守上界（`layout.mbt:852 intrinsic_text_w`：字数 × 字号，CJK 按 1 em）——
  图表标签抽稀沿用同一口径（宁少画，不重叠）。

## §2 决断

| # | 决断 | 弃案与理由 |
| :--- | :--- | :--- |
| **D1** | 入口独立：新导出 `lumen_chart(spec)`，**不动 Lumen DSL / parser / 语料 12 屏** | 给 DSL 加 `Chart { ... }` 声明：要动 parser、闸门、schema、12 屏语料与 `check_api` 256 项；且图表天然**数据驱动**（同一页面不同数据不同柱），把数据写死进页面文本是把运行时问题搬到编译期 |
| **D2** | 输入用**行式 spec**（`chart { key: value }` 紧凑文本） | JSON：MoonBit 手写 JSON 解析器约 300 行，且错误定位只能给「第几个字符」；行式 spec 能直接给「第几行、哪个键」，与 `Diag.line` 同源 |
| **D3** | 输出到**盒表**（kind `Chart` + 新字段 `role`），不另起一套 chart JSON | 另起一套：像素链（`canvas_kind` / `check_paint` 的 `cov`/`rectOf`/`spanOf`）要重造一遍，而轴、柱、刻度、标签**本来就是矩形** |
| **D4** | **零基线强制**：数值域下界恒 `0`，不取 `min(y)` | `min(y)` 起：柱状图的长度编码立即说谎——`12` 与 `31` 在截轴后会变成「0 高 vs 满高」，读者看到的是比值而不是差 |
| **D5** | 本段**只做 `Bar`**，`Line` 另立条目 | 一次做两种：Line 的像素判据是「折线顶点落在 (x_i, y_i)」，与柱高判据不同类；混在一段会两个都做浅 |
| **D6** | 只加 **2 个盒字段**：`role`、`val`（32 → 34） | 再给 `vmax` 单开一个字段：`plot` 盒没有第二个语义值，把上界放它的 `val` 是**有文档的按 role 定值**，不是复用哨兵；省一个字段 = 少一条两侧要对的契约 |

## §3 契约（1.32.0 → 1.33.0）

1. **新导出** `lumen_chart(spec: String) -> String`，返回
   `{"version","boxes":[…],"diags":[…]}`——`boxes` 与 `lumen_render` 的盒子形状**逐字段相同**（34 字段）。
2. **盒字段 32 → 34**：`role`（`string`，非 `Chart` 恒 `""`）、`val`（`int`，非 `Chart` 恒 `0`）。
   `role` 域：`plot | axisY | axisX | gridY | bar | labelX | labelY | title`。
   **`val` 按 role 定值**：`bar` = 该柱的语义值；`plot` = 数值轴上界 `vmax`；其余 `0`。
3. **新 kind `Chart`**，但**不进** `schema/lumen-schema.json` 的 `components` 枚举——
   它不由 DSL 声明，只由 `lumen_chart` 产出。`check_api` 要断言「DSL 侧仍不认 `Chart`」。
4. **新错误码 `E4`**（图表 spec 结构/数值错误）：缺 `x`/`y`、两者长度不等、含非整数值、空数据、
   `kind` 非 `Bar`。整份拒 → `boxes: []` + 一条 `E4`。错误码 8 → 9。
5. `dispatchRules` 仍 **49**（图表不可点：`lumen_chart` 产出的盒不带 handler，也不进 dispatch 链）。
6. `renderShape` 不变（`lumen_chart` 复用 `boxes` 的形状，不新增帧字段）。

## §4 语义推导规则（判据的依据，全部在 MoonBit 侧）

| # | 规则 | 说明 |
| :--- | :--- | :--- |
| R1 | `domain_min = 0` | 见 D4。**这条不改**，即使数据全为正且 min 很大 |
| R2 | `vmax = nice_ceil(max(y))`，`nice_ceil` = `min{1,2,5}×10^k ≥ max` | 「编译器厚」的最小实作：刻度值天然可读（0/5/10/15/20/25 而不是 0/6.4/12.8…） |
| R3 | 5 等分刻度，`i = 0..5`，`tick_i = vmax·i/5` | 与 R2 配合保证整数刻度 |
| R4 | 槽等分：`slot = plotW / n`；柱宽 `bw = floor(slot·0.6)`；柱 x = `plotX + i·slot + (slot-bw)/2` | 0.6 是「留白 ≥ 柱宽 2/3」的经验值，不重要；**重要的是等分与居中可判** |
| R5 | 柱高 `h_i = floor(plotH · y_i / vmax)`；柱底恒 `plotY + plotH` | `y_i == 0` 仍**产出盒**（`h = 0`）——盒表是「要画什么」的真相，「零值」与「少一根柱」必须可分辨 |
| R6 | 标签抽稀：`step = max(1, ceil(labelW_max / slot))`，只画 `i % step == 0` 的 `labelX` | 被跳过的**不进盒表**（不画的不该在）。`labelW_max` 用 `intrinsic_text_w` 同口径 |
| R7 | `labelY` 右对齐到 `plotX - 6`；`unit` 只出现在 `title` 文本里 | 单位不进刻度（刻度是数，不是量纲），但也不许丢 |
| R8 | 盒序：`plot`（depth 0）→ `gridY`×6 → `axisY`/`axisX` → `bar`×n → `labelX`/`labelY` → `title` | 父先于子（与 `layout_screen` 同纪律），`Chart` 子盒的 `parent` 恒为 `plot` 的 id |

spec 形态（本段唯一合法形态）：

```
chart {
  kind: Bar
  title: "近 6 个月月活（万）"
  x: "1月,2月,3月,4月,5月,6月"
  y: "12,31,28,45,52,38"
}
```

`kind` 缺省 `Bar`；`title` 可省（省则不产 `title` 盒）；`height` 可省（缺省 `220`）。

## §5 绘制（`assets/render/lumen_canvas.js` 新增 `case 'Chart'`）

| role | 笔 |
| :--- | :--- |
| `plot` | 白底（不描边，边框由两条轴表达） |
| `gridY` | `MUTED` 1 逻辑像素横线（浅，判据靠亮度分层区分于轴） |
| `axisY` / `axisX` | `INK` 1 逻辑像素（深） |
| `bar` | `PRIMARY`（`#2563eb`）填充，圆角 2；`h <= 0` 不画（盒仍在） |
| `labelX` | `MUTED_INK`（`#6b7280`）10px，水平居中于柱槽 |
| `labelY` | `MUTED_INK` 10px，右对齐 |
| `title` | `INK` 13px，`wt >= 600`（粗） |

## §6 判据（`tools/check_paint.py` 新增 P110–P114）

采集面：`canvas_kind.collect(chart_spec=<spec>)`——在 12 屏语料之后**多渲一屏** `CHART`，
只对 `kind == 'Chart'` 的盒取读数（`role`、`val`、`x/y`、柱顶/柱底墨迹行、`inkWi`、`bl/br`、`avg`）。
**落地时改了三处**（本段自测暴露，见 §6.1）：P110 的容差、P112 的「严格相等」、P113 的判据式。

| # | 判据 | 防的假绿 |
| :--- | :--- | :--- |
| **P110** | 柱高比例：每根 `bar` 的**墨迹高度** `inkH` 与盒 `h` 之差 ≤ 1.5，`h_i / plotH` 与 `val_i / vmax` 之差 ≤ 0.02；**且非零柱 `avg` 必须比网格 `avg` 深 20 以上** | 「画了一根柱」但高度是拍的（全画成满高也会过）；以及「柱与网格同色」——墨迹高度仍对，但图上已看不出哪里是柱（DAL-5 实测的缺口） |
| **P111** | 零基线：`plot` 底边 1 逻辑像素带墨迹覆盖 ≥ 0.9（`axisX` 在），且**每根柱的柱底 = plot 底 ± 1** | 柱脚漂移（每根柱各差几像素）在「柱高对」时仍可能过——柱脚与轴必须同源 |
| **P112** | 刻度等距：`gridY` 条数 = 6；每条覆盖率 ≥ 0.9；相邻 y 差 ∈ `plotH / 5 ± 1`（逐点取整必然差 1，见 §6.1）；首末贴 plot 顶/底 | 「画了 6 条线」但间距随手（对数轴/视觉均分）——等距是线性轴的**唯一**像素证据 |
| **P113** | 标签不重叠且不出盒：`labelX` 两两 x 区间不相交；`inkWi ≤ w + 2`；**盒左右各 6 逻辑像素内无非底色像素**（`bl = br = 0`） | 抽稀写成「全画」时重叠的标签上仍「有字」；字画大了被盒边裁掉时，盒内采样面读出来恒 ≤ 盒宽（DAL-4 实测的缺口） |
| **P114** | 抽稀一致：`labelX` 索引**等步长**且首索引为 0；盒数 = `ceil(n / step)`；`槽宽 × step ≥ 最宽标签` | 编译器规则与盒表脱钩（规则改了、盒表没改）；以及「抽了稀但抽不够」——`step` 太小则标签仍会挤在一起 |

阈值取 0.02 而不是 0.005：`h` 是整数、`plotH` 是整数，`floor` 的量化误差上限 = `1/plotH ≈ 0.005`，
留 4 倍余量吸收 `sc` 换算的舍入。

### §6.1 落地时改掉的三处（规格卡与实现不一致，以本节为准）

| # | 原写法 | 实做 | 为什么必须改 |
| :--- | :--- | :--- | :--- |
| 1 | P110 容差 ±1 | ±1.5 | 实测 `inkH` 恒 = `h + 1`（柱顶行 + 柱底行 + 抗锯齿各占 1 行）；±1 在 8 根柱上刚好卡住，换个高度就会误红 |
| 2 | P112「相邻 y 差恒等（±0）」 | ±1 | 逐点 `floor(plotH·(1-i/5))` 必然给出 33/33/32/33/33 这种分布——**要求严格相等等于要求做不到的东西**，做不到的断言最后会被改成不算 |
| 3 | P113「`inkW ≤ slot`」 | 区间不相交 + `inkWi ≤ w+2` + 盒外 6px 无墨 | 单标签宽于槽是**合法的**（槽等分 ≠ 标签必须比槽窄）；真正要防的是「相邻两个标签的墨撞在一起」与「墨画出自己的盒」 |

第 3 条还有一半是观测面的问题：`spanOf` 只在盒内量，字画大了被盒边裁掉，读出来恒 ≤ 盒宽——
所以 `canvas_kind` 新增 `bleedOf(b, k)`（盒左右各外看 k，底色取盒内众数）。**判据写不出来的量，
有时不是「不可判」，是「采样面没伸出去」**（E110 的同一条）。

## §7 变异计划（`.csiv/mut_mal.py`）

改**绘制端**（与 `mut_mak.py` 同姿势）：
落地后的六例（`mut_mal.py`，每例从原文重来 + `finally` 写回 + 末尾复验）：
1. `DAL-1` 柱顶抬高 20%（只改顶，底不动）→ P110 红
2. `DAL-2` 柱脚整体下移 6（柱脚脱离轴）→ P111 红
3. `DAL-3` 网格 y 量化到 8px 栅格（33 → 32/40 交替）→ P112 红
4. `DAL-4` 标签字号 10 → 14（墨宽超盒宽）→ P113 红
5. `DAL-5` 柱色改网格色 → P110 红（**第一轮 MISS**：原判据只比「墨与底色的差」，补 `avg` 层次后才红）
6. `DAL-6` 柱圆角 2 → 0（合法几何变更）→ 全绿

**计划里「`gridY` 间距改 `plotH/4`」「`labelX` 不抽稀」两条被换掉了**：
绘制端只有一个 `y` 来源（盒表的 `y`），没有第二种「间距」可写，改不成 `plotH/4`；
而缺省 spec 的 8 个两字标签 `step = 1`，「不抽稀」与「抽稀」画出来一模一样——那条变异是**不可达**，不是通过。
抽稀的非平凡证据改由 `check_api` 39f（12 点 spec、`step = 2`）承担，像素侧这一格登记为台账第 136 条。

编译器一侧不做变异（改 `chart.mbt` 要重编 + 重新 `sync_api`，且盒层已有 39a–39l 逐条复核）；
它的负向证明落在 `m2al_wbtest.mbt` 的 13 个 test 里（nice 上界、零基线、`floor` 量化、抽稀公式、E4 五种、不画半张图）。

## §8 本段不做

- `Line` / `Area` / `Stacked`：另立（D5）；
- `theme` 与 `interaction`：`TONE` 已有人色角色，图表先用 `PRIMARY` 单色；
- 多后端（Pillow 侧图表）：**本段只做 canvas**——Pillow 侧的图表判据要另建一套盒→笔映射，
  与 canvas 的两份必然漂移（同 E109 的教训），先让 canvas 这条链站稳；
- `Rank` / `Delta` / `YearMonth` 等语义类型：本段只实现 `Quantity`（`y`）与 `Category`（`x`）两种。

## §9 收口要求

1. `moon test` 新增 `m2al_wbtest.mbt`（≥ 12 例：nice_ceil 边界、零基线、刻度数、柱高 floor、抽稀 step=1/2/3、
   E4 五种非法 spec、盒序、`val` 按 role 定值、DSL 仍不认 `Chart`）；
2. `check_api` 增加 `lumen_chart` 段（≥ 12 项断言，含 34 字段逐个在、`Chart` 不进 DSL 枚举）；
3. `check_paint` 109 → **114 项**（P110–P114），`check_skip` 基线 20 → **25**（新增 5 条吃 chrome 的判据）；
4. `mut_mal.py` 6 例全过（5 红 + 1 不误红）+ LIM 登记；
5. `lumen_canvas.js` 与 `lumen_api.js` 同步（`sync_api` 的哈希必须重算——`E109` 的副本新鲜度判据会挡）；
6. 台账：新开/关闭条目、设计过程 4 条以上、`metrics` 一条；
7. 验收图 `assets/render/chart_accept.png`（四格：spec → 盒表、像素比例表、变异、门禁）；
8. 文档三处：`docs/准出判据.md` 新增 **E111**（「语义编译的终点必须是可判对象」）、
   `probe/lumen-moon/README.md` 新增 `### M2-AL`、`设计概要.md` 新增 `## 13AI`。
