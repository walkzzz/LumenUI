# CUI（苍翠）借鉴笔记（M2-BA 起）

> 来源：<https://gitcode.com/CangjieArts/CUI>（仓颉桌面 GUI 框架；本次读的是 CUI 0.9.5 的
> `README.md`、`docs/cui-architecture-deep-dive.md`、`docs/modern-GUI-insights-and-analysis.md`
> 等文档与目录结构）。这是**借鉴笔记**，不是移植计划——Lumen UI 的边界由 ADR-009 定在「盒表契约 +
> 宿主绘制」，CUI 的许多机制属于自渲染桌面框架内部，不能直接搬。

## 一、CUI 的核心思想（读文档后的五条）

1. **短命 Widget，持久 Element**：应用写声明式 UI，内核保留带代际身份的 Element、自动组合作用域与
   渲染节点；状态读取被运行时收集成依赖，分 build / measure / layout / paint 四个阶段，
   只重跑脏路径，干净子树直接复用上次提交；失败时旧依赖/旧结果仍保持可失效。
2. **状态是事务而不是可变盒子**：`State` 批量合并同一次事务内的多次写入、有等价策略过滤净零事务；
   `DerivedState` 是惰性依赖图；`Binding`/`Lens` 保持单一事实源并检查定律；外部效果用
   `EffectReducer`/`EffectStore` 显式建模，不把异步魔法塞进状态层。
3. **一帧是原子提交**：build/layout/事件拓扑/焦点/overlay/语义树/场景命令同一版本提交；
   `Overlay` 按声明顺序与 owner 管理、可嵌套；语义树是视觉树的**有损投影**（role/label/value/
   bounds/action + 父子与空间/动作索引），增量产出 `AccessibilityUpdate`。
4. **绘制顺序与遮挡层序是同一套协议的一部分**：CUI 用 ScenePatch/命令槽缓存并重放绘制命令，
   `PaintOutset` 显式声明盒外绘制域；浮层/后置内容不是「全局最后统一画」的例外，而是随它所属的层
   一起提交。**本段（M2-BA）采纳的就是这一条**：Lumen 的 Tabs 指示条/滚动条在遮罩分裂时
   必须随所在遮挡层绘制——遮罩下的先画（一起被蒙灰），遮罩上的才在遮罩之后，不能一律最后画。
5. **文本与性能都讲证据纪律**：文本层处理扩展字素簇、IME 锚点、可视行缓存；
   性能层按需唤醒、显示列表有界退避、damage 宁可少用不可错用；基准用同轮正逆序 A/B、
   中位数/MAD/P95、环境不可比时返回 `inconclusive`，不用微基准代替真实结果。

## 二、与 Lumen UI 的边界对照

| 面 | CUI（自渲染桌面框架） | Lumen UI（协议 + 两参考宿主） |
| :--- | :--- | :--- |
| 运行形态 | 仓颉内进程内自渲染（SDL3） | MoonBit 核产出盒表 JSON；像素归宿主（Canvas / Pillow），ADR-009 |
| 状态 | `State`/`ModelStore`/`Effect` 渐进式、进程内 | 状态串（`hidden/selected/scroll/value/checked/disabled/drag`），纯函数 `lumen_dispatch` |
| 增量 | 持久 Element + 分阶段依赖 + 场景槽 | 当前每次 `dispatch` 全量重挂/重排/平移（§11 明确边界） |
| 浮层/遮挡 | Overlay 栈 + Portal，绘制命令原子提交 | `Dialog.mask` 整屏两趟 + 后置层（M2-W/M2-AA/M2-BA） |
| 无障碍 | `SemanticsNode` 投影 + Windows UIA | `lumen_semantics(source, state)` 有损语义投影（M2-BC）；Windows UIA 归宿主/未做 |
| 焦点/键盘 | 焦点片段 + Capture/Target/Bubble 路由 | `focus` 状态段 + `lumen_key`（Tab/Shift+Tab/Enter/Space，按 id 激活不走坐标，M2-BD）；Capture/Bubble 阶段与焦点陷阱未做 |
| 文本编辑 | 内置编辑态、选区、IME 锚点、扩展字素簇 | 单行输入整串在状态串；光标/选区/IME 归宿主 |

结论：**不能因为 CUI 有 Element 内核就把 Lumen 改成自渲染**（会推翻 ADR-009 与盒表契约）；
可借的是**层序/语义投影/文本单位/性能证据纪律**这些与「盒表契约」不冲突的部分。

## 三、已采纳（M2-BA / M2-BB / M2-BC / M2-BD / M2-BE）

- **后置层随遮挡层**：`lumen_canvas.js` 的 `figure()` 与 `paint_layout.py` 的 `render()` 都把
  「Tabs 指示条 + 滚动条」按 `maskSplit` 的 outer/inner 分组绘制：
  `outer 盒+后置层 → 遮罩 → inner 盒+后置层`。
  遮罩下的指示条/滚动条被蒙灰，Dialog 内的保持原色。详见 `docs/规格卡-M2-BA-mask-overlay.md`。
- **扩展字素簇的字数口径（M2-BB）**：`max_chars` 截断与 `secure` 掩码共用一个
  `grapheme_clusters`（常用子集：组合音标/变体选择符/肤色修饰/键帽组合/ZWJ 序列/国旗对/CRLF），
  一簇算一个字/一个点；同时修掉 `layout_json` 的 `esc` 按 UTF-16 码元切片丢失 emoji 的缺陷（B1）。
  详见 `docs/规格卡-M2-BB-grapheme-clusters.md`。
- **语义树有损投影（M2-BC）**：新增导出 `lumen_semantics(source, state)`，从同一 state 下与
  `lumen_dispatch` 同一条流水线的盒表投影出 `{version, nodes:[{id,role,parent,label,value,x,y,w,h,
  disabled,checked,selected,busy,actions}]}`（扁平数组、parent 折到最近入树祖先；
  结构容器/Divider/滚出视口的不进树；secure 只取盒上掩码值、绝不读 state 明文；
  actions 只列真能执行的）。契约 1.36.0 → **1.37.0**（导出 11 → 12），
  详见 `docs/规格卡-M2-BC-semantics.md` 与 E128。CUI 的增量 `AccessibilityUpdate` / UIA 桥没有搬。
- **焦点片段与无坐标键盘路由（M2-BD）**：焦点是状态串的一个新段 `focus=<id>`（v7）；新增导出
  `lumen_key(source, state, key)`：Tab/Shift+Tab 在「可聚焦 == 语义 actions 非空」的盒表顺序里
  环绕移焦，Enter/Space 按焦点 id 激活（与 dispatch 同一套本体 toggle/select → on_change → on_tap，
  Close 读父 on_close，但不走坐标）；焦点不改几何；`lumen_semantics` 第 15 字段 `focused`。
  契约 1.37.0 → **1.38.0**（导出 12 → 13），详见 `docs/规格卡-M2-BD-focus-key.md` 与 E129。
  M2-BE 补上**焦点环**（第 38 盒字段 `fo` + 两侧 2px INK 内描边，契约 1.39.0，见
  `docs/规格卡-M2-BE-focus-ring.md` 与 E130）；CUI 的 Capture/Target/Bubble 三阶段传播仍没有搬
  （Lumen 没有声明式监听器树）。
- **模态焦点圈 + Escape（M2-BF）**：借 CUI「Overlay 按声明顺序与 owner 管理 + 焦点作用域」的最小一条——
  可见且 `mask=true` 的 Dialog 取盒表最后一个为作用域，Tab/Shift+Tab 只在其 `parent` 链子树的可聚焦节点里
  环绕（作用域外焦点按无效清掉）；Escape 走该 Dialog 的 `on_close`（与 Close 盒同一个 `apply_action`），
  成功即清掉子树内焦点。契约 1.39.0 → **1.40.0**（仅 `lumen_key` 行为：`keyRules` 8 → 9；盒 38 / 语义 15 /
  导出 13 / 规则 49 / 错误码 10 / 12 屏 / 像素全不变），详见 `docs/规格卡-M2-BF-modal-focus.md` 与 E131。
  通用焦点陷阱、叠层焦点恢复、三阶段传播仍未搬。
- **方向键焦点导航（M2-BG）**：`lumen_key` 认 `ArrowUp`/`ArrowDown`/`ArrowLeft`/`ArrowRight`——从当前
  焦点盒按方向在作用域内选最近的可聚焦候选（盒中心严格越界；`score = 主轴 + 2×垂直偏差`；并列取垂直
  偏差小者再取盒表顺序）；无焦点/无候选 handled=false 不改焦点（不环绕）。契约 1.40.0 → **1.41.0**
  （仅 `lumen_key` 行为：`keyRules` 9 → 10；盒 38 / 语义 15 / 导出 13 / 规则 49 / 错误码 10 / 12 屏 /
  像素全不变），详见 `docs/规格卡-M2-BG-arrow-focus.md` 与 E132。

## 四、未采纳、留给后续的候选（带触发条件）

| 候选 | CUI 的出处 | 为什么本段不做 | 什么时候值得做 |
| :--- | :--- | :--- | :--- |
| ~~语义树投影（`lumen_semantics`）~~ | **已由 M2-BC 采纳**（`lumen_semantics(source, state)`：盒表的有损投影，14 字段节点；见 `docs/规格卡-M2-BC-semantics.md`）；增量 `AccessibilityUpdate`/UIA 桥未做 | — | — |
| ~~扩展字素簇的 `max_chars` / 掩码~~ | **已由 M2-BB 采纳**（常用子集 `grapheme_clusters`；见 `docs/规格卡-M2-BB-grapheme-clusters.md`） | — | — |
| ~~焦点与键盘路由~~ | **已由 M2-BD 采纳**（`focus` 状态段 + `lumen_key` 的无坐标键盘路由；见 `docs/规格卡-M2-BD-focus-key.md`）；**M2-BF 已采纳最小模态焦点圈 + Escape**（见 `docs/规格卡-M2-BF-modal-focus.md`）；Capture/Target/Bubble 三阶段与通用焦点陷阱未做 | — | — |
| 分阶段依赖/增量重排 | Element 四阶段依赖、干净子树复用 | Lumen 的 `dispatch` 是纯函数接口，没有持久内核；先得定宿主会话契约 | 长列表/高频事件成为真实成本，且有可复现基准时 |
| Lazy 虚拟化 | `LazyColumn` + 变高 Fenwick 索引 | 需要新布局模型与盒表「未物化」语义，牵动 12 屏基线 | 长列表真实出现（当前语料最长 10_feed 6 行） |
| 设计令牌 Theme | Theme/FontSizes/Spacing/Radii/Motion | 与绘制边界（ADR-009）和盒字段契约交叉，需单独设计 | 多主题/暗色模式成为需求时 |
| 基准正逆序 A/B + `inconclusive` | 性能工程的证据纪律 | 本段是 1px 级层序修复，不是性能改动 | 下一次做性能段时作为验收方法 |
