# 规格卡 M2-BC：语义树投影（借 CUI 的 `SemanticsNode`，把盒表有损投影给无障碍/自动定位）

**目标一句话**：1.36.0 的 11 个导出只到盒表与事件，没有任何可访问性/自动定位的语义入口——
要读「这个盒是什么角色、叫什么、值是多少、能不能点」只能自己对着盒表的 37 个字段猜。
CUI 0.9.5 把视觉树投影成一组 **SemanticsNode**（role/label/value/bounds/actions，有损）；
本段借这条思想新增导出 `lumen_semantics(source, state)`，把**同一 state 下与 `lumen_dispatch`
同一趟流水线算出的盒表**投影成扁平语义节点数组：
`{version, nodes:[{id,role,parent,label,value,x,y,w,h,disabled,checked,selected,busy,actions}]}`。
**契约 1.36.0 → 1.37.0（导出 11 → 12；盒仍 37 字段 / `dispatchRules` 仍 49 / 错误码仍 10 /
12 屏语料不变；新增 `semanticsShape` + 8 条 `semanticsRules`）**。

## 1. 起点实测（1.36.0 代码口径）

1.36.0 的 `schema/api-contract.json`：`exports` 11 个（`lumen_version` … `lumen_mermaid`）。
盒表的 37 个字段里，可访问性要读的信息散成四瓣、每一瓣都不是能直接用的口径：

| 语义要的 | 1.36.0 盒表里的样子 | 缺口 |
| :--- | :--- | :--- |
| role | 只有 `kind`（组件名） | `Button` 在 `Tabs` 里其实是 `tab`；`Close` 是合成 kind；`Column/Row/Stack/ScrollView/Divider` 没有语义却占盒 |
| label/value | `label` 一槽混装 | TextField 的占位符与当前文本都在 `label`（靠 `ph` 分）；ProgressBar `prog`/Slider `frac` 是整数千分比；ListTile 的副标题在 `sub`、Image 的 `src` 在 `src` |
| 动作 | **不在盒里** | `on_tap`/`on_change`/`on_close` 只在 nodes 声明里（E86：盒表是纯加法快照），且要过 `!en || ld` 拦截才知道能不能点 |
| 父子 | 盒表 `parent` 是**声明树** | 中间夹着 Column/Row/Stack/ScrollView 等匿名结构容器，不是语义祖先链 |

本段写出实现后首跑：根包 S43–S46 全绿；`cmd/api/m2bc_wbtest.mbt` M2BC-1 首跑红一条——`parent=""`
的节点数手算成 3（实为 2：`title` 与 `tabs`，两段 `tab_*` 的 parent 是 `tabs`），见 §6 B1；
改期望后 `moon test` 358/358、`check_api` 299→**311** PASS（§44a–44l 一次全绿）。

## 2. 决断

**D1 新导出 `lumen_semantics(source, state)`，语义树是盒表的有损投影，不是第二套几何/状态/动作表。**
同一 `state` 走与 `dispatch` 完全相同的流水线：`parse_state → filter_hidden → with_values →
with_drag → layout_screen → clamp_scroll → apply_scroll → mark_view`；不重排、不重读声明算几何。
`state` 口径与 `lumen_dispatch` 一致（`parse_state`；空串 = 无状态段，要初态请传 `lumen_render`
回的 `state`）。**不改写 `dispatch`** 抽公共函数（会动 11 道门禁与 `mut_bar` 等既有变异锚点），
同源由 `check_api` 44g 逐值比对 `lumen_dispatch` 的盒钉住。

**D2 有损规则写死且可判。**
- 只输出 `vis == true` 且 role 非空的盒；滚出视口（`vis=false`）与被 `hidden` 摘掉的子树不进树。
- 纯结构容器（Column / Row / Stack / ScrollView）与装饰（Divider）不进树；
  **声明了 `on_tap` 的结构容器**以 `role="group"` 进树（不能因为它是容器就把交互丢掉）；
  `Card` 是有标题的浮起容器，恒为 `group`。
- `parent` 折到**最近一个入树祖先**（没有为空串）——与盒表一样是扁平数组，parent 链只指向语义节点。

**D3 role / label / value / 状态位 / actions 口径单一（写进 `semanticsRules` 8 条）。**
- role 表：`Button`→`button`（父是 `Tabs` 时 `tab`）/ `Close`→`button` / `Checkbox`→`checkbox` /
  `Switch`→`switch` / `Slider`→`slider` / `TextField`→`textbox` / `Tabs`→`tablist` /
  `ListTile`→`listitem` / `Dialog`→`dialog` / `Card`→`group` / `Text`→`text` /
  `Image`/`Avatar`/`Icon`→`img` / `Badge`→`status` / `ProgressBar`→`progressbar` / `Toast`→`alert`。
- TextField 两槽：占位态 `label=占位符, value=""`；有值态 `label="", value=盒上显示文本`——
  两槽相加恒等于盒 `label`。**secure 只取盒侧已按簇掩码的 `•••`，语义树绝不读 state 里的明文**。
- ProgressBar/Slider 的 value 是盒上 `prog`/`frac` 的十进制（0..1000，不二次舍入）；
  ListTile 的 value 是 `sub`（副标题）；Image/Avatar 是 `src`；其余空串。
- 状态位：`disabled=!en`、`checked=on`、`selected=sel`、`busy=ld`（与盒同源）。
- actions 只列当前**真能执行**的，顺序固定 `toggle → select → tap → input`：
  Checkbox/Switch→`toggle`；父是 `Tabs` 的盒→`select`；声明了 `on_tap` 的盒→`tap`
  （合成 `Close` 盒读父 `Dialog` 的 `on_close`，见 M2-X）；TextField→`input`；
  **`!en || ld` 的盒不列任何动作**（与 `dispatch` 的拦截同一出口）；**Slider 没有数值调整事件入口，
  所以不列**——不虚报一个按了不起作用的动作。

**D4 契约 1.36.0 → 1.37.0（新增导出 = 契约面变化）。**
`exports` 11 → 12（追加 `lumen_semantics`）；新增 `semanticsShape` 与 `semanticsRules`（8 条）；
`note` 顶部加 1.37.0 段；`api.mbt` 的 `API_VERSION` 与导出注释、`cmd/api/moon.pkg` 的
`link.js.exports`、`tools/check_api.mjs` 的 40a 版本字面量（`'1.37.0'`）与 40b（12 导出）
同步；`gen_agent.py --rebuild` 重新生成 `agent/rules`（exports 12）与 `kb`。
**盒仍 37 字段、`dispatchRules` 仍 49、错误码仍 10、12 屏语料不变**（44l 钉纯加法）。

**D5 判据四层，同一口径四种入口。**
- 根包 `S43`（role 表与有损省略）、`S44`（parent 折链、`visible:false` 与滚动 vis 过滤）、
  `S45`（TextField 两槽、secure 不含明文、千分比、副标题/src）、`S46`（actions 与状态位门控）；
- `cmd/api/m2bc_wbtest.mbt` `M2BC-1`（JSON 键序/role/parent/actions）、`M2BC-2`（state 驱动：
  secure 掩码、checked/disabled/busy 与动作）、`M2BC-3`（空源/坏行不崩、不产诊断字段）；
- `check_api` **§44 a–l**（12 条）：44a 版本/形状、44b role/有损、44c parent 折链无悬空、
  44d label/value、44e secure 明文不进树、44f actions/状态位、44g 几何/状态逐值等于 dispatch 盒、
  44h vis/滚动过滤、44i hidden 面板过滤、44j 12 屏 70 节点全覆盖、44k 空/坏源、44l 纯加法；
- 观测读数（`.csiv/_probe_bc.mjs`）：05_dialog 9 盒 → **6** 语义节点（`root`/`bg`/`acts` 省略，
  `cancel`/`ok`/`confirm__close` 折到 `confirm`）；09_tabs 初态 7 节点（`panel_b`/`panel_c` 缺席）、
  点一段后换面板；10_feed 初态 `f1..f5`、`scroll=feed:68` 换 `f2..f6`；12 屏 102 盒 → **70** 节点。

**D6 变异五刀（`.csiv/mut_bc.py`），先跑 `check_api` 再 `moon test`。**
- BC-1：Tabs 子 Button 的 role 退回 `button`（丢 `tab`）；
- BC-2：`sem_keep` 恒 `true`（滚出视口的行仍进树）；
- BC-3：`parent` 不折叠，直接抄盒表 `b.parent`；
- BC-4：`sem_actions` 不看 `!en || ld`（禁用/加载中仍给动作）；
- BC-5：TextField 有值态 `label` 不置空（占位/有值两槽错位）。
每例：改源 → `moon build --target js --release` + `native --release` → `sync_api.py --apply` →
`check_api` / `moon test` / `moon test -p cmd/api`，任一红 = CAUGHT。

**D7 坏源不在本导出报诊断。** 语义树只描述「已挂载的 UI 有什么可读的」；坏行不挂载即缺席，
诊断归 `lumen_check` / `lumen_render`（单职责，不重复一套 diags 口径）。

## 3. 判据与变异

| # | 层 | 断言 |
| :--- | :--- | :--- |
| S43 | 根包 | role 表逐项（Text/Image/Icon/Card/Checkbox/Switch/Slider/ProgressBar/Tabs/tab=Button 子/ListTile/Badge/Toast）；`root`（Column）与 `Divider` 不在树；14 节点 |
| S44 | 根包 | 09_tabs：tab_* parent=`tabs`、pa_a/a1 parent=`""`、panel_* 容器缺席、hidden panel_b/c 的节点缺席、`hidden=` 后回来；10_feed：初态 f1 在/f6 不在、`scroll=feed:68` 反转、ScrollView 缺席 |
| S45 | 根包 | tf label=`邮箱`/value=`""`；pw label=`""`/value=`•••••••`；全 JSON 不含 `hunter2`；pb=`333`、sl=`300`、li label=`资料`/value=`已登录`、img value=`asset://a.png` |
| S46 | 根包 | go=tap；无 on_tap 的 Button 空；off（enabled:false）disabled=true 且空动作；busy busy=true 且空动作；cb/sw=toggle+checked；t1=select+selected、t2=select,tap；tf=input；sl 空；Close 读 on_close（有→tap，无→空） |
| M2BC-1 | cmd/api | `{version, nodes}` JSON：`tablist`/`tab`×2、`root` 缺席、parent=`tabs`×2 与 `""`×2、`["select"]`/`["select","tap"]` |
| M2BC-2 | cmd/api | state `checked=cb;disabled=off;value=pw:topsecret9`：全串不含明文、10 个点；`checked:true`/`disabled:true`/`busy:true` 各 1；`actions:[]`×2、`["toggle"]`×1、`["input"]`×1 |
| M2BC-3 | cmd/api | 空源/坏源 `nodes:[]`；只有 `version,nodes` 两键（无 `diags`）；混合源只留好行 |
| 44a | check_api | 版本 1.37.0、14 字段键序固定、12 导出、8 条 `semanticsRules`、`semanticsShape` 在 |
| 44b/44c | check_api | 21 节点（19 role + 2 合成叉），root/Divider 缺席、role 全对；parent 折到最近入树祖先、无悬空 |
| 44d/44e | check_api | label/value 口径；`lumen_input` 明文进 state、语义树 value=`••••••••••`（10 点）且整串不含 `topsecret9` |
| 44f/44g | check_api | actions 顺序与门控；4 个 state × 全部语义节点与 `lumen_dispatch` 盒逐值相同（共 21×4 节点·次量级），反向不漏 vis 盒 |
| 44h/44i | check_api | 10_feed 初态/滚动换批；09_tabs hidden 面板初态缺席、`hidden=` 回来 |
| 44j/44k/44l | check_api | 12 屏 70 节点：无悬空/无不可见/无漏/确定性；空坏源；盒 37 字段、49 规则、12 导出、节点无 handler/kind/diags |
| BC-1..5 | 变异 | 见下表 |

| 变异 | 结果（实测） |
| :--- | :--- |
| BC-1 tab 角色丢失 | CAUGHT（check_api 44b）：`n=21 wrong=tab_a,tab_b` |
| BC-2 入树不看 vis | CAUGHT（check_api 44h）：`f1=true f6=true 滚动后 f1=true f6=true visBad=1` |
| BC-3 parent 不折叠 | CAUGHT（check_api 44c）：`wrong=title,img dangling=title,tabs,card,img,ic,bd,off,busy,dlg,dlg2` |
| BC-4 动作不看 !en\|\|ld | CAUGHT（check_api 44f）：`wrong=off,busy flagOk=true` |
| BC-5 TextField 有值态 label 不清空 | CAUGHT（check_api 44d）：`pw` |

## 4. 不做

- **不做完整 ARIA/UIA/Windows UIA 桥、不做平台无障碍 API 对接**：语义树只是可读的投影数据，
  具体怎么接平台读屏器归宿主；本段只保证投影口径可判。
- **不做增量 `AccessibilityUpdate`**：Lumen 的调用面是纯函数（传 source + state 回整棵树），没有持久内核；
  要增量得先有会话契约，属于「分阶段依赖/增量重排」那一整段的前置。
- **不做焦点/键盘路由**（Capture/Target/Bubble、焦点片段仍是候选表里的下一段）；
  语义节点里没有 `focusable`/`focused` 字段——项目还没有焦点状态，不能编造。
- **不给 Chart / Rich 定语义**：它们不是 DSL kind（`lumen_chart`/`lumen_markdown`/`lumen_mermaid` 各自入口），
  页面源走不到；本导出只投影页面 DSL 的盒。
- **不给 Slider 编造 `adjust` 动作、不给 Dialog 自身加动作**：Slider 没有事件入口；
  Dialog 的关闭动作在合成 `Close` 盒上（读父 `on_close`，与 dispatch 同源）。
- **不给语义节点加盒字段、不产生诊断/错误码、不改 `dispatch`**（E86 纯加法；诊断归 check/render）。
- **不做 MCP 新工具**：`check_agent` A2 固定 5 个工具；语义树是 JS 导出面，agent 面本轮不动。

## 5. 读数

| 项 | 前 | 后 |
| :--- | :--- | :--- |
| 契约 | 1.36.0 | **1.37.0**（导出 11 → **12**；盒 37 字段 / 49 规则 / 10 错误码 / 12 屏语料不变；+`semanticsShape` + 8 条 `semanticsRules`） |
| `moon test` | 351 | **358**（+S43–S46 四条 + cmd/api M2BC-1..3 三条随默认收集） |
| `moon test -p cmd/api` | 89 | **92**（+M2BC-1/2/3） |
| `check_api` | 299 | **311**（+§44 a–l 十二条） |
| `check_paint` / `check_skip` | 152 / 5（基线 63） | **152 / 5（基线 63）不变**（零像素改动） |
| 变异 `mut_bc` | 无 | **5/5**（全部由 check_api §44 抓） |
| 台账 | 186 全闭 | **187 全闭**（B1 首跑期望手算错，当场关） |
| 设计过程 | 75 条 | **78 条**（本段 3 条） |
| 门禁 | 11 道全绿 | **11 道全绿** |
| kb | 574 块 | **582 块**（+规格卡 7 块 + E128 1 块） |
| 度量 | H 0.3746 / d 4.14 / loopValue 0.7419 | **H = 0.3747 healthy / d = 4.13 / loopValue = 0.7433**（187 闭 / 139 沉淀） |

## 6. 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | M2BC-1 测试期望手算错：`parent=""` 的节点数写成 3（样本里 `root` 是 Column 不进树，实为 `title` 与 `tabs` 共 2） | 首跑 `moon test` 358 中 1 失败（`cmd/api/m2bc_wbtest.mbt` M2BC-1 第 19 行 `3 == 2`）；产品代码未动，期望改 2 后 358/358、92/92、check_api 311 全绿 | 记规格卡 §6 B1 与台账 #187（minor 当场关）；`check_api` 44c/44j 与 `mut_bc` BC-3 钉住 parent 折叠口径 |

## 7. 可信基

- **E128 立**：语义树是盒表的有损投影，不是第二套几何/状态/动作表——几何与状态位必须等于同一 state 下
  `lumen_dispatch` 的盒（44g/44j）；有损省略与 parent 折链可判（44b/44c/44h/44i）；
  secure 只取盒上掩码值（44e）；actions 与 dispatch 同一条 `!en || ld` 门控（44f）；
  新导出必须升版并同步契约/api.mbt/moon.pkg/check_api/gen_agent（40a/40b/44a/44l）；
  `mut_bc` BC-1..5 各打一条判据。
- **仍可信的边界**：role 表是本项目自定的 17 类常用角色，不是完整 ARIA/UIA 映射；
  无增量更新、无焦点/键盘、无 Chart/Rich 语义；状态串口径与 dispatch 一致（空串 = 无状态段，
  要初态请传 `lumen_render` 回的 `state`）；语法坏行不挂载即缺席（诊断归 check/render）。
- **CUI 借鉴**：CUI 0.9.5 的「语义树是视觉树的有损投影」与 `SemanticsNode` 字段思想
  （`docs/CUI-借鉴笔记.md` 已更新采纳项）；增量 `AccessibilityUpdate`/UIA 桥未采纳。
- **不变的事实**：盒 37 字段 / `dispatchRules` 49 / 错误码 10 / 12 屏语料；R1 已由 ADR-009 拍板为宿主绘制；
  真窗口 / 60 fps / 字体实际渲染 / 图片解码 / 多模型 A/B / SSE 半行分块 / MoonBit 侧变异仍在 §11。
