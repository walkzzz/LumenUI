# 规格卡 M2-BJ：按下态（`press` 段 v9 + 第 40 盒字段 `pr` + 两侧 2px `#475569` 按下环）

> 阶段：M2-BJ ｜ 契约：**1.42.0 → 1.43.0**（盒 39 → **40** 字段、`dispatchRules` 51 → **53**；导出 13 / 语义 15 / `keyRules` 10 / 错误码 10 / 12 屏不变）
> 目标一句话：补齐指针交互的最后一个瞬态——宿主在 pointerdown 时写 `press=<id>`（v9，单 id，与 focus/hover 同族、**库不归一**），
> 库把它投影成第 40 盒字段 `pr`（可与 `hv` 同盒共存，共用同一份「可交互 == 语义 actions 非空」真源）——两侧后端画 2 逻辑像素
> `#475569` 内描边按下环（悬停环之后、焦点环之前）；按下不改几何、不改 `fo`/`hv`、不进语义树、不参与 dispatch 拦截。

## §1 起点与查证

- 上一段（M2-BI）在 §2 D7 明确写下「**不做 pressed/active 态**（没有按下状态段；hover ≠ 按下）」；
  §11 诚实边界的交互行现在把 hover 标为已有，却仍没有「指针按下谁」的状态。按下的缺不是画法，是**宿主把 pointerdown/up 告诉库的那一段状态**。
- 已有部件（本段全部复用，不另造一套）：
  - **M2-BI `hover` 段（v8）+ `hv` 第 39 字段 + 两侧 1px 悬停环**：同族先例——单 id、精确键名、逗号列表先到者赢、重复段先到者赢、
    库不归一、原样留在 `unknown`、encode 接在 drag 之后；`mark_hover` 用 `sem_from_boxes` 的 actions 做单一真源。
  - **M2-BE 焦点环**：`mark_focus`、`drawFocus`/`paint_focus`、2px 内描边与同一 clip 链；check_api 46e 两侧源码同源、check_paint P146/P147 像素判据。
  - `lumen_hittest(source, x, y)` 让宿主把 pointerdown 的坐标换成盒 id，再把 `press=<id>` 写进 state（pointerup/cancel 删掉该段）。
  - 零语料改动、零导出改动、零新动词；Chrome 计分轨只 +2 条判据（P150/P151），既有 156 项逐字节不变（无按下时不画环）。
- **为什么是现在**：交互的键盘半边（焦点/焦点环/模态圈/方向键）与指针悬停半边都已收口；指针还有最后一块瞬态「按下」。
  它与 M2-BI 完全同型（一个状态源 → 一个纯视图位 → 两个后端同画 → 一组像素判据），没有新导出、没有新动词、不改几何、不改 dispatch。

## §2 决断

**D1 状态串 v9：新增 `press=<id>` 段（单 id，与 focus/hover 同族，库不归一）。**
- 单 id 而不是集合：指针一次只可能按下至多一个盒。
- 解析口径与 focus/hover 完全一致：只认精确键名 `press`；值按逗号列表拆、**先到者赢**；重复段先到者赢；空值等于空串。
- **库不归一这一段的写法**：宿主 pointerdown 写 `press=<id>`、pointerup/cancel 删段；`parse_state` 把它当未知段原样保留、
  `encode_state` 时接在 `drag` 之后；规范顺序 **hover → press → focus**（`with_focus` 把 focus 追加在未知段末尾，所以 key 归一后 focus 总在最后）。
- 旧状态串不含 `press` 时逐字节不变；未知段不丢。

**D2 第 40 盒字段 `pr`（Bool，末尾，接在 `hv` 后）：press 段的纯投影。**
- `pr = (press != "" && b.id == press && 可按下)`。
- **可按下 == 可悬停 == 可聚焦 == 语义 actions 非空**（单一真源 `sem_from_boxes(nodes, boxes, "")` 的 `actions.length() > 0`）：
  禁用（`!en`）/加载中（`ld`）/没写 `on_tap` 的 Button/Slider/无 `on_close` 的 Close/Text/Column/被隐藏（不在盒表）/不存在 的
  press **一个都不标**；`pr`/`hv`/`fo` 共用一个谓词，三份视图位不会各自漂。
- 无效/过期的 press id 不虚报 `pr`，但**状态串里的段保留**（宿主的账，库不替宿主删）。
- 纯视图位：**不改几何**（E86：`x/y/w/h` 与无按下时逐值相同），不改 `fo`/`hv`（焦点环/悬停环/按下环各读各的，可同盒可分行）。

**D3 四个入口都标 `pr`：`render` / `dispatch` / `input` / `key`。**
- `lumen_render` 初态无 press → 整屏 `pr:false`。
- `dispatch`（命中/未命中/blocked 各分支）与 `input` 按各自 state 的 `press` 段标；
- `key` 归一 focus 段，但 `press` 段原样保留并照样投影（键操作不改指针状态）。

**D4 两侧绘制：2 逻辑像素 `#475569` 内描边按下环，画在悬停环之后、焦点环之前。**
- 常量两侧同名同值：JS `PRESS_RING = '#475569', PRESS_W = 2`；Pillow `PRESS_RING = (71, 85, 105)`、`PRESS_W = 2`。
- 画法与焦点环/悬停环同四段矩形（**直角内描边**——圆角栅格化在 canvas 抗锯齿与 Pillow 无抗锯齿上必然分叉，E95）；
  受同一 `clipRectOf`/`clip_rect` 链约束；序：`drawBox → drawHover → drawPress → drawFocus → overlayTabs → overlayBars`
  （Pillow：盒/选中环之后、`paint_hover → paint_press → paint_focus`、后置层之前）。
- 同盒并存时的层序：悬停环 1px `#94a3b8` 先画，按下环 2px `#475569` 后画并盖住悬停环（按下比悬停更"重"）；
  焦点环 2px INK 最后画并盖住按下环（**有焦点时焦点环优先**）。三条环各自只读自己的视图位。

**D5 语义树不动。** `lumen_semantics` 仍 15 字段；不新增 `pressed`（按下是瞬态指针状态，不是可访问性状态）；
`focused` 只看 `focus` 段，`press`/`hover` 不会让任何节点 `focused`。

**D6 契约 1.42.0 → 1.43.0。**
- `apiVersion` 1.43.0；`note` 顶部 1.43.0 段；`renderShape.boxes` 模板 `...,barH,fo,hv,pr}` 并追加第 40 字段说明；
  `renderShape.state`/`dispatchShape.state`/`keyShape.state` 文案 v8 → v9；`keyShape.boxes` 39 → 40 字段；
  `chartShape`/`richShape` 文案 40 字段；`dispatchRules` 51 → **53**（+「状态串 v9：+press 段」、+「盒字段 pr 是 press 段的投影」）；
  `keyRules` 仍 10（第 1 条补一句：v9 的 press 段同样原样保留、key 不改它）。
- 导出仍 13 / 语义仍 15 字段 / 错误码仍 10 / 12 屏语料不变（零语料改动）。

**D7 不做。**
- 不做长按（`on_long_press` 没有声明字段）、不做 pressed 动画/过渡、不做多 id 按下集合、不做按下语义字段；
- 按下**不参与** dispatch 拦截或激活（是否在 pointerup 后派发点击是宿主的事；库只投影、不归一、不替宿主删段）；
- 不改 dispatch 动词、不改 drag/focus/hover 段、不改焦点/键盘行为、不改既有 156 项像素判据的阈值。

## §3 契约

| 项 | 前（1.42.0） | 后（1.43.0） |
| :--- | :--- | :--- |
| `apiVersion` | 1.42.0 | **1.43.0** |
| 导出 | 13 | **13 不变** |
| 盒字段 | 39（末位 `hv`） | **40（末位 `pr`，接在 `hv` 后）** |
| `dispatchRules` | 51 | **53**（+v9 press 段、+pr 投影） |
| `keyRules` | 10 | **10 不变** |
| 语义节点字段 | 15 | **15 不变** |
| 错误码 / 12 屏语料 | 10 / 102 盒 | **不变** |
| 几何 / 既有像素 | — | **不变**（新增 P150/P151 两条） |

## §4 预置判据

### 4.1 单测（根包 S62–S64 + cmd/api M2BJ-1..3）

| # | 位置 | 判什么 |
| :--- | :--- | :--- |
| S62 | 根包 | `parse_press`：空串 / 单 id / 逗号列表先到者赢 / 重复段先到者赢 / `press=` 空 / `hover`/`focus` 在前仍认 / 旧 v8 串不变 / press 段留在 `unknown`、encode 后仍在（drag 之后、hover 之后） |
| S63 | 根包 | `pr` 只标可按下（与 `hv`/`fo` 同真源）的 press id：go/cb/t1/name 标；off(禁用)/busy(loading)/dead(无 on_tap)/title(Text)/ghost(不存在)/hidden 全不标且 press 段保留；`dispatch`/`input`/`key` 都标都保留；key 归一后 `disabled=off;hover=go;press=go;focus=go`；fo/hv/pr 可同盒也可分行 |
| S64 | 根包 | 纯视图位：同 state 有无 press 除 `pr` 外逐字段相同；JSON `barH,fo,hv,pr` 收尾且 `pr:true` 恰 1 个；语义 `focused` 不受 press 影响、不新增字段 |
| M2BJ-1 | cmd/api | 1.43.0；render 全 `pr:false`；dispatch `press=cb` 唯一 `pr:true` 且 `"barH":0,"fo":false,"hv":false,"pr":true`；未命中 state 原样保留 press 段 |
| M2BJ-2 | cmd/api | 可按下==可悬停==可聚焦：off/busy/dead/title/ghost 全 0；go/name 各 1；`input` 保留并投影；`key` 输出 `state` 为 `disabled=off;hover=go;press=go;focus=go`；`focus=go;hover=go;press=go` 同盒 `fo`/`hv`/`pr` 都 true |
| M2BJ-3 | cmd/api | `pr` 纯视图位：press 与 focus 两种 state 的盒表归一 `fo/hv/pr` 后逐字节相同；语义 `focused` 不因 press 变 true；空源/坏源不崩 |

### 4.2 门禁（check_api §50a–f + check_paint P150/P151 + check_skip）

| # | 判什么 | 反向守卫 |
| :--- | :--- | :--- |
| 50a | 契约 1.43.0：盒 40 字段末位 `pr`（hv 后）、模板含 `bar,barY,barH,fo,hv,pr}`、`dispatchRules` 53（含 press 两条）、`keyRules` 10、13 导出 | 只改代码不改契约 / 版本漂 |
| 50b | `pr` 投影：render 全 false；go/cb/t1/name 唯一 pr；off/busy/dead/title/ghost/hidden 全不标；`press` 与 `hover` 可分别标不同盒或同盒 | 不管可不可按下都标（BJ-2）/ 不认 press 段（BJ-1） |
| 50c | 保留与并行：dispatch/input/key 都保留 press 段；key 归一后 `hover=go;press=go;focus=go`；fo/hv/pr 同盒与分行均可 | key 把 press 洗掉 / 覆盖 fo/hv |
| 50d | 纯视图位：剥 `fo/hv/pr` 后与 render 逐字节同；语义无 `pr/pressed` 键、`focused` 不受 press 影响 | 按下改几何 / 混进语义树 |
| 50e | 两侧源码同源：`PRESS_RING` 同 RGB（`#475569` = 71,85,105）、`PRESS_W=2`、`drawPress`/`paint_press` 存在且序在悬停环之后、焦点环之前 | 只改一侧 / 常量漂 / 按下环盖焦点环 / 悬停环盖按下环 |
| 50f | 12 屏语料：render 全 `pr:false`；每屏 `press=<首个可聚焦 id>` 恰好唯一 pr 且剥 `fo/hv/pr` 后几何不变 | 语料回归 |
| P150 | canvas 按下环：环顶 1/2 行与环左 = `#475569`（2px 宽）；内侧与未按下 other 顶边远离 `#475569`（反向：全盒画环会红）；样本带 `hover=go;press=go`，环顶必须按下色而不是悬停色（序：悬停先、按下后） | drawPress 可见性 / 颜色错 / 宽度 1px / 序错 |
| P151 | Pillow 同盒表同判（同一份 PRESS 盒表出图、同 5 个逻辑点） | 只改 canvas 一侧 |
| check_skip | S1/S1b 基线 67 → **69**（P150/P151 读自 canvas_kind 的 PRESS 样本，同样依赖 chrome） | 新判据没接进 skip 协议 |

`check_paint` 总数 156 → **158**（+P150/P151）；Chrome 计分轨 `TOTAL 158 项，红 0，skip 0`；
既有 156 项逐字节不变（无按下时不画环，盒表只多一个 `pr:false` 字段）。

### 4.3 变异（`.csiv/mut_bj.py`，4 刀）

| 变异 | 改法 | 预期抓它的门 |
| :--- | :--- | :--- |
| BJ-1 parse_press 恒空 | `press.mbt` 的条件加 `false &&` | check_api 50b |
| BJ-2 pr 不管可不可按下都标 | `layout.mbt` `mark_press`：`ok &&` → `press != "" &&` | check_api 50b |
| BJ-3 canvas 按下环画成白色 | `lumen_canvas.js` `drawPress`：`fillStyle = PRESS_RING` → `'#ffffff'` | check_paint P150（`[FAIL] M2-BJ canvas`） |
| BJ-4 Pillow 按下环顶段画白 | `paint_layout.py` `draw_press` 第一段 `fill=PRESS_RING` → `WHITE` | check_paint P151（`[FAIL] M2-BJ Pillow`） |

## §5 顺序口径

1. `layout.mbt`：`Box.pr` + `layout_json` 尾字段 + `mark_press`（与 `mark_hover` 同口径）→ 2. `press.mbt`：`parse_press` →
3. `event.mbt`/`input.mbt`/`focus.mbt` 四个入口接上 `mark_press(..., parse_press(...))` → 4. `api.mbt` 1.43.0 + 契约 JSON →
5. `lumen_canvas.js` `drawPress` + `paint_layout.py` `paint_press`（悬停环之后、焦点环之前） → 6. 单测 S62–S64 / M2BJ-1..3 →
7. check_api 版本/字段数更新 + §50a–f → 8. check_paint PRESS 样本 + P150/P151；check_skip 基线 69 →
9. 变异 `mut_bj` 4/4 → 10. 门禁 12 道 → 验收图 `bar18_accept.png` → 11. 文档/台账/设计过程/度量/提交/推送/csiv 复评。

## §6 实现清单

1. `probe/lumen-moon/press.mbt`（新）：`parse_press(state)`；口径注释。
2. `probe/lumen-moon/layout.mbt`：`Box.pr`（第 40 字段）；`layout_json` 追加 `"pr"`；`mark_press(nodes, boxes, press)`（复用 `sem_from_boxes`）；各 `Box` 复制点带 `pr`；`chart.mbt`/`rich.mbt`/`scroll.mbt` 的构造点补 `pr:false`/`pr: b.pr`。
3. `probe/lumen-moon/event.mbt`（dispatch 两处）、`input.mbt`、`focus.mbt`（key 各返回分支）：`mark_press(...)` 投影。
4. `probe/lumen-moon/cmd/api/api.mbt`：`API_VERSION = "1.43.0"` + 1.43.0 段注释。
5. `schema/api-contract.json`：apiVersion/note/renderShape.state+boxes/dispatchShape.state/dispatchRules（+2）/keyShape/keyRules 第 1 条/chartShape/richShape 文案。
6. `assets/render/lumen_canvas.js`：`PRESS_RING`/`PRESS_W` 常量 + `drawPress` + `paintGroup` 序（`drawHover → drawPress → drawFocus`）。
7. `tools/paint_layout.py`：`PRESS_RING`/`PRESS_W` 常量 + `draw_press`/`paint_press` + `render()` 序（`paint_hover → paint_press → paint_focus`）。
8. `tools/check_api.mjs`：`BOX_FIELD_COUNT` 40、版本字面量 1.43.0、字段尾序、`dispatchRules` 53、`keyShape` 注记、新增 §50a–f；`tools/check_paint.py`：`PRESS_SRC`/`PRESS_SPECS` + `prs_pl`/`prs_ok` + P150/P151 + skip 前缀 `M2-BJ `；`tools/check_skip.py`：`SKIP_BASE = 69`。
9. 测试：`probe/lumen-moon/m2bj_wbtest.mbt`（S62–S64）、`probe/lumen-moon/cmd/api/m2bj_wbtest.mbt`（M2BJ-1..3）；旧测试版本断言 1.42.0 → 1.43.0。
10. `.csiv/mut_bj.py` + `mut_bj_result.json`；`.csiv/bar18_accept.html` + `assets/render/bar18_accept.png`（`_shot_bj.py`）；`_finish_bj.py` + `run_m2bj_finish.bat`。
11. 文档：本文 + `docs/准出判据.md` **E135** + `设计概要.md` §13BG + `probe/lumen-moon/README.md` M2-BJ 段 + `.csiv/obs_bj.json` + `.csiv/layers.json` 注。

## §7 本轮不做

- 不做长按（没有 `on_long_press` 字段）、不做 pressed 动画、不做多 id 按下集合、不做按下语义字段（不新增 `pressed`）。
- 按下不参与 dispatch 拦截/激活/命中；不新增动词；不替宿主删 `press` 段。
- 不改 dispatch 动词、不改 drag/focus/hover 段、不改焦点/键盘行为（keyRules 仍 10）。
- 不做圆角按下环（E95：两侧栅格化必然分叉）；不改任何既有 156 项像素阈值。
- 不碰 Obscura/Podman 轨的 A′ 期望（M2-BH：12 SKIP 仍 12 SKIP）。

## §8 撞红与回填

**实测环境**：moon 工具链 + Chrome（check_paint 计分轨）；无新依赖、无新镜像。

### 8.1 起点

`press.mbt` / `Box.pr` / `mark_press` / `drawPress` / `paint_press` / §50 / P150–P151 尚不存在时：
根包 S62 找不到 `parse_press`、check_api §50 直接红、check_paint 无 PRESS 样本。

### 8.2 偏差

无。首版实现与判据一次通过本地自检（S62–S64 / M2BJ-1..3 / §50a–f / P150–P151），台账未新增问题。

## §9 收口读数（以 `.csiv/_finish_bj.log` / `metrics.json` 为准）

| 项 | 前（M2-BI） | 后（M2-BJ） |
| :--- | :--- | :--- |
| 契约 | 1.42.0（盒 39 / 规则 51） | **1.43.0**（盒 **40** 字段末位 `pr`；`dispatchRules` **53**；导出 13 / 语义 15 / keyRules 10 / 错误码 10 / 12 屏不变） |
| `moon test` / `cmd/api` | 387 / 106 | **393 / 109**（根 284 + api 109；+S62–S64、M2BJ-1..3） |
| `check_api` / `check_paint` | 345 / 156 | **351 / 158**（+§50a–f、+P150/P151，红 0 skip 0） |
| `check_skip` | 6 项（基线 67） | **6 项**（基线 **69**，S1/S1b 各 69 SKIP） |
| `mut_bj` | — | **4/4 CAUGHT**（BJ-1..4；restore_ok=true） |
| gate | 12 道全绿 | **12 道全绿**（红 0 skip 0） |
| 台账 / 设计过程 | 193 全闭 / 93 | **193 全闭 / 99**（本轮 3 条） |
| kb | 634 | **644**（由 `gen_agent.py --rebuild` 重建，rules 15 / kb 644 / 字段 40 / 导出 13 / 错误码 10） |
| 验收图 | `bar17_accept.png` | **`assets/render/bar18_accept.png`**（`.csiv/bar18_accept.html`） |
| 度量 / csiv | H=0.3806 healthy | **H=0.3814 healthy**（p=1、c=1、d=3.73、e=0、tau=0.5622；csiv-runtime `release-readiness` PASS） |
