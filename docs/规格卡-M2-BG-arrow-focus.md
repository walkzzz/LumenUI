# 规格卡 M2-BG：方向键焦点导航（空间选焦）

**目标一句话**：M2-BD/M2-BF 已有焦点状态（`focus=<id>`）、Tab 顺序、Enter/Space/Escape 与模态作用域，
但键盘用户只能沿盒表顺序按 Tab 走——**方向键不是已知键**（按了等于没按）。本段让 `lumen_key` 认
`ArrowUp` / `ArrowDown` / `ArrowLeft` / `ArrowRight`：从当前焦点盒按方向在作用域内做空间选焦——
候选 = 作用域内可聚焦节点（不含自身）；盒中心严格越界过滤；`score = 主轴距离 + 2×垂直偏差` 取最小
（并列取垂直偏差小者，再并列取盒表顺序靠前者）；无当前焦点或无合格候选 → handled=false、不改焦点
（方向键不环绕，与 Tab 不同）。**契约 1.40.0 → 1.41.0**（只改 `lumen_key` 可观察行为：`keyRules`
9 → **10** 条；盒仍 38 字段 / 语义仍 15 字段 / 导出仍 13 / `dispatchRules` 仍 49 / 错误码仍 10 /
12 屏语料不变；零像素变化）。

## 1. 起点实测（1.40.0 代码口径）

1.40.0：`focus.mbt` 的 `key()` 只认 `Tab` / `Shift+Tab` / `Enter` / `Space` / `Escape`；四个方向键落进
未知键分支（handled=false、不改焦点）。`focus_order` 已有模态作用域（可见且 `mask=true` 的 Dialog
取盒表最后一个，M2-BF），但只供 Tab 与 Enter/Space 用；方向键没有空间选焦。

落地后实测（拒绝前的真实读数）：
- 根包 S56/S57/S58、cmd/api M2BG-1/2/3 全绿（`moon test` 375 → **381**、`cmd/api` 100 → **103**）；
- `check_api` 333 → **339** PASS（§48 a–f 六条；`keyRules` 9 → 10，45a/47a 同步）；
- `check_paint` **154 不变**、`check_skip` 基线 **65 不变**（零像素变化）；`moon check` 0 errors / 0 warnings；
- 变异 `mut_bg` 4/4（BG-1..4 均由 `check_api` §48 抓，见 `.csiv/mut_bg_result.json`）。

## 2. 决断

**D1 候选集 = 与 Tab 同一份 `order`（作用域内可聚焦节点，不含自身）。**
方向键不另写一份「谁能聚焦」名单：`order = focus_order(nodes, raw0, modal_scope(raw0))` 已经是
「语义 actions 非空 ∩ 模态作用域」，Tab 与方向键共用，模态框打开时方向键也不会把焦点挪到背景
（S58/48e，BG-4 专打）。

**D2 方向过滤用盒中心严格越界。**
Down: `ty > cy`；Up: `ty < cy`；Right: `tx > cx`；Left: `tx < cx`（`box_center = x + w/2, y + h/2`，
整数）。为什么严格：同一行（行内按钮）中心 y 相等、同一列中心 x 相等，若用 `>=` 就会把同排的邻居
当成「下方/右方」候选；中心比边缘稳定（05_dialog 这类重叠屏上边缘会撞车）。

**D3 打分 `score = 主轴距离 + 2×垂直偏差`。**
主轴 = 该方向上的坐标差绝对值，垂直偏差 = 另一轴的坐标差绝对值。为什么重罚垂直偏差（×2）：
斜着更近的候选（主轴 40、垂直 48 → 136）不应赢过正对的远处（主轴 92、垂直 0 → 92）；
去掉垂直项会选错（BG-1 专打 48c）。并列时取垂直偏差小者；再并列**保留遍历中先出现者**（只在
严格更优时替换 → 盒表顺序靠前者赢，确定性，无浮点）。

**D4 边界：无焦点不接管、无候选不改焦点。**
- `cur == ""`（无焦点 / 无效 / 不可聚焦 / 在作用域外被归一清掉）→ handled=false、focus ""、
  state 归一、boxes 不变（方向键没有「顺序起点」，不像 Tab 落第一个；S58/48d）；
- 当前焦点存在但该方向没有合格候选 → handled=false、focus 保持、state 归一（**不环绕**，S56/48b）；
- 命中 → handled=true、`focus = nf`、`state = with_focus(normalized, nf)`、
  `boxes = mark_focus(nodes, raw0, nf)`（焦点不改几何）。

**D5 判据四层。**
- 根包 `S56`（2×3 网格四向：右 a1→a2→a3、a3 右无候选；a1↓b1、a2↓b2、b2↑a2、b3↑a3、a3←a2、b3←b2；
  四边边界 handled=false 不改焦点；每步几何不改 fo==focus）、`S57`（垂直偏差罚分：s→Right=f（92）
  而非斜着更近的 d（40+2×48=136）；d→Left/Up=s；s→Down=d）、`S58`（无焦点/无效焦点/不可聚焦焦点
  不接管；模态作用域内 cancel→Right=ok、cancel→Left handled=false（背景不可达）；Escape/Tab 回归）；
- `cmd/api` `M2BG-1`（跨 JSON：Tab→a1、右/下/上/左四步与 fo 唯一）、`M2BG-2`（边界：无焦点/无效焦点/
  a3 右边界、盒表保持）、`M2BG-3`（模态作用域内不越界 + Escape/Tab 回归）；
- `check_api` **§48 a–f**（契约 1.41.0 / keyRules 10、网格四向+边界、垂直罚分、无/无效焦点、
  模态作用域、12 屏语料）；
- 变异 **`mut_bg` 四刀**：BG-1 不计垂直偏差（`score = primary`）→ 48c；BG-2 无候选仍报 handled=true →
  48b；BG-3 去掉无焦点早退 → 48d；BG-4 方向键不查模态作用域（用全表 order）→ 48e。判红只认预期红行。

**D6 契约 1.40.0 → 1.41.0。**
`apiVersion` 1.41.0；`note` 顶部 1.41.0 段；`keyShape.handled` 补方向键口径；`keyRules` 9 → **10**
（新增方向键条；未知键条摘出四个 Arrow 键）；`api.mbt` `API_VERSION` + 注释；`check_api`
40a/44a/45a/46a/47a 版本字面量 1.41.0、45a/47a `keyRules` 10、新增 §48 a–f；`gen_agent.py --rebuild`
重建 rules（apiVersion 1.41.0）与 kb（606 → **614**）；`.csiv/layers.json` 同步 unit 278 / api 103。

**D7 不做。**
不改 `dispatch`/`input` 坐标行为、不改盒/语义/像素、不加导出/错误码/语料；不做 Home/End/PageUp/
PageDown；方向键不做环绕、不做「无焦点落首个」；不做方向键激活（激活仍 Enter/Space）。

## 3. 判据与变异

| # | 层 | 断言 |
| :--- | :--- | :--- |
| S56 | 根包 | 2×3 网格四向 8 步全对；a3 右/顶行上/底行下/首列左 handled=false 不改焦点；每步几何不改、fo==focus |
| S57 | 根包 | 罚分：s→Right=f 而非 d（40+2×48）；d→Left/Up=s；s→Down=d；盒表不改 |
| S58 | 根包 | 无焦点/无效焦点/不可聚焦焦点 → handled=false focus 空 state 归一；模态作用域 cancel→Right=ok、cancel→Left handled=false；Escape/Tab 回归 |
| M2BG-1/2/3 | cmd/api | 1.41.0；跨 JSON 四向移动 + fo 唯一；边界/无焦点/无效焦点；模态作用域不越界 + Escape/Tab 回归 |
| 48a | check_api | 契约 1.41.0、keyRules 10（含 ArrowUp/ArrowRight）、keyShape.handled 含方向键、13 导出 / 49 规则 / 38 盒字段 |
| 48b | check_api | 网格 8 步 focus/state/几何/fo 全对；四边边界 handled=false 不改焦点 |
| 48c | check_api | 垂直偏差罚分：s→Right=f、d→Left/Up=s、s→Down=d |
| 48d | check_api | 无焦点/无效焦点/不可聚焦焦点：handled=false、focus 空、state 归一 |
| 48e | check_api | 模态作用域：cancel→Right=ok、cancel→Left handled=false；Tab/Escape 回归 |
| 48f | check_api | 12 屏语料：方向键焦点不越出可聚焦集合、handled=false 时 focus 不变、几何不改；05_dialog cancel→Right=ok |
| BG-1..4 | 变异 | 见下表 |

| 变异 | 结果（实测，见 `.csiv/mut_bg_result.json`） |
| :--- | :--- |
| BG-1 不计垂直偏差 | CAUGHT（check_api 48c）：s→Right 选了斜着的 d |
| BG-2 无候选仍报 handled=true | CAUGHT（check_api 48b）：边界（a3 右）handled=true |
| BG-3 无焦点也去选焦 | CAUGHT（check_api 48d）：空焦点 ArrowDown handled=true |
| BG-4 方向键不查模态作用域 | CAUGHT（check_api 48e）：cancel 左移跑到背景 |

## 4. 不做

- **不做 Home/End/PageUp/PageDown 与焦点环绕**：方向键是空间语义，没有候选就是没有；环绕仍归 Tab。
- **不做无焦点时方向键选首个**：方向键没有「顺序起点」，无焦点就不接管（与 Tab 不同）。
- **不做方向键激活**：激活仍 Enter/Space（与 M2-BD 一致）；方向键只移动焦点。
- **不改 `dispatch`/`input`、不改盒表/语义树/像素**：盒仍 38 字段、语义仍 15 字段、导出仍 13、
  `dispatchRules` 49、错误码 10、12 屏语料不变；零像素变化（`check_paint` 154 不变）。
- **不加错误码、不加新导出、不加新语料**。

## 5. 读数

| 项 | 前 | 后 |
| :--- | :--- | :--- |
| 契约 | 1.40.0 | **1.41.0**（仅 `lumen_key` 行为：`keyRules` 9 → **10**；盒 38 / 语义 15 / 导出 13 / 49 规则 / 10 错误码 / 12 屏语料不变） |
| `moon test` | 375 | **381**（+S56–S58 与 M2BG-1..3） |
| `moon test -p cmd/api` | 100 | **103**（+M2BG-1..3） |
| `check_api` | 333 | **339**（+§48 a–f） |
| `check_paint` / `check_skip` | 154 / 5（基线 65） | **154 / 5（基线 65，不变：零像素变化）** |
| 变异 `mut_bg` | 无 | **4/4**（BG-1..4 均 CAUGHT，check_api §48） |
| 台账 | 190 全闭 | **191 全闭**（B1 S56 首版测试循环按键分支写错，本地当场改，见 §6） |
| 设计过程 | 87 条 | **90 条**（本段 3 条） |
| 门禁 | 11 道全绿 | **11 道全绿** |
| kb | 606 块 | **614 块**（+规格卡 7 块 + E132 1 块） |
| 度量 | 由 `度量.py` 以 `.csiv/obs_bf.json` 重算 | 由 `度量.py` 以 `.csiv/obs_bg.json` 重算（值以 `.csiv/metrics.json` 为准） |

## 6. 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | S56 首版测试循环把「b3 上移」的按键分支写错（`if` 条件让 b3 走了 ArrowDown） | 本地 `moon test` 1 红（`"b3" != "a3"`）；改为显式 `(state, arrow, want)` 三元组后 381/381 全绿；无产品代码改动 | 记规格卡 §6 B1 与台账（minor 当场关，190 → 191 全闭） |

## 7. 可信基

- **E132 立**：方向键是从当前焦点盒按方向的最近可聚焦候选（盒中心严格越界 + `主轴 + 2×垂直偏差` 打分，
  并列取垂直偏差小者再取盒表顺序），候选集与 Tab 共用同一份模态作用域 order；无焦点/无候选不接管、
  不环绕、不改几何——S56–S58 + M2BG-1..3 + 48a–f + `mut_bg` 4/4 钉住。
- **仍可信的边界**：只认四个 Arrow 键；不做 Home/End/PageUp/PageDown、不做环绕、不做无焦点落首个、
  不做方向键激活；盒/语义/像素/导出/错误码/语料全不变。
- **CUI 借鉴**：延续 CUI 焦点片段/焦点态/Overlay 焦点作用域之后，补上**方向键空间选焦**的最小一条
  （详见 `docs/CUI-借鉴笔记.md`）；Capture/Target/Bubble 三阶段与通用焦点陷阱仍未搬。
- **不变的事实**：导出 13 / `dispatchRules` 49 / 错误码 10 / 12 屏语料 / 盒 38 字段 / 语义 15 字段；
  零像素变化（`check_paint` 154 不变）；R1 已由 ADR-009 拍板为宿主绘制。
