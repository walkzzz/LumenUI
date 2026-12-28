# 规格卡 M2-AZ：收 D79（canvas 侧 Tabs 后置层从「调用记账」到「真像素」）

**目标一句话**：D79 记的是 M2-AA 留下的缺口——`lumen_canvas.js` 的 `overlayTabs`（Tabs 的竖线与指示条，
必须在全部盒之后画）只有 `check_api` 35k/35l/35m 的**调用记账**（假 ctx 记 `fillRect`），没有一条像素判据。
本段在 `tools/canvas_px.py` 的同一趟 chrome 采集里加 **`overlay`** 读数（指示条像素 + 分隔线覆盖率），
用真语料 `09_tabs` 与「点第二段后」的 `t09b` 两屏立 **P140/P141**，并加四条变异 **BAR-16..19**（15 → 19）。
**契约零变化**（仍 1.35.0 / 11 导出 / 37 字段 / 12 屏语料）；**库层零改动**；`check_paint` 146 → 148、
`SKIP_BASE` 57 → 59。

## 1. 起点实测（`.csiv/_probe_az.py`）

先看缺口的形状：`check_paint.py` 只渲染 Pillow（`paint_layout.py`）的像素；canvas 侧与 `overlayTabs` 相关的
证据只有 35k/35l/35m 三条**记账**（`check_api.mjs` 用 `zDraw`：`drawBox` 后直接调 `overlayTabs`，逐笔记录
`fillRect` 的参数与颜色）。它证明「函数被调了、参数对」，**不证明**「那一笔最后还在画面上」——
`paintAll` 的调用顺序、后画的盒遮住它、色值常量被改，都不在记账的视野里（D79 原文的「MUT-4 那种」）。

`_probe_az.py` 在 Chrome 里把 `canvas_px.collect()` 的 `overlay` 读数原样打出（2x，`sc=2`）：

| 屏 | Tabs 盒 | sel | `indN / expect` | 指示条 x | y | 段外主色 | 基线 MUTED | 分隔线 |
| :--- | :--- | :--- | ---: | :--- | :--- | ---: | ---: | :--- |
| `t09`（真语料 `09_tabs`，active=0） | 12,12 336×40 | `tab_a` | **896 / 896** | 12..124 | 50..52 | 0 | 1792 | x 124 / 236，frac 1.0，above 0 |
| `t09b`（同屏 dispatch 点 `tab_b` 后） | 12,12 336×40 | `tab_b` | **896 / 896** | **124..236** | 50..52 | 0 | 1792 | 同上（2 条） |

两条结论：

1. **只有 `t09` 不够**：它 `active=0`，选中的是第一段（`sel=tab_a`），「指示条永远画第一段」在这屏上
   与正确实现逐像素相同——`MUT-10` 同型的错必须靠**选中不在第一位**的屏才能分辨。`t09b` 走真实
   `lumen_dispatch(source, state, tab_b 中心)` 拿到 `sel=tab_b` 的盒表，不加第 13 屏语料。
2. **读数足够干净**：底部 2 逻辑像素带（`y+h-2 .. y+h`）里除指示条外只剩基线 MUTED（1792 px = 224×2×4）；
   指示条正好是 `sel 宽 × 2 逻辑像素 × sc² = 112×2×4 = 896`，坐标与盒边界逐值相等；分隔线在子盒边界
   1 逻辑像素 × 28 逻辑像素的竖带里 112/112 像素全覆盖，盒顶 0..8 带里 0。

顺带读到抽稀分支（不作判据）：`w96n32`（段宽 3 < 4）的 31 条分隔线 `skipped=true`、`frac=0`；
`w96n16`（段宽 6）15 条 frac 1.0——同一观测器看得到「不画」。

## 2. 决断

**D1 两屏样本：`t09` + `t09b`。** `t09` 是真语料原样（`active=0` → `sel=tab_a`）；`t09b` 用同一源文本
先 `lumen_render` 取 `state`，再 `lumen_dispatch` 点 `tab_b` 的中心（`sel=tab_b`）。不造第 13 屏、
不改 `09_tabs` 源（改语料会让 12 屏基线全漂），也不造合成 Tabs 屏（真语料形状才有代表性）。

**D2 指示条按「底部 2 逻辑像素带里的 PRIMARY 像素」判。** 容差 ±8（`fillRect` 落在整数设备像素上、
无抗锯齿，`PRIMARY=#2563eb` 为精确色）；`expect = 选中段像素宽 × 带像素高`；
要求 `indN == expect`、`underSel == indN`、`underOther == 0`、`x0..x1 == sel 段盒边界`、
`y0..y1 == bar.y+bar.h-2 .. bar.y+bar.h`、`bandMuted > 0`（基线没被吞掉），且 **t09 与 t09b 的 x0 必须不同**
（指示条真的跟着 `sel` 移动了 112px）。

**D3 分隔线按「段边界竖带的 MUTED 覆盖率」判。** 每条边界子盒 `k.x` 起 1 逻辑像素宽、`bar.y+8 .. bar.y+bar.h-4`
（28 逻辑像素 = 56 物理行 × 2 列 = 112 像素）里 `isMuted8` 覆盖率必须 `frac == 1.0`（`n == tot`）；
两条边界 `x == [124, 236]`（`tab_b`/`tab_c` 的盒左缘）；`above == 0`（盒顶 0..8 带里没有线漏出去）。

**D4 观测器扩展在 `canvas_px.statsFor` 的同一趟采集里。** `overlay` 作为 `statsFor` 的返回字段挂到每屏
（`t09`/`t09b`/八档窄段都能读到，不额外起 chrome）。`collect()` 在 `t09` 存在而 `t09b` 缺失时显式
`ok=false`（缺屏：t09b），不静默跳过——`skip` 协议认「不可测」，不认「少了一屏」。

**D5 四条变异，两种性质分开：**
- `BAR-16` 指示条永远画第一段（`kids[0]`）→ t09 仍绿、`t09b` 红（896 个主色像素全落在段外）；
- `BAR-17` 指示条铺满父盒（`b.x*S, b.w*S`）→ `indN 2688≠896`、`underOther 1792`、`bandMuted 0`；
- `BAR-18` 分隔线右移 2 逻辑像素 → 边界列 `frac [0,0]`（被段边框主色占了）；
- `BAR-19` **`paintAll` 先画后置层再画盒** → 记账 35k/35l **全绿**（`zDraw` 不经过 `paintAll`），
  而真画面里 Tabs 的白底与基线把指示条/分隔线盖掉（`indN 0/896`、`frac [0,0]`）——这一刀就是
  「记账不是像素」的正主。

**D6 口径边界。** PRIMARY / MUTED 取 `lumen_canvas.js` 的常量值（`#2563eb` / `#e5e7eb`）；换调色板必须
同步改观测器常量（与 `BAR_RGB`/`BG_RGB` 同一条纪律）。`t09b` 的 dispatch 依赖库侧 Tabs 选择语义（M2-AB），
若该语义失效，`t09b` 的 `selId` 会停在 `tab_a` → P140 红（判据会点名，不是假绿）。

## 3. 判据与变异（`check_paint.py` 146 → 148 / `mut_bar.py` 15 → 19）

| # | 面 | 读什么 | 期望 |
| :--- | :--- | :--- | :--- |
| P140 | `canvas_px.overlay`（t09 + t09b） | 指示条像素数/范围/落到哪一段/基线 | 两屏各 **896/896**、`underOther 0`、x 12..124 / 124..236、y 50..52、基线 1792 |
| P141 | `canvas_px.overlay.divs`（t09） | 段边界竖带 MUTED 覆盖率 | 2 条 x `[124,236]`、`frac 1.0`、`above 0`（112/112 像素） |

| 变异 | 改动 | 结果 |
| :--- | :--- | :--- |
| BAR-16 | `const act = kids.filter(k => k.sel)[0]` → `kids[0]` | API 红 35k；P140 红：t09b 指示条留在 x 12..124、段外主色 **896**；t09 绿 |
| BAR-17 | 指示条 `act.x*S, act.w*S` → `b.x*S, b.w*S` | API 红 35k；P140 红：`indN 2688/896`、x 12..348、段外 **1792**、基线 0 |
| BAR-18 | 分隔线 `k.x*S` → `(k.x+2)*S` | API 红 35l（`[252,476]`）；P141 红：两条边界 `frac [0,0]` |
| BAR-19 | `paintAll` 里 `overlayTabs` 挪到 `boxes.forEach(drawBox)` 之前 | **API 全绿（35k/35l 不经过 paintAll）**；P140 红（`indN 0/896`）+ P141 红（`frac [0,0]`） |

其余 15 例不变；全量 `mut_bar` **19/19**，restore-check 双绿。

## 4. 不做

- 不改契约（1.35.0 / 11 导出 / 37 字段 / 49 规则 / 12 屏语料）、不改库层（`moon test` 346、`check_api` 297 逐值不变）。
- 不新增第 13 屏语料、不改 `09_tabs` 源；`t09b` 是同一屏的 dispatch 结果。
- 不把「窄段分隔线抽稀」（段宽 <4px 不画）立成像素判据：35m 的记账已判；本段只在读数里观察到
  `w96n32` 31 条 skipped / `w96n16` 15 条 frac 1.0，不为它单开 P 项（避免与 35m 争同一规则的所有权）。
- 不覆盖遮罩分支里 `figure()` 的 `overlayTabs`（M2-AA §7 已记无样本，顶部「一条规则」的代价写明）。
- 不给无子 Tabs（`count` 空槽路径）立像素判据：本段样本全是有子 Tabs；无子路径仍由 Pillow 判据与 34 段记账覆盖。
- 不改 `mut_bar.py` 的判读语义（`skip>0` 不得算通过）；M2-AY B3 留下的「MISS 未区分 UNCLEAR」仍留账（本段 B1 是另一回事）。

## 5. 读数

| 项 | 前 | 后 |
| :--- | :--- | :--- |
| `check_paint` | 146 / 红 0 / skip 0 | **148 / 红 0 / skip 0** |
| `mut_bar` | 15/15 | **19/19**（BAR-16..19 新增；restore 双绿） |
| `check_api` | 297 | **297**（逐值零变化） |
| `moon test` | 346 | **346**（零变化） |
| `check_skip` | 5/5，基线 57，屏 9/9 | **5/5，基线 59，屏 10/10** |
| 契约 | 1.35.0 / 37 字段 / 12 屏 | **不变** |
| 台账 | 182 全闭 | **183 全闭**（B1 变异锚点用错变量，当场关） |
| 设计过程 | 66 条 | **69 条**（本段 3 条） |
| 门禁 | 11 道全绿 | **11 道全绿** |
| kb | 550 块 | **558 块**（+规格卡 7 块 + E125 1 块） |
| 度量 | H 0.3754 / d 4.09 | **H = 0.3752 healthy / d = 4.1 / loopValue = 0.7377** |

## 6. 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | BAR-17 首版锚点写 `ctx.fillRect(x, ...)`，但 `overlayTabs` 的有子分支只定义 `y/w/h`、没有 `x`：变异后浏览器抛 ReferenceError，canvas 探针整页没跑完 → `check_paint` 59 条 chrome 判据全 `skip`、`check_api` rc=1 无 FAIL 行，`--only` 首轮报 MISS | `BAR-17 MISS api=1 red=- \| paint=3 skip=59 reds=-`；改成 `b.x*S / b.w*S` 后 `BAR-17 PASS api=2 red=35k \| paint=3 skip=0`（indN 2688/896、underOther 1792、bandMuted 0） | 先 `--only` 验证再全量；记入台账（minor 当场关）。教训：canvas 变异的 `skip=59` 也可能是**变异自身语法/引用错**，不一定采集抖动——先看 `api` 是不是 rc=1 无 FAIL |

## 7. 可信基

- **D79 → 收**：`overlayTabs` 的两笔（指示条 / 分隔线）在 canvas 真像素里有判据（P140/P141）；
  **记账不是像素**由 BAR-19 直接证明：35k/35l 全绿时 P140/P141 仍红（`indN 0`、`frac [0,0]`）。
- **仍可信的边界**：判据只覆盖 `09_tabs` 的形状（3 段 112px、Ghost 段、无遮罩、无滚动裁剪）；
  色容差 ±8 绑定当前 PRIMARY/MUTED 常量；无子 Tabs（`count` 槽位）路径与遮罩分支不在此判据内。
- **仍成立**：Pillow 侧的 Tabs 像素判据（P75 等）早就存在，本段只补 canvas 侧；两侧各判一次。
- **不变的事实**：契约 1.35.0 / 37 字段 / 12 屏语料零变化；R1 已由 ADR-009 拍板为宿主绘制；
  真窗口 / 60 fps / 字体 / 图片解码 / 多模型 A/B / SSE 半行分块 / MoonBit 侧变异仍在 §11。
