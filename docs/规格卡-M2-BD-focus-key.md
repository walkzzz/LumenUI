# 规格卡 M2-BD：焦点片段与键盘路由（借 CUI 的焦点片段 / 无坐标键盘事件）

**目标一句话**：1.37.0 的交互全是**坐标驱动**的——`lumen_dispatch(source, state, x, y)` 要一个点，
`lumen_input` 要宿主自己记住「谁在输入」，没有焦点状态、没有 Tab 顺序、没有键盘激活。
CUI 把焦点做成状态片段（可回放）并让键盘事件**不走坐标**而是路由到焦点目标；
本段借这条最小思想：状态串新增 `focus=<id>` 段（v7），新增导出
`lumen_key(source, state, key)`——Tab/Shift+Tab 在「可聚焦 == 语义 actions 非空」的盒表顺序里环绕移焦，
Enter/Space **按焦点 id 激活**（与 `dispatch` 同一套本体/声明动作，但不走坐标）；
`lumen_semantics` 节点加第 15 字段 `focused`。**契约 1.37.0 → 1.38.0
（导出 12 → 13；盒仍 37 字段 / `dispatchRules` 仍 49 / 错误码仍 10 / 12 屏语料不变；
新增 `keyShape` + 8 条 `keyRules`；`renderShape.state` 升 v7）**。

## 1. 起点实测（1.37.0 代码口径）

| 要的东西 | 1.37.0 的样子 | 缺口 |
| :--- | :--- | :--- |
| 焦点状态 | 状态串 v6 段：hidden/selected/checked/disabled/scroll/value/drag | 没有「谁被选中为键盘目标」这一段；回放不了焦点 |
| 键盘入口 | 导出 12 个，全是坐标（hittest/dispatch）或按 target 显式输入（input） | 没有无坐标激活；Tab 顺序无处可读 |
| 可聚焦集合 | 语义树 `actions` 只在 M2-BC 里有（`toggle/select/tap/input`，受 `!en || ld` 门控） | 焦点若自己定义一套「谁能点」必然与语义动作漂 |
| 语义焦点 | `SemanticsNode` 14 字段：disabled/checked/selected/busy/actions | 没有 `focused`，读屏器看不到焦点 |

本段落地后首跑：根包 S47–S49、`cmd/api` M2BD-1..3、`check_api` §45 前几条绿，
`S50` 在 **Dialog 合成 Close** 处红（`ent.handled == false`）：`activate_id` 从 `nodes` 查父 id，
而 `confirm__close` 是合成盒、nodes 里没有它——见 §6 B1；改为从**盒表**取 kind/parent 后全绿。

## 2. 决断

**D1 焦点是一段状态，不是第二个入口状态：`focus=<id>`（v7）。**
`parse_focus(state)` 只认精确键 `focus`，值按逗号列表拆、先到者赢（与 hidden/selected/checked 同口径）；
`with_focus(state, id)` 先经 `parse_state/encode_state` 归一，再移除**所有** focus 段并在未知段末尾
（即 `drag` 之后）追加唯一一条 `focus=<id>`；其他未知段原样保留。旧串不含 focus 时逐字节不变。
`dispatch`/`input` 通过既有 `unknown` 保真自然**原样保留** focus 段（不替宿主改焦点）；
`lumen_key` 每次调用都归一（scroll 钳位、无效焦点清掉）。

**D2 可聚焦 == 语义 actions 非空（单一真源）。**
`focus_order` 直接取 `sem_from_boxes(nodes, boxes, "").filter(actions 非空)` 的 id，顺序 = 盒表顺序
（= 语义节点顺序 = 文档顺序）。于是禁用（`!en`）、加载中（`ld`）、没写 `on_tap` 的 Button、
没 `on_close` 的 Close、Slider 都不在 Tab 顺序里——与 M2-BC「动作只列真能执行的」同一条口径，
不另写一份「谁能聚焦」名单。

**D3 Tab/Shift+Tab 两端环绕；没有焦点时 Tab 落第一个、Shift+Tab 落最后一个；无任何可聚焦节点 →
handled=false、focus 空、状态归一。** 焦点不改几何/不改像素：boxes 与同 state 的 render/dispatch
逐字节相同（盒仍 37 字段，**不加 `fo`**——焦点由 `lumen_key` 回包的 `focus` 与语义树 `focused` 给出）。

**D4 Enter/Space 按焦点 id 激活，不走坐标。**
动作顺序与 `dispatch` 完全相同：本体 `toggle`（Checkbox/Switch）→ 本体 `select`（父是 Tabs）→
`on_change`（开关读自己、段读父 Tabs）→ 声明的 `on_tap`（合成 Close 读父 Dialog 的 `on_close`）。
为什么不调「点焦点盒中心」：重叠/被遮住的控件会在中心命中别人（E94 命中顺序的逆面）；
按 id 激活与坐标无关。合成 Close 没有 Node：kind/parent 从盒表取（B1）。激活后若焦点不再可聚焦
（例如 Close 关掉了父 Dialog、目标被隐藏/禁用）就把 focus 清空，否则保留。TextField 的输入归
`lumen_input`，Enter/Space 不激活 TextField（handled=false、焦点保持）；未知键 handled=false、不改焦点。

**D5 契约 1.37.0 → 1.38.0。**
`exports` 12 → 13（追加 `lumen_key`）；`renderShape.state` v6→**v7**（段序加 focus）；
`semanticsShape.nodes` 14 → **15** 字段（`busy` 与 `actions` 之间加 `focused`，仅可聚焦且等于焦点 id 为真）；
新增 `keyShape`（handled/key/focus/state/boxes）与 `keyRules`（8 条）；note 顶部加 1.38.0 段；
`api.mbt` API_VERSION、`cmd/api/moon.pkg` exports、`check_api` 40a 字面量/40b 13 导出/44a 15 字段、
`gen_agent.py --rebuild` 同步。**盒 37 字段 / `dispatchRules` 49 / 错误码 10 / 12 屏语料不变**。

**D6 判据四层。**
- 根包 `S47`（focus 段解析/重写/段序/旧串不变）、`S48`（可聚焦 == 语义 actions 非空；focused 不虚报）、
  `S49`（Tab/Shift+Tab 顺序、环绕、跳禁用/加载/无动作、焦点不改几何、无效焦点/无焦点）、
  `S50`（Enter/Space 与点中心同源、Checkbox/Tabs 本体、TextField/未知键、Close 清焦点）；
- `cmd/api/m2bd_wbtest.mbt` `M2BD-1/2/3`：跨 JSON 的焦点段/响应形状、Enter/Space 跨边界、
  dispatch/input 保留 focus 与语义 `focused`；
- `check_api` **§45 a–j**（10 条）：契约同源、Tab 顺序/环绕/几何不变、语义 focused、Enter == dispatch
  点中心、本体 toggle/select/Space、TextField/未知键/无效焦点/无焦点、Dialog Close 清焦点、
  dispatch/input 保留 focus、12 屏 12 屏全部有可聚焦节点跑通一圈、纯加法；
- 变异 `.csiv/mut_bd.py` 5 刀（见 §3）。

**D7 变异五刀（先跑 check_api 再跑 moon test）。**
BD-1 可聚焦不筛 actions（Tab 混入 Text/无动作控件）；BD-2 Tab 不环绕（末尾停住）；
BD-3 `parse_focus` 不认 focus 段；BD-4 Enter 不跑 Tabs 本体 select；BD-5 Close 不读父 `on_close`。

## 3. 判据与变异

| # | 层 | 断言 |
| :--- | :--- | :--- |
| S47 | 根包 | parse_focus/with_focus：空、重复先到者赢、多 focus 收成一条、未知段保留、旧串不变、dispatch 保留 `disabled=off;focus=go` |
| S48 | 根包 | `go,cb,sw,t1,t2,name,li`（禁用/加载/无动作/Text 不在）；focus=cb 仅 cb focused；off/title/ghost/busy 均不虚报 |
| S49 | 根包 | Tab go→cb、Shift+Tab go→li、无焦点 Shift+Tab→li、li→Tab→go、cb→Tab→sw；每步盒表 == view_state；无效焦点清掉；无聚焦 `handled=false` |
| S50 | 根包 | go Enter == dispatch 点中心（state/handled/boxes 相同）`hidden=hint;focus=go`；Space≡Enter；cb toggle；t2 select；TextField 不激活；Escape 不改焦点；Close→`hidden=confirm` 且 focus 清空 |
| M2BD-1/2/3 | cmd/api | 响应 5 键/状态 `disabled=off;focus=go`/Tab 顺序/Shift+Tab 末位；`checked=cb;focus=cb`、`selected=t2;focus=t2`、`hidden=hint;focus=go`、TextField、Escape；dispatch/input 保留 focus；语义 `focused:true` 仅 1 个 |
| 45a–45j | check_api | 1.38.0/13 导出/8 条 keyRules/响应键序；`go→cb→t1→t2→name` 环绕且每步 boxes==render；语义 focused；Enter==dispatch 点中心；本体/ Space；边界（TextField/Escape/无效/无聚焦）；Close 清焦点；dispatch/input 保留 focus；12 屏 12 屏聚焦顺序与语义 actions 一致且一圈回起点；盒 37 / 规则 49 / 无 version/diags |
| BD-1..5 | 变异 | 见下表 |

| 变异 | 结果（实测） |
| :--- | :--- |
| BD-1 可聚焦不筛 actions | CAUGHT（check_api 45b）：`seq=title,go,dead,off,cb wrap=tabs back=hint/title` |
| BD-2 Tab 不环绕 | CAUGHT（check_api 45b）：`seq=go,cb,t1,t2,name wrap=name` |
| BD-3 parse_focus 不认 focus | CAUGHT（check_api 45b）：`seq=go,go,go,go,go` |
| BD-4 Enter 不跑 Tabs select | CAUGHT（check_api 45e）：`t2=disabled=off;focus=t2`（未选中、handled=false） |
| BD-5 Close 不读 on_close | CAUGHT（check_api 45g）：`tab=confirm__close ent=false/confirm__close/focus=confirm__close` |

## 4. 不做

- **不做 CUI 的 Capture/Target/Bubble 三阶段事件传播与焦点陷阱/模态作用域**：Lumen 没有声明式监听器
  树，键盘事件只路由到焦点节点；模态焦点圈（Dialog 打开后 Tab 不出 Dialog）属于下一步。
- **不做视觉焦点环（像素）**：本段盒仍 37 字段（不加 `fo`）、不改绘制层/不改像素；
  焦点由 `lumen_key` 的 `focus` 与语义树 `focused` 给出，焦点环绘制与像素判据单独一段。
- **不做光标/选区/IME、方向键在 Tabs 内移动、Escape 关 Dialog、Home/End**：本段只收
  Tab/Shift+Tab/Enter/Space 四键；`Escape` 是未知键（handled=false）。
- **不给 TextField 做 Enter 提交**：输入归 `lumen_input`，Enter 不激活 TextField。
- **不改 `dispatch`/`input` 的坐标语义与既有动作顺序**；`dispatchRules` 仍 49。
- **不改 12 屏语料、不加盒字段、不加错误码、不加 MCP 新工具（A2 固定 5 个）。**

## 5. 读数

| 项 | 前 | 后 |
| :--- | :--- | :--- |
| 契约 | 1.37.0 | **1.38.0**（导出 12 → **13**；盒 37 字段 / 49 规则 / 10 错误码 / 12 屏语料不变；+`keyShape` + 8 条 `keyRules`；语义节点 14 → **15** 字段 `focused`；state v7） |
| `moon test` | 358 | **365**（+S47–S50 四条 + cmd/api M2BD-1..3 三条随默认收集） |
| `moon test -p cmd/api` | 92 | **95**（+M2BD-1/2/3） |
| `check_api` | 311 | **321**（+§45 a–j 十条） |
| `check_paint` / `check_skip` | 152 / 5（基线 63） | **152 / 5（基线 63）不变**（零像素改动） |
| 变异 `mut_bd` | 无 | **5/5**（全部由 check_api §45b/45e/45g 抓） |
| 台账 | 187 全闭 | **188 全闭**（B1 合成 Close 父 id 缺陷，当场关） |
| 设计过程 | 78 条 | **81 条**（本段 3 条） |
| 门禁 | 11 道全绿 | **11 道全绿** |
| kb | 582 块 | **590 块**（+规格卡 7 块 + E129 1 块） |
| 度量 | H 0.3747 / d 4.13 / loopValue 0.7433 | **H = 0.3754 healthy / d = 4.09 / loopValue = 0.7447**（188 闭 / 140 沉淀） |

## 6. 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | 合成 Close 没有 Node，`activate_id` 从 `nodes` 查父 id → 空串 → Enter 不读父 Dialog 的 `on_close`、关不了 Dialog | 首跑 `moon test` 365 中 1 失败（S50 `ent.handled` false）；改为 kind/parent 从**盒表**取后 365/365、95/95、check_api 321 全绿 | 记规格卡 §6 B1 与台账（minor 当场关）；S50 / 45g / M2BD-2 / BD-5 钉住 |

## 7. 可信基

- **E129 立**：焦点是一段可回放的状态（`focus=` v7），键盘入口无坐标——可聚焦 == 语义 actions 非空
  （单一真源）；Tab 顺序 = 盒表顺序、两端环绕、焦点不改几何；Enter/Space 按 id 激活与 dispatch
  同一套动作语义（45d 点中心逐项对照）；激活后不再可聚焦就清焦点；语义树 `focused` 只对可聚焦节点虚报；
  `mut_bd` 5 刀各打一条判据。
- **仍可信的边界**：无 Capture/Bubble 三阶段、无焦点陷阱/模态作用域、无方向键/Escape/Home/End、
  无 TextField Enter 提交、无视觉焦点环（像素下段）；焦点不改几何也不改像素（盒 37 字段）；
  state 串 v7 的 focus 由 key 归一，dispatch/input 原样保留。
- **CUI 借鉴**：CUI 0.9.5 的「焦点片段 + 无坐标键盘事件」思想（`docs/CUI-借鉴笔记.md` 已更新采纳项）；
  三阶段传播与焦点陷阱未采纳。
- **不变的事实**：盒 37 字段 / `dispatchRules` 49 / 错误码 10 / 12 屏语料；R1 已由 ADR-009 拍板为宿主绘制；
  真窗口 / 60 fps / 字体实际渲染 / 图片解码 / 多模型 A/B / SSE 半行分块 / MoonBit 侧变异仍在 §11。
