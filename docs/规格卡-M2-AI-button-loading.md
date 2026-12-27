# 规格卡 M2-AI：`Button.loading` 真参与（拦点击 + 静态弧）

- 任务号：M2-AI
- 风险档位：M（跨 `probe/lumen-moon/` + `tools/` + `assets/render/` + `docs/`，含一次契约小步升版）
- 状态机：SPECIFY → TASK → RED → GREEN → REFACTOR → VERIFY → RETRO
- 契约变更：**有，最小一步**。API `1.31.0 → 1.32.0`；盒字段 `31 → 32`（末尾追加 `ld`）；
  规则数 **49 不变**（`loading` 不新增动作动词，只是 `tap` 的一个新拦截条件）；错误码 8 个不变。
- 起点提交：`8a360ac`（M2-AH 文档回填）
- 本轮新增判据：P102 / P103 / P104 / P105 / P106 / P107（`check_paint` 101 → 107）
  + `check_api` 第 37 段（`ld` 盒字段与拦截语义，36 → 37 段）

---

## §1 起点审计：这条口子从 M0 一直开着，且危害最直接

`Button.loading` 是 `Button` 的四个字段之一（`label` / `variant` / `on_tap` / `enabled` / `loading`），
从 M0 起就在 `schema/lumen-schema.json`，闸门会校验它是 `KBool`，`schema_gen.mbt` 会生成它，
**但全仓没有一个读者**（`corpus.mbt` 零使用，`layout.mbt` / `event.mbt` 零提及）。

M2-J 规格卡 §70 把这条明确记成「明知的口子」，§106 留下原话：

> `loading` 未做：`loading: true` 的按钮现在仍然可点、仍然执行（实验第 4 行）。

### 起点读数（`.csiv/exp_mai.mjs`，`api.js` 真跑，2026-12-27）

语料：`Column root` + `Button busy{loading:true, on_tap:"hide:tip"}` + `Button idle{on_tap:"hide:tip"}`
+ `Button off{enabled:false, on_tap:"hide:tip"}` + `Text tip`。
**先取 `lumen_render(src).state` 作初态再递回**（`S0`）——第一版实验传了空 state，
`enabled:false` 的 disabled 段不生效，读出「禁用按钮也能点」的假数（见 §5 第 1 条教训）。

| 盒 | `en` | `hit` | `blocked` | `handled` | `handler` | `state` 之后 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `busy`（`loading:true`） | true | true | **false** | **true** | `busy` | `hidden=tip`（**执行了**） |
| `idle`（对照） | true | true | false | true | `idle` | `hidden=tip` |
| `off`（`enabled:false`） | false | true | **true** | false | — | `disabled=off`（**不变**） |

盒表 31 字段，`busy` 与 `idle` 的**键序列完全相同**（`sameBoxShape=true`），
里面没有任何 loading 相关键（`hasLoadingKey=false`）。

### 危害排序：为什么它比剩下的 8 条 open 都值得先做

1. **重复提交**：`loading` 存在的唯一意义是「请求已经发出去了，别再来一下」。
   现在它既不拦点击也不改画面，写与不写**完全等价**——这一类错在产品里就是「点两次扣两次钱」。
2. **绘制层根本看不见**：盒表里没有这个量，Pillow 与 canvas 两侧都没有可画的东西，
   宿主也无法自救（它只有源码，不知道盒在哪）。
3. **它是这一族里语义最清楚的一条**：`enabled` 是「一直不许点」，`loading` 是「现在别点」。
   剩下的 8 条 open 里，3 条是技能本体、D79/D81/D85 是「记账有、语料无」、D94 前提未就位——
   `Button.loading` 是唯一「单字段、单 kind、语义无歧义」的一条。

---

## §2 决断（五条，各带弃案）

### 决断 1：`loading: true` **吞点击**，与 `enabled: false` 同一出口

- 选定：命中链上（叶到根）第一个 `!en || ld` 的盒吞掉这次点击 →
  `blocked=true` / `handled=false` / `handler=""` / `action=""` / `state` 逐字节不变。
- 理由：宿主只判一个 `blocked` 就够了，不必分辨两种「现在不能点」。
  分成两套语义，宿主就得写两行判断，而第二行必然有人漏写。
- 弃案 A：`blocked=false` + `handled=false`（不拦也不执行）。
  弃因：「点了没反应」与「这里本来就没动作」在协议上**不可区分**，宿主无法给出任何反馈。
- 弃案 B：照样执行，只在视觉上标记「提交中」。
  弃因：等于没修——重复提交的危害原样保留，而这正是本任务要消掉的那个危害。
- 弃案 C：在 `Dispatch` 里加 `why: "disabled"|"loading"`。
  弃因：这是把「按钮为什么不能点」变成协议字段，而宿主拿它做不了任何正确的事
  （正确的事就是「什么都别做」）；多一个字段就多一条要两侧对齐的契约（E86 的反面）。

### 决断 2：`loading` 进盒表 = **第 32 字段 `ld`**（Bool，末尾追加）

- 选定：`ld = kind == "Button" && loading == true`，非 Button 恒 `false`；
  形状与 `en` / `on` / `vis` 完全同族（单个布尔、短名、无哨兵）。
- 理由：绘制层要画「提交中」，就必须能从盒里读到它。M2-J 的教训正是「声明了没人搬」——
  不进盒表，这条链就还是断的，只是把断点从 `event` 挪到 `paint`。
- 为什么追加到**末尾**而不是紧跟 `en`：字段顺序是契约的一部分（`check_api` 有逐字段位置断言，
  `layouts/*.json` 是逐字节快照）。夹在中间会改写全部 11 屏的盒表，收益为零。
  `tabs` / `tab` 两次新增也都是末尾。
- 弃案 D：复用 `en=false` 表达 loading。弃因：语义错（loading 不是禁用，它应该看起来「在忙」，
  不是「坏了」），且宿主会失去区分两种状态的能力——而两者的绘制外观本轮就要不同。

### 决断 3：`ld` 是**声明态**，不进 `UiState`，没有「关掉 loading」的动作

- 选定：`ld` 与 `en` 一样，从声明派生，出盒表后**不随 state 变**（`en` 会被 `mark_enabled`
  按 `disabled` 段覆盖，`ld` 没有对应段，一律保持声明值）。
- 理由：`UiState` 装的是「用户交互产生的东西」（`hidden` / `selected` / `scroll` / `value` /
  `checked` / `disabled`）。`loading` 是**页面数据**（请求发出去了），不是交互结果；
  要让状态机能把它关掉，就得新增 `setloading:xxx` 动作、扩 8 个错误码里的动作校验、
  再来一轮契约——那是另一个任务。
- 弃案 E：加 `setloading:` 动作本轮一起做。弃因：范围膨胀（动作表 49 → 50，`check` 的动词
  白名单、每个动作的 `check_api` 段、单测），而**没有它，本轮的危害也已经消掉了**
  （页面重画一次就是新的源码，`loading: false` 自然生效）。

### 决断 4：视觉 = **不画 label，改画一条 3/4 弧**；几何一个像素都不动

- 选定：`ld && en` 的 Button 里不画 `label`，改画一条白色弧：
  圆心 = 盒中心，`r = min(w,h)/2 − 12`，线宽 `2`，从 `-90°` 起顺时针 `270°`。
- 理由：
  1. **必须替换而不是叠加**：Button 高 44、字高 16，中间那一圈就是字的位置，
     字和弧同时画必然互相压；而「压着」这件事很难用判据描述。
  2. **不做动画**：项目至今不做动画（`enter`/`exit` 只解析不播放），
     一条静态弧足以表达「进行中」，且像素判据可以对它下确定性的断言。
  3. **几何不动**：`sizeof` 根本不读 `loading`，盒的 `w/h/x/y` 与不写时逐字段全等（P106 钉）。
- 3/4 圈而不是整圈：整圈在 20px 直径、2px 线宽下几乎与「一个空心圆点」不可区分，
  缺口是**唯一**能在像素上稳定认出来的特征（P103 就是靠缺口定标）。
- 弃案 F：留 label + 弧。弃因：44px 高里两者互压，判据写不出来。
- 弃案 G：只把底色变淡（不加任何图形）。弃因：与 `variant: Ghost` 的浅色外观难分辨，
  而且「颜色变淡了」这种判据只能比色值，弱且脆。

### 决断 5：`enabled: false` **优先于** `loading`；两者同时成立画禁用外观

- 选定：绘制侧判断顺序固定为 `if !en → 禁用外观（灰底 + 灰字）；else if ld → 弧`；
  拦截侧 `!en || ld` 都拦（无需分顺序，都拦）。
- 理由：一个被禁用的按钮**连提交都没发起**，显示「正在提交」是谎话。
- 代价：这条组合优先级会在 Pillow 与 canvas **各写一遍**（E87 的反面）。
  接受，并加 P105 用一张三按钮专图把它钉住——两处都写，两侧都判，靠判据而不是靠约定。

---

## §3 契约变化（逐项）

| 项 | 前 | 后 | 落点 |
| :--- | :--- | :--- | :--- |
| API 版本 | `1.31.0` | `1.32.0` | `schema/api-contract.json` |
| 盒字段数 | 31 | **32** | `api-contract.json` + `check_api` |
| 盒字段序列 | …, `tabs`, `tab` | …, `tabs`, `tab`, **`ld`** | `layout.mbt: layout_json` |
| 规则数 | 49 | 49（不变） | — |
| 错误码 | 8 | 8（不变） | — |
| 导出 | 8 + `FONT` | 同（不变） | — |
| 语料屏数 | 11 | **12**（新增 `12_loading`） | `corpus.mbt` |
| 语料盒数 | 97 | **102** | `corpus.mbt` |

`12_loading` 全量（6 行源码，5 个盒）：

```
Column { id: "root", spacing: 12, padding: 24, width: Pct(100) }
Text { id: "title", parent_id: "root", text: "确认订单", size: 20, weight: 600 }
Button { id: "pay", parent_id: "root", label: "支付 ¥ 189", loading: true, width: Pct(100), on_tap: "hide:note" }
Button { id: "cancel", parent_id: "root", label: "取消订单", variant: Ghost, width: Pct(100) }
Text { id: "note", parent_id: "root", text: "支付中请不要关闭页面", size: 12 }
```

**为什么这一屏里不写 `enabled: false`**：现有 `check_api` 有两条真语料零污染断言
（18e / 21e：「11 屏无一个 `en=false`」）。往语料里塞一个禁用按钮，就得把它改成白名单，
而白名单是「会腐烂的豁免」。组合优先级改用 P105 的**专用三按钮小图**钉——
那张图只判绘制，不进语料、不碰任何既有基线。

---

## §4 实现清单（一处一说，全部落点已定位）

1. `layout.mbt`
   - `Box` 结构体末尾加 `ld : Bool`（第 122 行 `tab` 之后），注释写清「声明态、不随 state、en 优先」。
   - 新增 `fn loading_of(node : Node) -> Bool`（紧邻 `enabled_of`，同体例）。
   - 构造点 `en: enabled_of(node)` 后加 `ld: loading_of(node)`（第 1015 行）；
     内部盒 `en: true` 处加 `ld: false`（第 1236 行）；两处 Box 复制（第 1545 / 1676 行）加 `ld: b.ld`。
   - `layout_json` 末尾 `,"tab":` 之后加 `,"ld":true|false`（第 1376 行）。
2. `event.mbt`
   - 拦截循环（第 883–893 行）条件 `!b.en` → `!b.en || b.ld`，注释补「两个来源、一个出口」。
3. `tools/paint_layout.py`
   - Button 绘制：`if not b.get('en', True) → 禁用外观`；`elif b.get('ld') → 弧（不画字）`；否则原样。
   - 弧：`ImageDraw.arc`，`bbox = (cx−r, cy−r, cx+r, cy+r)`，`r = int(min(w,h)/2) − 12`，`width=2`，
     `start=-90, end=180`（Pillow 角度顺时针、0 在 3 点），色 `#ffffff`。
4. `assets/render/lumen_canvas.js`
   - 同一处分支；弧用 `ctx.arc(cx, cy, r, -Math.PI/2, Math.PI, false)`，`lineWidth=2`，
     `lineCap='butt'`，色 `#ffffff`。
   - **两侧角度必须同向**：Pillow 的 `start=-90,end=180` 与 canvas 的 `-π/2 → π` 都是
     「12 点起顺时针 270°」，缺口落在左上→左下之间（实测定位见 §5）。
5. `tools/canvas_kind.py`
   - 采集 per 项加 `ld`（从盒表取）与 `arc`（环带非底色占比，与 Pillow 侧同一个 `bandRatio` 函数口径）。
6. `schema/api-contract.json`：`version` → `1.32.0`，`boxFields` → 32 项末尾 `ld`。
7. `tools/check_api.mjs`：第 37 段（`ld` 派生 × 3 + 拦截 × 3 + 语料 `pay` 一个），`corpus.length === 12`。
8. `tools/check_paint.py`：P102–P107。
9. `tools/build_viewer.py`：期望屏数 11 → 12（与 native 对齐）。
10. `probe/lumen-moon/corpus.mbt`：`12_loading`。
11. `probe/lumen-moon/m2ai_wbtest.mbt`（新）：S25 盒表 `ld` 派生、S25b loading 拦截四件套、
    S25c `ld=true && en=false` 时 `en` 赢（盒上两个都真，拦截只有一次）、S25d 几何不变。
12. `docs/准出判据.md`：E108。
13. `probe/lumen-moon/README.md`：`### M2-AI`。
14. `设计概要.md`：§13AF 十小节 + §14.1/14.3/14.4 + §0.1 + §6 + §9 门禁矩阵 101 → 107 + §10。

---

## §5 判据（六条，全部先红）

| 编号 | 侧 | 断言 | 为什么它不能被绕过 |
| :--- | :--- | :--- | :--- |
| **P102** | Pillow 语料 | `12_loading/pay` 的 `inkW/tw < 0.15`（字没了） | `tw` 是声明宽度（M2-AH 的表），不是「画出来的宽」——两者同源就测不出东西 |
| **P103** | Pillow 语料 | `pay` 环带 `arc ∈ [0.45, 0.85]`（弧在，且不是整圈） | 上界 0.85 挡「画整圈」，下界 0.45 挡「没画」；`arc` 定义 = 环带上非底色像素占比 |
| **P104** | Pillow 语料 | `cancel` 反向：`inkW/tw ≥ 0.70` **且** `arc < 0.25` | 没有这条，「把所有按钮的字擦掉、都画满圈」也能让 P102/P103 全绿 |
| **P105** | Pillow 专图 | 三按钮：`loading`→弧无字；`loading+enabled:false`→禁用外观（字在、无弧）；`normal`→字在无弧 | 组合优先级（决断 5）只在两处绘制代码里各写一遍，必须被看见 |
| **P106** | Pillow 语料 | `pay` 与 `cancel` 的 `w/h` 逐字段全等（都是 `Pct(100)` + 44） | 「loading 不许改几何」——这是 M2-J §70 三条约束里唯一能被测量的那条 |
| **P107** | canvas 语料 | `pay` 无字（`inkW/tw < 0.15`）+ `arc ∈ [0.45, 0.85]`；`cancel` 有字（≥0.70）无弧（<0.25） | 只判 Pillow 就是 D88 的老路：一侧画对、另一侧没画，判据全绿 |

`check_api` 第 37 段（盒表与协议侧）：

- `37a` `ld` 是第 32 字段，且 `layout_json` 键序 = `api-contract.json` 的 `boxFields`（逐项）。
- `37b` 派生正确：`loading:true` 的 Button → `ld=true`；不写 / `false` → `false`；
  `Text`/`ListTile` 等非 Button **即使写了 `loading`** 也恒 `false`（回归守卫，不是错误）。
- `37c` 拦截四件套（× `busy`）：`hit=true` / `blocked=true` / `handled=false` / `handler=""` / `state === S0`。
- `37d` 反向（× `idle`）：`blocked=false` / `handled=true` / `state` 变了。
- `37e` 语料 `12_loading/pay` 点下去 `blocked=true` 且 `note` **仍可见**（盒 `vis` 仍 true）。
- `37f` 语料 `12_loading/cancel` 点下去 `note` 消失（`vis=false`）——同屏配对，防「整屏都拦」。

### 环带定标（为什么区间是 0.45–0.85）

`bandRatio(box, r_lo, r_hi)`：以盒中心为心，取半径 `[r−4, r+4]` 的环带（即弧所在的两像素线宽外扩 4），
统计「与底色差 > 24（RGB 曼哈顿）」的像素占比。

- 3/4 圈的理论占比 = 弧覆盖的角度 / 整圈 = 270/360 = **0.75**，扣掉抗锯齿与 ±4px 环带外扩带来的
  稀释（环带比线宽宽，缺口区仍算进分母）后落在 0.55–0.70；
- 整圈 → 0.95 以上，上界 0.85 挡得住；
- 不画 → 0.00–0.08（只有抗锯齿噪声），下界 0.45 挡得住；
- **实现后必须实测回填**（`.csiv/exp_mai2.py`，对 `12_loading/pay` 跑 `bandRatio`），
  若实测落在区间外，改的是判据区间而不是硬拗实现——「加容差」等于改需求（规则 12④）。
- 区间取 `[0.45, 0.85]` 而不是 `[0.60, 0.66]`：**半径与线宽允许后续调整**是设计自由，
  但「3/4 圈还是整圈」是语义。判据钉语义，不钉像素级实现。

---

## §6 变异（`mut_mai.py`，目标是 6/6 CAUGHT）

| # | 变异 | 期望被谁抓 |
| :--- | :--- | :--- |
| MAI-1 | `loading_of` 恒返回 `false`（老路：声明了不搬） | 37b / P102 / P103 / P107 |
| MAI-2 | `ld` 派生对了，但 `layout_json` 不输出（盒表 31 字段） | 37a / P102 |
| MAI-3 | `event.mbt` 拦截只留 `!b.en`（不拦 loading） | 37c / 37e |
| MAI-4 | 拦截改成「全拦」（`blocked` 恒 true） | 37d / 37f |
| MAI-5 | Pillow 侧 `ld` 画弧但**保留字** | P102 |
| MAI-6 | Pillow 侧缺 3/4 缺口（画整圈） | P103（上界） |

---

## §7 本轮明确不做（各带理由，避免下一轮重新讨论）

1. **`setloading:` 动作**：见决断 3 弃案 E。
2. **动画**（旋转 / 脉冲）：项目至今不做动画，`enter`/`exit` 也只解析不播放。
   真要做，先有一轮「动画原语」的规格卡。
3. **`Dispatch.why`**：见决断 1 弃案 C。
4. **`loading` 扩到 `Checkbox`/`Switch`/`ListTile`**：那些组件的「加载中」外观没有共同体例
   （`enabled` 当初扩到 Checkbox/Switch 是因为它们有共同的「点一下翻转」语义）。
5. **`enabled` 与 `loading` 的第四种组合（`en=true, ld=false`）之外的穷举**：
   四种组合里只有两种有绘制差异，P105 已覆盖三种，第四种是同 P102。

---

## §8 门禁预期

| 道 | 期望 |
| :--- | :--- |
| build_js | `moon build --target js --release` 0 错 |
| build_native | 0 错 |
| moon test | 301 → **305**（+S25/S25b/S25c/S25d） |
| cmd/api 单测 | 87 → 87（本任务不碰 `cmd/api`） |
| build_viewer | 12 屏双后端盒数一致 |
| check_api | 248 → **254** 项（第 37 段 6 条）/ 36 → **37** 段 |
| check_paint | 101 → **107** 项 |
| check_skip | 5 项（S1 基线 17，**不变**——新判据不吃 chrome 像素） |
| check_phase | 5 项（`pre=112 post=0`） |
| check_ledger | `RESULT OK` |

---

## §9 收口要求

- 六条判据先红（红的样子要落在日志里，不是口头），再实现。
- 变异 6/6 CAUGHT，结果落 `.csiv/mut_mai_result.json`。
- 度量：`度量.py` 读数，`H` 与上一轮比；台账三条设计过程（SPECIFY / VERIFY / GREEN 各一）。
- 复盘：`事后复盘.py --task-id M2AI --level M`，跑完**立刻** `repair_ledger.py --rebuild` + `check_ledger.py`。
- 文档：E108、README、设计概要（§13AF 十小节）。
- 验收图：`assets/render/ld_accept.png`（四格：P102–P107 ｜ 三按钮外观实图 ｜ mut 6/6 ｜ gate 十道）。
- 一条提交（主体）+ 一条（文档回填提交号）。
