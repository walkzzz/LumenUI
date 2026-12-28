# 规格卡 M2-BA：遮罩下的后置层（借 CUI 的浮层层序，把「一律最后画」改成「随所在的遮挡层」）

**目标一句话**：M2-AA/M2-AR 把 Tabs 指示条/竖线与 ScrollView 滚动条做成「全部盒之后统一画一次」的后置层；
M2-W 的整屏遮罩把画布分成 outer / inner 两趟，但后置层仍一律最后画——于是**遮罩下的后置层绕过了整屏遮罩**
（M2-AA 规格卡 §7 记下的已知代价，M2-AR 的滚动条同型）。本段参考 CUI（苍翠）的浮层层序思想
（见 `docs/CUI-借鉴笔记.md`）：后置层不是全局最后一步的例外，而是**随它所属的遮挡层**一起提交/绘制：
`outer 盒 + outer 后置层 → 遮罩 → inner 盒 + inner 后置层`。新增样本 `MASKOV` 与判据 **P142–P145**
（两个后端 × 两种后置层各一条），变异 **BAR-20..23**（19 → 23）。
**契约零变化**（1.35.0 / 11 导出 / 37 字段 / 12 屏语料）；**库层零改动**；`check_paint` 148 → 152、
`SKIP_BASE` 59 → 63。

## 1. 起点实测（`.csiv/_probe_ba.py`）

先看缺口：`lumen_canvas.js` 的 `figure()` 在 `maskSplit` 分支里先画 `split.outer`、铺遮罩、再画 `split.inner`，
最后对**全部盒**调用 `overlayTabs(ctx, boxes)` / `overlayBars(ctx, boxes)`；`paint_layout.py` 的 `render()`
按两组画完盒与选中态后，同样在循环外对所有盒补一遍 Tabs/滚动条后置层。遮罩（M2-W）只盖住「盒」那一趟，
盖不住最后这一遍后置层。

`_probe_ba.py` 用同一份 `MASKOV` 盒表（root 520×184；Dialog 100..420 × 3..181，`mask: true`）在两侧各取 5 个逻辑点：

- `bg_ind (50,51)`：遮罩下（Dialog 左侧可见带）背景 Tabs 的指示条；
- `bg_base (450,51)`：遮罩下背景 Tabs 的底部基线（右侧可见带，对照）；
- `bg_bar (502,80)`：遮罩下背景 ScrollView 的滚动条（x 500..504、y 52..147）；
- `fg_ind (200,96)`：Dialog 内的 Tabs 指示条（应在遮罩之上）；
- `fg_bar (390,105)`：Dialog 内的 ScrollView 滚动条（x 388..392、y 97..121）。

**修之前**（Pillow / canvas）：

| 探针 | Pillow | canvas | 应有 |
| :--- | :--- | :--- | :--- |
| `bg_ind` | (37,99,235) | [37,99,235] | 被遮罩蒙灰到 ~(28,65,147) |
| `bg_base` | (133,137,146) | [134,138,147] | 已是蒙灰后的基线（证明遮罩本身有效） |
| `bg_bar` | (148,163,184) | [148,163,184] | 被遮罩蒙灰到 ~(89,100,119) |
| `fg_ind` | (37,99,235) | [37,99,235] | 保持纯主色（遮罩之上） |
| `fg_bar` | (148,163,184) | [148,163,184] | 保持纯条色（遮罩之上） |

两条结论：① **遮罩本身没问题**（`bg_base` 已暗、Dialog 内亮，现有 P48–P50/P94/P95 都在钉它）；
② 绕过遮罩的恰好是后置层两种（指示条与滚动条）：`bg_ind` / `bg_bar` 还是 100% 纯色。

## 2. 决断

**D1 后置层随遮挡层分组画（本段主旨，来自 CUI 的浮层/层序思想）。**
canvas 抽出 `paintGroup(ctx, boxes)` = `drawBox 全部 → overlayTabs → overlayBars`；无遮罩时 `paintAll` 仍
`CLIP_INDEX` + `paintGroup`；有遮罩时 `figure()` 改为：
```
paintGroup(ctx, split.outer);
ctx.fillStyle = MASK_FILL; ctx.fillRect(0, 0, cv.width, cv.height);
paintGroup(ctx, split.inner);
```
Pillow 的 `render()` 把原来位于 `for group` 循环之外的 Tabs/滚动条后置层循环移进每组之内（组内顺序仍是
盒 → 选中态 → Tabs 后置层 → 滚动条后置层）。`maskSplit` / `mask_split` 的分组定义与遮罩参数
（INK (17,24,39)、alpha 0.45、单层只铺一次）**一行不改**；无遮罩屏的绘制顺序与既有像素逐字节不变。

**D2 观察器新增 `pixProbes`（只读一个点的颜色）。**
`canvas_kind.kindStats` 新增第 6 参 `pixProbes=[{name,x,y}]`：按逻辑坐标取该 1×1 逻辑像素块的中心色
（`floor(x*sc + sc/2)`；2x 下不落边界），结果写入 `pix`。`nest_spec` 的每条 spec 可带 `pixProbes`
原样透传。为什么不用 `ink`/`rawProbes`：它们只报非白占比，分不出**纯主色**与**被 alpha 蒙灰的主色**。

**D3 样本 `MASKOV` + 两条断言原则。**
`MASKOV` 内联在 `check_paint` 的 `NEST_SPECS`（进 `canvas_kind` 的独立 `nest` 面，**不进 12 屏语料的 `screens` 面**，
所以不扰动 P94/P98/P101 等按全屏遍历的老判据）。同屏同时有遮罩下与遮罩上两种后置层；左右两块可见带
来自「root 宽 520 > Dialog `max_width` 320」的居中留边。判据逐对比较：
`bg` 颜色必须 ≈ `round(pure*0.55 + INK*0.45)`（容差 ±6，容忍 canvas 四舍五入与 Pillow 截断的 1 差），
`fg` 必须 ≈ `pure`（±6），且 `bg` 与 `fg` 的最大通道差 ≥60（主色）/ ≥40（条色），保证「蒙灰 vs 原色」是真正可分辨的两个值。

**D4 Pillow 侧用同一份 `MASKOV` 盒表出图。** `mov_pl()` 把 `canvas_kind` 返回的 `MASKOV.boxes` 写 JSON 交给
`paint_layout.py`，取同样的 5 个逻辑点（`(x*2+1, y*2+1)` 中心）；两侧各判一次（E116 的纪律）。

**D5 四条变异，各只改一侧一种后置层：**
- `BAR-20` canvas：Tabs 后置层绕过遮罩（outer 指示条改到整屏最后一次重画）→ 仅 P142 红；
- `BAR-21` canvas：滚动条绕过遮罩 → 仅 P144 红；
- `BAR-22` Pillow：Tabs 后置层改到所有组之后 → 仅 P143 红；
- `BAR-23` Pillow：滚动条改到所有组之后 → 仅 P145 红。

**D6 边界不变。** 多遮罩不叠 alpha（M2-W §3.4）、遮罩不参与命中（M2-W §3.4）保持原样；
本段只改「后置层属于哪一趟」这一件事。CUI 借鉴范围与未采纳候选见 `docs/CUI-借鉴笔记.md`。

## 3. 判据与变异（`check_paint.py` 148 → 152 / `mut_bar.py` 19 → 23）

| # | 面 | 读什么 | 期望（实测） |
| :--- | :--- | :--- | :--- |
| P142 | canvas `MASKOV.pix` 指示条 | `bg_ind` / `fg_ind` | bg `[28,65,147]`、fg `[37,99,235]`（差 88 ≥60） |
| P143 | Pillow 同盒表指示条 | `bg_ind` / `fg_ind` | bg `(28,65,146)`、fg `(37,99,235)` |
| P144 | canvas `MASKOV.pix` 滚动条 | `bg_bar` / `fg_bar` | bg `[89,100,119]`、fg `[148,163,184]`（差 66 ≥40） |
| P145 | Pillow 同盒表滚动条 | `bg_bar` / `fg_bar` | bg `(89,100,118)`、fg `(148,163,184)` |

| 变异 | 改动 | 结果 |
| :--- | :--- | :--- |
| BAR-20 | canvas `figure`：outer 后置层绕过遮罩（`overlayTabs(ctx, boxes)` 移到最后） | 仅 P142 红：bg `[37,99,235]` 回到纯主色；P144 绿、Pillow 全绿 |
| BAR-21 | canvas `figure`：`overlayBars(ctx, boxes)` 最后画 | 仅 P144 红：bg `[148,163,184]`；P142 绿、Pillow 全绿 |
| BAR-22 | Pillow：组内不画 Tabs 后置层，改到所有组之后 | 仅 P143 红：bg `(37,99,235)`；P145 绿、canvas 全绿 |
| BAR-23 | Pillow：组内不画滚动条，改到所有组之后 | 仅 P145 红：bg `(148,163,184)`；P143 绿、canvas 全绿 |

其余 19 例仍通过（其中改滚动条几何/绘制的 BAR-1/3/4 会连带让 P144/P145 红，属预期——
`okpaint` 只要求期望红名出现；新增四例 BAR-20..23 各只红对应一条）；全量 `mut_bar` **23/23**，restore-check 双绿。

## 4. 不做

- 不改契约（1.35.0 / 11 导出 / 37 字段 / 49 规则 / 12 屏语料）、不改库层（`moon test` 346、`check_api` 297 逐值不变）。
- 不改遮罩模型：多遮罩仍只铺一次不叠 alpha、遮罩仍不参与命中、`maskSplit` 的分组定义不动。
- 不把 `MASKOV` 加进 12 屏语料：它是 `nest_spec` 内联样本，不进 `screens` 面；不给 `05_dialog` 加 Tabs/滚动条（那会改既有像素基线）。
- 不复刻 CUI 的 Element 内核/增量重排/语义树/焦点：与 ADR-009 的盒表边界冲突或属于独立大段（候选与触发条件写在 `docs/CUI-借鉴笔记.md`）。
- 不动 `overlayTabs`/`overlayBars` 自身几何（位置/裁剪/抽稀完全保留），只改「在哪个遮挡层之后调用」。

## 5. 读数

| 项 | 前 | 后 |
| :--- | :--- | :--- |
| `check_paint` | 148 / 红 0 / skip 0 | **152 / 红 0 / skip 0** |
| `mut_bar` | 19/19 | **23/23**（BAR-20..23 新增；restore 双绿） |
| `check_api` | 297 | **297**（逐值零变化） |
| `moon test` | 346 | **346**（零变化） |
| `check_skip` | 5/5，基线 59，屏 10/10 | **5/5，基线 63，屏 10/10** |
| 契约 | 1.35.0 / 37 字段 / 12 屏 | **不变** |
| 台账 | 183 全闭 | **185 全闭**（B1 判据块作用域、B2 BAR-19 锚点失效，均当场关） |
| 设计过程 | 69 条 | **72 条**（本段 3 条） |
| 门禁 | 11 道全绿 | **11 道全绿** |
| kb | 558 块 | **566 块**（+规格卡 7 块 + E126 1 块） |
| 度量 | H 0.3752 / d 4.1 | **H = 0.3747 healthy / d = 4.13 / loopValue = 0.7405** |

## 6. 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | 首版把 M2-BA 的 `checks += [...]` 块嵌在 M2-AZ 检查块之后（`main` 前段），而 `mov_pix`/`mov_p` 在约 600 行后才赋值 → `UnboundLocalError`，`check_paint` rc=1、`check_skip` S1 红（rc=3） | `UnboundLocalError: cannot access local variable 'mov_pix' ...`；把块移到 `checks` 末尾（`is_skipped` 之前）后 `TOTAL 152 项 红 0 skip 0`、S1 `[SKIP]=63` 绿 | 判据的「计算段」与「汇总段」分开：计算在前、`checks +=` 在后；记入台账 minor 当场关 |
| B2 | M2-BA 把 `paintAll` 重构为 `paintGroup`，旧变异 BAR-19 锚点仍指向重构前的四行内联顺序 → 全量 `mut_bar` 在 BAR-19 处 `assert` 中断、残留 `.csiv/_mut.lock` | `AssertionError: BAR-19 锚点不唯一/不在`；锚点改到 `paintGroup` 函数体（语义不变）、清锁后全量 **23/23**、restore-check 双绿 | 重构被变异锚定的代码时同一改动更新锚点；异常退出后清 `.csiv/_mut.lock`；记入台账 minor 当场关 |

## 7. 可信基

- **M2-AA §7 已知代价 → 收**：遮罩下的 Tabs 指示条/ScrollView 滚动条现在与所在盒同层被蒙灰；
  Dialog 内的后置层保持在遮罩之上；两侧各判一次（P142/P143 指示条、P144/P145 滚动条），
  四条变异各只红一条（BAR-20..23）。
- **仍可信的边界**：判据只覆盖「一个遮罩 Dialog + 左右留边可见带」这一形状；多遮罩不叠 alpha 的规则不变；
  遮罩 alpha/色常量仍绑定 M2-W 的 (17,24,39)/0.45（两侧同源）。
- **CUI 借鉴**：CUI 0.9.5 的浮层/后置内容与遮挡层同一次提交的层序思想（`docs/CUI-借鉴笔记.md`）；
  CUI 的 Element 增量内核 / 语义树 / 焦点 / Lazy / 设计令牌未采纳，理由与触发条件同笔记 §四。
- **不变的事实**：契约 1.35.0 / 37 字段 / 12 屏语料零变化；R1 已由 ADR-009 拍板为宿主绘制；
  真窗口 / 60 fps / 字体 / 图片解码 / 多模型 A/B / SSE 半行分块 / MoonBit 侧变异仍在 §11。
