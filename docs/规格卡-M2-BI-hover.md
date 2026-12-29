# 规格卡 M2-BI：悬停态（`hover` 段 v8 + 第 39 盒字段 `hv` + 两侧 1px `#94a3b8` 悬停环）

> 阶段：M2-BI ｜ 契约：**1.41.0 → 1.42.0**（盒 38 → **39** 字段、`dispatchRules` 49 → **51**；导出 13 / 语义 15 / 错误码 10 / 12 屏不变）
> 目标一句话：给宿主一个能表达「指针正悬停谁」的状态段与一个盒字段——`hover=<id>`（v8，单 id，与 focus 同族、**库不归一**）+
> 第 39 字段 `hv`（可悬停 == 可聚焦 == 语义 actions 非空，单一真源）——两侧后端画 1 逻辑像素 `#94a3b8` 内描边悬停环
> （盒/选中环之后、**焦点环之前**）；悬停不改几何、不改 `fo`、不进语义树。

## §1 起点与查证

- 诚实边界（`设计概要.md` §11）明写「**悬停仍无**」；M2-X（Close 叉）写「**不画 hover**：两侧都没有指针状态机」——
  当时缺的不是画法，而是「宿主把指针状态告诉库」的那一段状态。
- 已有部件（本段全部复用，不另造一套）：
  - **M2-Q `drag` 段**：宿主 pointermove 时反复写同一个 state 段（瞬态），库按它折值；证明「指针中间态走 state」可行。
  - **M2-BD `focus` 段（v7）**：与 `hidden/selected/…` 不同，focus 不在 `UiState` 里，而是落在 `unknown` 段原样保留、
    由 `parse_focus`/`with_focus` 读写；可聚焦 == 语义 actions 非空（`sem_from_boxes` 单一真源）。
  - **M2-BE 第 38 字段 `fo` + 两侧 2px INK 焦点环**：`mark_focus`、`drawFocus`/`paint_focus`、check_api 46e（两侧源码同源审计）、
    check_paint P146/P147（canvas/Pillow 各判一次，含反向守卫）。
  - `lumen_hittest(source, x, y)` 让宿主能把 pointermove 的坐标换成盒 id，再把 `hover=<id>` 写进 state。
  - M2-BH 的 canvas compat 只影响 Obscura 轨；Chrome 计分轨 154 项在本段只 +2（P148/P149），不动任何既有像素。
- **为什么是现在**：交互的键盘半边（焦点/焦点环/模态圈/方向键）已经收口；指针半边只有点击与拖拽，缺一个最基础的
  「悬停反馈」。它的形状与 M2-BE 完全同型（一个状态源 → 一个纯视图位 → 两个后端同画 → 一组像素判据），
  不需要新导出、不需要新动词、不改几何——是这个阶段成本最低、收益最直接的一步。

## §2 决断

**D1 状态串 v8：新增 `hover=<id>` 段（单 id，与 focus 同族，库不归一）。**
- 单 id 而不是集合：指针是一个点，至多悬停一个盒。
- 解析口径与 focus 完全一致：只认精确键名 `hover`；值按逗号列表拆、**先到者赢**；重复段先到者赢；空值等于空串。
- **库不归一这一段的写法**：宿主 pointermove 时反复改写/删除它（段在不在即「有没有悬停」），
  `parse_state` 把它当未知段原样保留、`encode_state` 时接在 `drag` 之后；规范顺序 **hover 在 focus 前**（`with_focus` 会把 focus 追加在未知段末尾）。
- 旧状态串不含 `hover` 时逐字节不变；未知段不丢。

**D2 第 39 盒字段 `hv`（Bool，末尾，接在 `fo` 后）：hover 段的纯投影。**
- `hv = (hover != "" && b.id == hover && 可悬停)`。
- **可悬停 == 可聚焦 == 语义 actions 非空**（单一真源 `sem_from_boxes(nodes, boxes, "")` 的 `actions.length() > 0`）：
  禁用（`!en`）/加载中（`ld`）/没写 `on_tap` 的 Button/Slider/无 `on_close` 的 Close/Text/Column/被隐藏（不在盒表）/不存在 的
  hover **一个都不标**；悬停与焦点标示的永远是同一批控件，两份谓词不会各自漂。
- 无效/过期的 hover id 不虚报 `hv`，但**状态串里的段保留**（宿主的账，库不替宿主删）。
- 纯视图位：**不改几何**（E86：`x/y/w/h` 与无悬停时逐值相同），也不改 `fo`（焦点环与悬停环各读各的，可同盒可分行）。

**D3 四个入口都标 `hv`：`render` / `dispatch` / `input` / `key`。**
- `lumen_render` 初态无 hover → 整屏 `hv:false`。
- `dispatch`（命中/未命中/blocked 各分支）与 `input` 按各自 state 的 `hover` 段标；
- `key` 归一 focus 段，但 `hover` 段原样保留并照样投影（键操作不改指针状态）。

**D4 两侧绘制：1 逻辑像素 `#94a3b8` 内描边悬停环，画在焦点环之前。**
- 常量两侧同名同值：JS `HOVER_RING = '#94a3b8', HOVER_W = 1`；Pillow `HOVER_RING = (148, 163, 184)`、`HOVER_W = 1`。
- 画法与焦点环同四段矩形（**直角内描边**——圆角栅格化在 canvas 抗锯齿与 Pillow 无抗锯齿上必然分叉，E95）；
  受同一 `clipRectOf`/`clip_rect` 链约束；序：`drawBox → drawHover → drawFocus → overlayTabs → overlayBars`
  （Pillow：盒/选中环之后、`paint_hover → paint_focus`、后置层之前）。
- 焦点与悬停同盒时：焦点环（2px INK）后画、盖住同一边的悬停环（**有焦点时焦点环优先**）。

**D5 语义树不动。** `lumen_semantics` 仍 15 字段；不新增 `hovered`（悬停是瞬态指针状态，不是可访问性状态）；
`focused` 只看 `focus` 段，`hover` 不会让任何节点 `focused`。

**D6 契约 1.41.0 → 1.42.0。**
- `apiVersion` 1.42.0；`note` 顶部 1.42.0 段；`renderShape.boxes` 模板 `...,barH,fo,hv}` 并追加第 39 字段说明；
  `renderShape.state`/`dispatchShape.state`/`keyShape.state` 文案 v7 → v8；`keyShape.boxes` 38 → 39 字段；
  `chartShape`/`richShape` 文案 39 字段；`dispatchRules` 49 → **51**（+「状态串 v8：+hover 段」、+「盒字段 hv 是 hover 段的投影」）；
  `keyRules` 仍 10（第 1 条补一句：v8 的 hover 段同样原样保留、key 不改它）。
- 导出仍 13 / 语义仍 15 字段 / 错误码仍 10 / 12 屏语料不变（零语料改动）。

**D7 不做。**
- 不做 pressed/active 态（没有按下状态段；hover ≠ 按下）；
- 不做多 id 悬停集合、不做 hover 的动画/过渡、不做 hover 的语义树字段；
- 不改 dispatch 动词、不改 drag 段、不改既有 154 项像素判据的阈值。

## §3 契约

| 项 | 前（1.41.0） | 后（1.42.0） |
| :--- | :--- | :--- |
| `apiVersion` | 1.41.0 | **1.42.0** |
| 导出 | 13 | **13 不变** |
| 盒字段 | 38（末位 `fo`） | **39（末位 `hv`，接在 `fo` 后）** |
| `dispatchRules` | 49 | **51**（+v8 hover 段、+hv 投影） |
| `keyRules` | 10 | **10 不变** |
| 语义节点字段 | 15 | **15 不变** |
| 错误码 / 12 屏语料 | 10 / 102 盒 | **不变** |
| 几何 / 既有像素 | — | **不变**（新增 P148/P149 两条） |

## §4 预置判据

### 4.1 单测（根包 S59–S61 + cmd/api M2BI-1..3）

| # | 位置 | 判什么 |
| :--- | :--- | :--- |
| S59 | 根包 | `parse_hover`：空串 / 单 id / 逗号列表先到者赢 / 重复段先到者赢 / `hover=` 空 / `focus` 在前仍认 / 旧 v7 串不变 / hover 段留在 `unknown`、encode 后仍在（drag 之后） |
| S60 | 根包 | `hv` 只标可悬停的 hover id：go/cb/t1/name 标；off(禁用)/busy(loading)/dead(无 on_tap)/title(Text)/ghost(不存在)/hidden 全不标且 hover 段保留；`dispatch`/`input`/`key` 都标都保留；`key` 归一后 `hover=go;focus=go`；fo 与 hv 可同盒也可分行 |
| S61 | 根包 | 纯视图位：同 state 有无 hover 除 `hv` 外逐字段相同；JSON `barH,fo,hv` 收尾且 `hv:true` 恰 1 个；语义 `focused` 不受 hover 影响、不新增字段 |
| M2BI-1 | cmd/api | 1.42.0；render 全 `hv:false`；dispatch `hover=cb` 唯一 `hv:true` 且 `"barH":0,"fo":false,"hv":true`；未命中 state 原样保留 hover 段 |
| M2BI-2 | cmd/api | 可悬停==可聚焦：off/busy/dead/title/ghost 全 0；go/name 各 1；`input` 保留并投影；`key` 输出 `state` 为 `disabled=off;hover=go;focus=go`；`focus=go;hover=go` 同盒 `fo`/`hv` 都 true |
| M2BI-3 | cmd/api | hv 纯视图位：hover 与 focus 两种 state 的盒表归一 `fo/hv` 后逐字节相同；语义 `focused` 不因 hover 变 true；空源/坏源不崩 |

### 4.2 门禁（check_api §49a–f + check_paint P148/P149 + check_skip）

| # | 判什么 | 反向守卫 |
| :--- | :--- | :--- |
| 49a | 契约 1.42.0：盒 39 字段末位 `hv`（fo 后）、模板含 `bar,barY,barH,fo,hv}`、`dispatchRules` 51（含 hover 两条）、`keyRules` 10、13 导出 | 只改代码不改契约 / 版本漂 |
| 49b | `hv` 投影：render 全 false；go/cb/t1/name 唯一 hv；off/busy/dead/title/ghost/hidden 全不标 | 不管可不可悬停都标（BI-2）/ 不认 hover 段（BI-1） |
| 49c | 保留与并行：dispatch/input/key 都保留 hover 段；key 归一后 `hover=go;focus=go`；fo/hv 同盒与分行均可 | key 把 hover 洗掉 / 覆盖 fo |
| 49d | 纯视图位：剥 `fo/hv` 后与 render 逐字节同；语义无 `hv/hovered` 键、`focused` 不受 hover 影响 | 悬停改几何 / 混进语义树 |
| 49e | 两侧源码同源：`HOVER_RING` 同 RGB（`#94a3b8` = 148,163,184）、`HOVER_W=1`、`drawHover`/`paint_hover` 存在且序在焦点环之前 | 只改一侧 / 常量漂 / 悬停环盖焦点环 |
| 49f | 12 屏语料：render 全 `hv:false`；每屏 `hover=<首个可聚焦 id>` 恰好唯一 hv 且剥 `fo/hv` 后几何不变 | 语料回归 |
| P148 | canvas 悬停环：环顶/环左 = `#94a3b8`；内侧与未悬停 other 顶边远离 `#94a3b8`（反向：全盒画环会红） | drawHover 可见性 / 颜色错 |
| P149 | Pillow 同盒表同判（同一份 HOVER 盒表出图、同 4 个逻辑点） | 只改 canvas 一侧 |
| check_skip | S1/S1b 基线 65 → **67**（P148/P149 读自 canvas_kind 的 HOVER 样本，同样依赖 chrome） | 新判据没接进 skip 协议 |

`check_paint` 总数 154 → **156**（+P148/P149）；Chrome 计分轨 `TOTAL 156 项，红 0，skip 0`；
Podman/Obscura 轨（M2-BH A′）与 Chrome 轨的既有 154 项逐字节不变（悬停只加 `hv:false` 字段，不画时零像素变化）。

### 4.3 变异（`.csiv/mut_bi.py`，4 刀）

| 变异 | 改法 | 预期抓它的门 |
| :--- | :--- | :--- |
| BI-1 parse_hover 恒空 | `hover.mbt` 的条件加 `false &&` | check_api 49b |
| BI-2 hv 不管可不可悬停都标 | `layout.mbt` `mark_hover`：`ok &&` → `hover != "" &&` | check_api 49b |
| BI-3 canvas 悬停环画成白色 | `lumen_canvas.js` `drawHover`：`fillStyle = HOVER_RING` → `'#ffffff'` | check_paint P148（`[FAIL] M2-BI canvas`） |
| BI-4 Pillow 悬停环顶段画白 | `paint_layout.py` `draw_hover` 第一段 `fill=HOVER_RING` → `WHITE` | check_paint P149（`[FAIL] M2-BI Pillow`） |

## §5 顺序口径

1. `layout.mbt`：`Box.hv` + `layout_json` 尾字段 + `mark_hover`（与 `mark_focus` 同口径）→ 2. `hover.mbt`：`parse_hover` →
3. `event.mbt`/`input.mbt`/`focus.mbt` 四个入口接上 `mark_hover(..., parse_hover(...))` → 4. `api.mbt` 1.42.0 + 契约 JSON →
5. `lumen_canvas.js` `drawHover` + `paint_layout.py` `paint_hover`（焦点环之前） → 6. 单测 S59–S61 / M2BI-1..3 →
7. check_api 版本/字段数更新 + §49a–f → 8. check_paint HOVER 样本 + P148/P149；check_skip 基线 67 →
9. 变异 `mut_bi` 4/4 → 10. 门禁 12 道 → 验收图 `bar17_accept.png` → 11. 文档/台账/设计过程/度量/提交/推送/csiv 复评。

## §6 实现清单

1. `probe/lumen-moon/hover.mbt`（新）：`parse_hover(state)`；口径注释。
2. `probe/lumen-moon/layout.mbt`：`Box.hv`（第 39 字段）；`layout_json` 追加 `"hv"`；`mark_hover(nodes, boxes, hover)`（复用 `sem_from_boxes`）；各 `Box` 复制点带 `hv`；`chart.mbt`/`rich.mbt`/`scroll.mbt` 的构造点补 `hv:false`/`hv: b.hv`。
3. `probe/lumen-moon/event.mbt`（dispatch 两处）、`input.mbt`、`focus.mbt`（key 各返回分支）：`mark_hover(...)` 投影。
4. `probe/lumen-moon/cmd/api/api.mbt`：`API_VERSION = "1.42.0"` + 1.42.0 段注释。
5. `schema/api-contract.json`：apiVersion/note/renderShape.state+boxes/dispatchShape.state/dispatchRules（+2）/keyShape/keyRules 第 1 条/chartShape/richShape 文案。
6. `assets/render/lumen_canvas.js`：`HOVER_RING`/`HOVER_W` 常量 + `drawHover` + `paintGroup` 序（`drawHover → drawFocus`）。
7. `tools/paint_layout.py`：`HOVER_RING`/`HOVER_W` 常量 + `draw_hover`/`paint_hover` + `render()` 序（`paint_hover → paint_focus`）。
8. `tools/check_api.mjs`：`BOX_FIELD_COUNT` 39、版本字面量 1.42.0、字段尾序三处、`dispatchRules` 51、`keyShape` 注记、新增 §49a–f；`tools/check_paint.py`：`HOVER_SRC`/`HOVER_SPECS` + `hov_pl`/`hov_ok` + P148/P149 + skip 前缀 `M2-BI `；`tools/check_skip.py`：`SKIP_BASE = 67`。
9. 测试：`probe/lumen-moon/m2bi_wbtest.mbt`（S59–S61）、`probe/lumen-moon/cmd/api/m2bi_wbtest.mbt`（M2BI-1..3）；旧测试版本断言 1.41.0 → 1.42.0（m2be/m2bf/m2bg）。
10. `.csiv/mut_bi.py` + `mut_bi_result.json`；`.csiv/bar17_accept.html` + `assets/render/bar17_accept.png`（`_shot_bi.py`）；`_finish_bi.py` + `run_m2bi_finish.bat`。
11. 文档：本文 + `docs/准出判据.md` **E134** + `设计概要.md` §13BF + `probe/lumen-moon/README.md` M2-BI 段 + `.csiv/obs_bi.json` + `.csiv/layers.json` 注。

## §7 本轮不做

- 不做 pressed/active/hover 动画；不做多 id hover 集合；不做 hover 语义字段（不新增 `hovered`）。
- 不改 dispatch 动词、不改 drag 段、不改焦点/键盘行为（keyRules 仍 10）。
- 不做圆角悬停环（E95：两侧栅格化必然分叉）；不改任何既有 154 项像素阈值。
- 不碰 Obscura/Podman 轨的 A′ 期望（M2-BH：12 SKIP 仍 12 SKIP）。

## §8 撞红与回填

**实测环境**：moon 工具链 + Chrome（check_paint 计分轨）；无新依赖、无新镜像。

### 8.1 起点

`hover.mbt` / `Box.hv` / `mark_hover` / `drawHover` / `paint_hover` / §49 / P148–P149 尚不存在时：
根包 S59 找不到 `parse_hover`、check_api §49 直接红、check_paint 无 HOVER 样本。

### 8.2 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | 新增根包测试 S60 首版断言把 hidden+disabled+hover 同时存在时的 state 段序写反（期望 `disabled=off;hidden=go;hover=go`，实际 encode 规范序 `hidden=go;disabled=off;hover=go`） | `moon test` 386/387、1 红 | 改期望为规范序（产品代码零改动）；记台账 minor 当场关闭（192 → 193 全闭） |
| B2 | `check_api` §49f 初版给语料屏的 dispatch 没带 render 的 state（漏了 selected/disabled 等），`09_tabs` 的「几何剥 fo/hv 不变」对比误红（`49f 语料问题：09_tabs:geom`） | dev 自检 344 PASS / 1 FAIL | 改成 `st = r.state + ';hover=' + id` 后 345 PASS（纯判据 bug，自检期当场修，产品代码未改） |

## §9 收口读数（以 `.csiv/_finish_bi.log` / `metrics.json` 为准）

| 项 | 前（M2-BH） | 后（M2-BI） |
| :--- | :--- | :--- |
| 契约 | 1.41.0（盒 38 / 规则 49） | **1.42.0**（盒 **39** 字段末位 `hv`；`dispatchRules` **51**；导出 13 / 语义 15 / keyRules 10 / 错误码 10 / 12 屏不变） |
| `moon test` / `cmd/api` | 381 / 103 | **387 / 106**（+S59–S61、M2BI-1..3） |
| `check_api` / `check_paint` | 339 / 154 | **345 / 156**（+§49a–f、+P148/P149，红 0 skip 0） |
| `check_skip` | 6 项（基线 65） | **6 项**（基线 **67**，S1/S1b 各 67 SKIP） |
| `mut_bi` | — | **4/4 CAUGHT**（BI-1..4） |
| gate | 12 道全绿 | **12 道全绿** |
| 台账 / 设计过程 | 192 全闭 / 90 | **193 全闭 / 93** |
| kb | 624 | 由 `gen_agent.py --rebuild` 重建（规格卡 + E134） |
| 验收图 | — | `assets/render/bar17_accept.png` |

