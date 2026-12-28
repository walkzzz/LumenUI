# 规格卡 M2-BE：焦点环落地（第 38 盒字段 `fo` + 两侧 2px INK 内描边）

**目标一句话**：M2-BD 把「焦点是一段状态（`focus=<id>`）」与无坐标键盘路由做出来了，但**画面看不见焦点**——
盒表没有焦点位、两个绘制后端也不画焦点环，键盘用户不知道「现在按 Enter 会激活谁」。
本段把焦点从「状态/语义」落到「盒表 + 像素」：`renderShape.boxes` 末尾追加第 38 字段
`fo`（Bool，只标「可聚焦且等于 focus id」的盒，与语义树 `focused` 同口径）；
`lumen_canvas.js` 与 `paint_layout.py` 按同一常量画 **2 逻辑像素 INK(#111827) 内描边焦点环**
（盒与选中环之后、后置层之前，受同一 `clip` 链约束）。**契约 1.38.0 → 1.39.0
（盒 37 → 38 字段；导出仍 13 / `dispatchRules` 仍 49 / 错误码仍 10 / 12 屏语料不变）**。
焦点不改几何：`x/y/w/h` 与无焦点时逐值相同，旧 37 字段的键序与值逐项不变。

## 1. 起点实测（1.38.0 代码口径）

1.38.0：`Box` 止于 `barH`（第 37 字段），`lumen_render` 的 12 屏 102 盒无焦点位；
`lumen_key` 的回包只有 `focus` 字符串，宿主拿不到「哪个盒该画焦点环」；`lumen_canvas.js` 的 `drawBox`
只有 `drawSel`（选中环 3px `#4f46e5`），`paint_layout.py` 只有 `draw_sel`——焦点环不存在。
M2-BD 的 `lumen_semantics` 有 `focused`，但绘制层只吃盒表，不吃语义树。

落地后实测（拒绝前的真实读数）：
- 根包 S51/S52、cmd/api M2BE-1/2 全绿（`moon test` 365 → **369**、`cmd/api` 95 → **97**）；
- `check_api` 311 → **327** PASS（§46 a–f 六条；`BOX_FIELD_COUNT` 37 → 38）；
- `check_paint` 152 → **154**（P146/P147）：canvas `ring_top=[17,24,39]`、`ring_left=[17,24,39]`、`inner=[255,255,255]`、
  `other_top=[255,255,255]`；Pillow `ring_top=(17,24,39)`、`ring_left=(17,24,39)`、`inner=(248,250,252)`、
  `other_top=(248,250,252)`——环顶/环左为 INK，内侧与未聚焦兄弟远离 INK。
- `check_skip` 的 `SKIP_BASE` 63 → **65**（P146/P147 依赖 canvas 采集的 FOCUS 盒表）。
- 首轮补丁偏差见 §6 B1（`check_paint` 的 `checks +=` 列表后多插了一个 `]`，运行前审查修正）。

## 2. 决断

**D1 第 38 盒字段 `fo`（Bool，末尾追加，纯加法）。**
`Box` 加 `fo`；`emit`/Dialog 合成 Close/Chart/Rich 字面量 `fo: false`；`with_bar`/`with_view`/`mark_checked`/
`mark_enabled`/`mark_selected` 五个复制点 `fo: b.fo`；`layout_json` 在 `barH` 之后输出 `,"fo":true|false`。
不改几何（`sizeof` 不读它）；旧 37 字段键序与值逐项不变（46a/46b/S51）。

**D2 口径与语义树 `focused` 完全同源：`mark_focus(nodes, boxes, focus)`。**
只有 `focus != ""` 且语义树里存在 `id == focus 且 actions 非空` 的节点时，该 id 的盒 `fo=true`；
无效/已不可聚焦（disabled/loading/被 hidden/不存在）的焦点一个都不标。`dispatch`（3 个返回点共用/末点）、
`input`、`key`（Tab 移焦、Enter 保留/清空、未知键）的盒表都经 `mark_focus`；`render` 初态 focus 空 → 全 false。
`check_api` 46c 用 7 个 state 逐节点比对盒 `fo` 与语义 `focused`；46d 剥掉 `fo` 后同 state 盒表逐字节相同。

**D3 两侧同一份焦点环语汇：2 逻辑像素 INK(#111827) 内描边四段矩形。**
- canvas：`drawFocus(ctx, b)` 在 `paintGroup` 的 `boxes.forEach(drawBox)` 之后、`overlayTabs/overlayBars` 之前；
  `b.fo !== true || b.vis === false` 不画；有 `clip` 时用 `clipRectOf(b)` 与绘制/命中同一裁剪链裁；
  四段 `fillRect`（上/下/左/右各 2*S 设备像素），色 `INK`。
- Pillow：`FOCUS_W = 2`，`draw_focus`/`paint_focus` 同四段矩形（`SCALE` 2x、`INK=(17,24,39)`）；
  `render` 在 `draw_sel` 之后、Tabs 指示条/滚动条后置层之前调用；`clip_rect` 同样裁剪。
- 顺序与 `drawSel` 同一趟（盒 + 选中环之后、后置层之前）；遮罩分组由 `paintGroup`/`render` 的组趟天然继承。

**D4 判据四层。**
- 根包 `S51`（第 38 字段 fo、四入口都标、旧焦点搬走、无效焦点不虚报、JSON 收尾与 true 计数）、
  `S52`（fo == 语义 focused 逐节点、焦点只改 fo 不改几何）；并修 M2-BD `S49` 的全盒 JSON 对比为几何四量对比；
- `cmd/api` `M2BE-1`（render 全 false、dispatch/key `barH:0,"fo":true` 唯一）、`M2BE-2`（移焦搬走、无效焦点、
  input 保留、语义 focused、空/坏源）；
- `check_api` **§46 a–f**（契约/字段、fo 同源、fo==focused、只改 fo、两侧源码同源、12 屏 102 盒纯加法）；
- `check_paint` **P146/P147**：`FOCUS` 样本（go(12,12,120,44) 带 `focus=go`，other(12,64,120,44) 不带）
  四个逻辑探针：`ring_top(72,13)`/`ring_left(13,34)` = INK，`inner(100,20)`/`other_top(72,65)` 远离 INK（±40）；
  canvas 与 Pillow 各判一次；`check_skip` 基线 63 → 65。

**D5 变异四刀（`.csiv/mut_be.py`）。**
BE-1 canvas 不画焦点环（`drawFocus` 直接 return）；BE-2 Pillow 不画焦点环（`paint_focus` 直接 return）；
BE-3 `mark_focus` 不标 fo（`fo: false`）；BE-4 canvas 所有盒都画环（去掉 `fo` 判断）。
每例：备份 → 改源 →（`.mbt` 才 rebuild js+native + `sync_api --apply`）→ 依次跑 `check_paint` / `check_api`，
任一红 = CAUGHT（先跑 `check_paint`，证明 P146/P147 自己会红）。

**D6 契约 1.38.0 → 1.39.0。**
`renderShape.boxes` 模板 `...,bar,barY,barH,fo}` 并在字段说明追加第 38 字段；`note` 顶部 1.39.0 段；
`keyRules` 第 7 条改为「fo 与 focused 同口径 + 两后端 2px INK 环」；`api.mbt` `API_VERSION` 注释同步；
`check_api` 40a/44a/45a 版本字面量 `1.39.0`、`BOX_FIELD_COUNT 38`、33a/35i/39j/40d/45b/45i 同步；
`gen_agent.py --rebuild` 重建 rules（boxFields 38 / apiVersion 1.39.0）与 kb（590 → 598）。

## 3. 判据与变异

| # | 层 | 断言 |
| :--- | :--- | :--- |
| S51 | 根包 | 第 38 字段 fo；render/view_state 全 false；dispatch `focus=go/cb` 各唯一；disabled `focus=off` 无 fo；Tab 移焦 go→cb；Enter 保留；无效焦点 Enter 清空；`layout_json` 含 `"barH":0,"fo":true` 且 true/false 计数正确 |
| S52 | 根包 | 6 个 state 下语义 `focused` == 盒 `fo` 逐节点；fo 只落在语义节点上；带/不带焦点盒的 id/x/y/w/h/label/vis 逐项相同 |
| M2BE-1/2 | cmd/api | 版本 1.39.0、render `fo:true` 0 个、dispatch/key `barH:0,"fo":true` 唯一；Tab 移焦搬 fo；disabled 焦点无 fo；input 保留 fo；语义 focused 1 个；空/坏源不崩 |
| 46a | check_api | 契约 1.39.0、38 字段末位 fo（barH 后）、模板含 `bar,barY,barH,fo}`、13 导出 / 49 规则 |
| 46b | check_api | render 全 false；dispatch/key 的 fo 恰好一个且 == focus；无效焦点（dead）不虚报 |
| 46c | check_api | 7 个 state × 全部语义节点：盒 fo == 语义 focused（计数也一致） |
| 46d | check_api | 同 state 有无焦点剥掉 fo 后盒表逐字节相同 |
| 46e | check_api | 两侧源码同源：`drawFocus`/`paint_focus`、2px、INK、序在 overlay/后置层之前 |
| 46f | check_api | 12 屏 102 盒 render 全 fo=false、38 字段；12 屏 Tab 后恰好 1 个 fo 且 == focus |
| P146/P147 | 像素 | canvas/Pillow `FOCUS`：`ring_top`/`ring_left`=INK；`inner`/`other_top` 远离 INK；Pillow 同一份盒表同判 |
| BE-1..4 | 变异 | 见下表 |

| 变异 | 结果（实测，见 `.csiv/mut_be_result.json`） |
| :--- | :--- |
| BE-1 canvas 不画焦点环 | CAUGHT（check_paint P146）：canvas `ring_top` 变白、`ring_left` 变白 |
| BE-2 Pillow 不画焦点环 | CAUGHT（check_paint P147）：P146 绿、Pillow `ring_top` 变 `(248,250,252)` |
| BE-3 mark_focus 不标 fo | CAUGHT（check_paint P146）：盒源 fo 恒 false → canvas 环消失 |
| BE-4 所有盒都画环 | CAUGHT（check_paint P146）：`other_top` 变成 INK，反向守卫红 |

## 4. 不做

- **不改焦点状态/键盘路由语义**：仍只认 `Tab`/`Shift+Tab`/`Enter`/`Space`；不做方向键/Escape/Home/End、
  不做 Capture/Target/Bubble 三阶段、不做焦点陷阱/模态焦点圈（M2-BD 边界不变）。
- **不改盒的几何与旧 37 字段**：`fo` 只追加在末尾；`sizeof` 不读它；12 屏 `render` 全 false（46f）。
- **不做圆角焦点环/双色环/偏移外环**：两侧都画直角四段 2px 内描边（圆角会在两侧抗锯齿上分叉，
  判据读不到稳定值；同 M2-AR 的直角理由）。
- **不改语义树字段**：仍是 15 字段（`focused` 已在 M2-BD 落地），本段只让盒表与它对上口径。
- **不加错误码、不改 12 屏语料、不加 MCP 新工具**。

## 5. 读数

| 项 | 前 | 后 |
| :--- | :--- | :--- |
| 契约 | 1.38.0 | **1.39.0**（盒 37 → **38** 字段 `fo`；导出 13 / 49 规则 / 10 错误码 / 12 屏语料不变） |
| `moon test` | 365 | **369**（+S51/S52 与 M2BE-1/2） |
| `moon test -p cmd/api` | 95 | **97**（+M2BE-1/2） |
| `check_api` | 321 | **327**（+§46 a–f） |
| `check_paint` / `check_skip` | 152 / 5（基线 63） | **154 / 5（基线 65）**（+P146/P147） |
| 变异 `mut_be` | 无 | **4/4**（4 刀均 CAUGHT） |
| 台账 | 188 全闭 | **189 全闭**（B1 `check_paint` 早闭合 `]`，当场关） |
| 设计过程 | 81 条 | **84 条**（本段 3 条） |
| 门禁 | 11 道全绿 | **11 道全绿**（pre=170） |
| kb | 590 块 | **598 块**（+规格卡 7 块 + E130 1 块） |
| 度量 | H 0.3754 / d 4.09 | 由 `度量.py` 以 `.csiv/obs_be.json` 重算（值以 `.csiv/metrics.json` 为准） |

## 6. 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | M2-BE 首版补丁在 `tools/check_paint.py` 的 `checks += [...]` 列表后多插了一个 `]`（列表提前闭合；运行前审查发现） | 审查时发现并删掉多余 `]`，无测试跑红 | 记规格卡 §6 B1 与台账（minor 当场关）；`check_paint` 重跑 154 项 0 红；46e 源码审计与 P146/P147 钉住 |

## 7. 可信基

- **E130 立**：焦点环是盒表第 38 字段 `fo` + 两侧 2px INK 内描边——`fo` 与语义 `focused` 同口径
  （可聚焦且等于 focus id，无效焦点不虚报，46c）；焦点不改几何（46d/46f）；两侧同常量同序且受同一 clip 链
  （46e + P146/P147）；`mut_be` 4 刀各打一条判据。
- **仍可信的边界**：只画直角 2px 内描边单色环；无焦点陷阱/三阶段/方向键（M2-BD 边界不变）；
  焦点环在遮罩分组内随组绘制（`paintGroup`/`render` 组趟）；`render` 初态无焦点全 false。
- **CUI 借鉴**：延续 CUI 焦点片段/焦点态可见性的思想（`docs/CUI-借鉴笔记.md` 已更新 M2-BE 说明）；
  三阶段传播/焦点陷阱仍未采纳。
- **不变的事实**：导出 13 / `dispatchRules` 49 / 错误码 10 / 12 屏语料；R1 已由 ADR-009 拍板为宿主绘制；
  真窗口 / 60 fps / 字体实际渲染 / 图片解码 / 多模型 A/B / SSE 半行分块 / MoonBit 侧变异仍在 §11。
