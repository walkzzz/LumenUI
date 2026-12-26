# 规格卡 · M2-L `checked` 段与点击翻转（API 1.14.0）

- 里程碑：M2-L
- 上游：M2-K（`Box.on` 首帧开关态，API 1.13.0）
- 形态：状态机扩段 + 交互补全 + 一处「不许静默丢弃」
- 日期：2026-12-26

---

## 1. 现象：M2-K 只做了「首帧」

M2-K 让 `Checkbox`/`Switch` 第一次有状态。但它只到**首帧**为止。

`.csiv/exp_m2l.mjs`（走 `lumen_dispatch` 观察，`lumen_render` 只吃一个参数）：

    === 1. 点一下现在会怎样 ===
      点 cb: hit=true id="cb" kind="Checkbox" handler="" action="" handled=false state=""
      点 sw: hit=true id="sw" kind="Switch"   handler="" action="" handled=false state=""

    === 2. state 里的未知段会被保留吗 ===
      输入 "checked=cb"           → 回包 state=""              cb.on=false
      输入 "checked=cb,sw"        → 回包 state=""              cb.on=false
      输入 "hidden=sw;checked=cb" → 回包 state="hidden=sw"     （checked 段被吞）
      输入 "foo=bar"              → 回包 state=""              被吞，无诊断

    === 4. 声明侧的 checked 与 state 谁说了算 ===
      声明 checked:true + state "checked=" → cb.on=true（state 完全不影响 on）

    === 5. 戳一下 ===
      点声明 checked:true 的 Checkbox → handled=false state="" cb.on=true
      （点完还是声明值，库不知道你点过）

三条事实，对应三个必须修的洞：

| 事实 | 病 |
| --- | --- |
| 点 `Checkbox`/`Switch` → `handled=false`、`state` 空 | **控件不可交互**，画了个开关但点不动 |
| `checked=` / `foo=` 段被规范化丢掉、`rejected=0`、无诊断 | **静默丢弃**：宿主写了、库扔了、谁也不说 |
| `Box.on` 直接来自声明 `on_of(node)`，state 完全不参与 | **初态与运行态不同源**——这正是 M2-G 在 `sel` 上修过的同一个病，`on` 又犯了一次 |

第三条是本段真正的根。M2-G 的结论是「`visible`/`selected` 声明折进 state，state 成为唯一真相」，
`mark_selected` 是**覆盖**语义（`sel = id ∈ st.selected`）。而 `Box.on` 走的是另一条路——
直接读节点声明，这辈子不看 state。于是「点一下」在结构上无处落脚。

---

## 2. 为什么必须现在做

`Switch` 画出来了、`Checkbox` 勾出来了，用户会去点。点了没反应，比没画出来更糟：
没画出来是「还没做」，画出来点不动是「坏了」。M2-K 的诚实边界已经写了「点一下不翻转」，
但那是一条**必须很快消掉**的债，不是可以长期挂着的边界。

同时第二条（静默丢弃）与 M2-F 的 `show` 撒谎是同族：**库不许替宿主悄悄做主**。
M2-F 的结论是「`handled` 不许为『什么也没发生』撒谎」；这一条是「state 不许替宿主删他的段」。

---

## 3. 目标

1. `UiState` 加第五段 `checked : Array[String]`，段名 `checked`，编码位置在 `selected` 之后
2. `init_checked(nodes)`：`Checkbox{checked:true}`、`Switch{on:true}` 的 id 折进初态
3. `mark_checked(boxes, checked)`：`Box.on = id ∈ checked`，**覆盖** `on_of` 的结论
   —— `on_of` 从此只服务 `init_checked`，不再直接决定盒表
4. 动词 `check:x` / `uncheck:x` / `togglecheck:x`
   - `check` 已在集合里 → 幂等，`handled=true`
   - `uncheck` 不在集合里 → 幂等，`handled=true`
   - `togglecheck` 翻转
   - target 不存在 → `handled=false`（与 `show` 同纪律：不许静默成功）
   - target 不是 `Checkbox`/`Switch` → `handled=false`（不假装有语义）
5. **点 `Checkbox`/`Switch` 自动翻转**（不要求写 `on_tap`），`handled=true`
6. 未知 state 段不再丢弃：原样保留在回包 state 里

明确**不**做（见 §4）。

---

## 4. 非目标

- **`dispatchShape` 加 `diags`**：这是「未知段要报错」的正解，但它改回包形状（第 10 字段），
  而本段已经有段序变化 + 交互语义变化，两件形状变更叠在一段里会让回滚面过大。
  本段先做「保留」（库无权替宿主删段），把「主动报告」记为后续项，写进诚实边界。
- **`Tabs.active`**：仍不做。理由同 M2-K §4——它是索引，要先有「段」实体。
- **`on_change` 的执行器**：`Checkbox.on_change` / `Switch.on_change` 字段存在，本段不接。
  动词式（`togglecheck:x`）已经覆盖能力，`on_change` 是另一套 callback 语义，混进来会分裂。
- **`Radio` 语义**：`Checkbox` 多个可以全开，不做「同父只一个」——那是 `selected`/`Tabs` 的事。
- **`enabled:false` 的 `Checkbox`**：由 M2-J 的 blocker 统一拦，本段不另写判据，
  但要在变异里确认 toggle 没有绕过 blocker（顺序：blocker → toggle → on_tap）。

---

## 5. 测试清单（先红后绿）

### 5.1 单元（`m2l_wbtest.mbt`）

| 编号 | 钉什么 | 断言要点 |
| --- | --- | --- |
| S26 | `checked` 段能读能写 | `parse_state("checked=cb,sw")` 得两元素；`encode_state` 回同串；空集合不写段 |
| S26b | 段序稳定 | `hidden;selected;checked;scroll;value` 五段齐时编码顺序固定 |
| S26c | `check`/`uncheck`/`togglecheck` 三动词 | 幂等两例 + 翻转两例；**集合内元素不许重复** |
| S26d | target 不存在 → `handled=false`，state 不变 | 与 `show` 同纪律 |
| S26e | target 不是开关 → `handled=false` | 对 `Button` 用 `togglecheck` 必须走不通 |
| S26f | `Box.on` 由 state 覆盖声明 | 声明 `checked:true` + `state="hidden=__"`（无 checked 段）→ 首帧仍是 true；`state` 里有别的段但无 `checked` → **必须变 false**（state 是唯一真相） |
| S26g | 未知段保留 | `state="foo=bar"` → 回包 `state` 仍含 `foo=bar`；`foo=bar;hidden=x` → 两段都在 |
| S26h | 点 `Checkbox` 自动翻转 | `handled=true`、`state` 出现 `checked=cb`；再点一次 → `checked` 段消失 |

**S26f 是本段最容易写错的判据**：它要求「state 里没有 `checked` 段」= 全部关，
而声明的 `checked:true` 只在 `init_state`（state 为空）时生效。
这条会把 M2-K 的 `on_of` 路径当场证伪。

### 5.2 跨边界（`cmd/api/m2l_wbtest.mbt`）

| 编号 | 钉什么 |
| --- | --- |
| A25 | 回包 `state` 里出现 `checked=cb`；`boxes` 里 `cb.on=true` 与之同源 |
| A26 | 点 `Switch` 一次 → `handled=true` 且 `state` 含 `checked=sw`；`boxes` 的 `sw.on=true` |
| A27 | `enabled:false` 的 `Checkbox` 点了不翻转（`blocked=true`、`state` 不变）——**钉住 blocker 在 toggle 之前** |
| A28 | `lumen_version()=="1.14.0"` |

### 5.3 门禁第 20 段（`check_api.mjs`）

| 段 | 断言 |
| --- | --- |
| 20a | 点 `Checkbox` → `handled=true`、`state` 含 `checked=`、`boxes.on=true` 三者同时成立 |
| 20b | 再点一次 → `state` 里 `checked` 段消失、`boxes.on=false`（**往返**，不是单向） |
| 20c | 声明 `checked:true` + 宿主传「无 checked 段」的 state → `on=false`（state 是唯一真相） |
| 20d | `state="foo=bar"` → 回包仍含 `foo=bar`（不静默丢弃） |
| 20e | 真语料 11 屏仍 0 拒绝、96 盒、无 `checked` 段（零副作用） |
| 20f | 段序稳定：`hidden;selected;checked;scroll;value` |

---

## 6. 风险与回退

| 风险 | 回退 |
| --- | --- |
| `Box.on` 改为 state 派生，可能让「没传 state 的宿主」看到 `on` 变 false | `init_state` 仍折声明，`render` 回包 state 自带 `checked=`，宿主照抄即正确；门禁 19e/20e 双向盯 |
| 五段 state 让老宿主按位置解析出错 | state 一直是 `分号分段 + 键名`，不是按位置；契约里段序写明，`check_api` 20f 钉住 |
| 未知段保留可能让「僵尸段」永久留着 | 这是宿主的责任；库无权替他删。记进诚实边界 |
| 自动翻转破坏「Button 无 on_tap 不动作」的一致性 | 不同类：Button 的动作是业务动作，Checkbox 的翻转是自身状态。规格卡明写这条区别 |

---

## 7. 诚实边界

- **翻转不写回声明**：`Box.on` 只反映 state，源码里那句 `checked: true` 永远是「初值」，
  不会被改写。宿主若拿源码重新渲染（不传 state），会回到初值。
- **未知段只保留、不报警**：库不主动报「你拼错了」，只把段原样留着。强诊断要等 `dispatchShape.diags`。
- **`on_change` 不执行**：字段在 schema 里，本段不接。
- **`Tabs.active` 仍未做**。
- **自动翻转只对 `Checkbox`/`Switch`**，且走 `lumen_dispatch`；宿主自己处理点击则不经过库。

---

## 8. 实测结果

**落地清单（与 §3 目标逐条对应）**

| 目标 | 落点 | 证据 |
| --- | --- | --- |
| 第五段 `checked` | `event.mbt` `UiState.checked` + `parse_state`/`encode_state`（排在 `selected` 之后） | S26 / S26b |
| 六段兜底 `unknown` | `UiState.unknown`，未知段原样接在编码末尾 | S26g / A27 / 20e |
| `init_checked` 折声明 | `init_checked(nodes)`，`init_state` 调它 | S26f / A25 |
| `mark_checked` 覆盖声明 | `mark_view(mark_selected(…), checked)` 收口，`Box.on = id ∈ checked`；`on_of` 降级为只服务 `init_checked` | S26f / MUT-1、MUT-2 |
| 三动词 `check`/`uncheck`/`togglecheck` | `apply_step`，幂等 + 翻转 + 集合去重 | S26c |
| target 不存在 / 不是开关 → `handled=false` | 同 `show` 纪律 | S26d / S26e / A28 |
| 点 `Checkbox`/`Switch` 自动翻转 | `dispatch` 命中后先过 blocker（M2-J），再 toggle，再 `on_tap` | S26h / A26 / 20c / A27（M2-J 的 `enabled:false` 仍挡得住） |
| 未知段不再丢弃 | `parse_state` 的 else 分支 | S26g / 20e |
| API 1.14.0 | `cmd/api/api.mbt` `API_VERSION` + 契约 `schema/api-contract.json` | 19f / A28 |

**用例与门禁**

| 项 | 结果 |
| --- | --- |
| `moon test` | **140 / 140**（库包 83 含 S26–S26h，`cmd/api` 57 含 A25–A28） |
| 门禁第 20 段 | **20a–20f 全绿**（`node tools/check_api.mjs` → `RESULT OK`） |
| 全套门禁 | **8 道全绿**（`python tools/gate.py`；本段新增第 0 道 `build_js`，见下） |
| 真语料零副作用 | 11 屏 0 拒绝、96 盒、`on` 全 false、无 `checked` 段（20f） |

**变异检验（6/6 CAUGHT，隔离副本 `D:\temp\lumen-mut` 内跑）**

| 变异 | 被谁抓 | 红行 |
| --- | --- | --- |
| MUT-1 `mark_checked` 恒 false | `check_api` | `FAIL 19a 差异不止 on 或 on 没生效：[false,false,[]]` |
| MUT-2 `mark_checked` 恒 true | `check_api` | `FAIL 19a …：[true,true,[]]` |
| MUT-3 `init_checked` 不折声明 | `check_api` | `FAIL 19a …：[false,false,[]]` |
| MUT-4 `dispatch` 不自动翻转 | `check_api` | `FAIL 20c 自动翻转不对：t1=["Checkbox","",false,"",false] t2=[false,"",false]` |
| MUT-5 未知段丢弃 | `check_api` | `FAIL 20e 未知段被吞：["",2,"hidden=nope",2]` |
| MUT-6 encode 不写 `checked` | `check_api` | `FAIL 20b state 未接管 on：state="" first=[true,true] keep=[false,false] kill=[false,false]` |

MUT-1/MUT-2 的红行数字不同（`[false,false,[]]` vs `[true,true,[]]`），说明判据分得清「没生效」和「全生效」——沿用 E59 的控制变量口径。

**本段两件必须记账的事（已写进准出判据 E63–E67）**

1. **门禁此前没有任何构建步骤**。`check_api` 读 `assets/render/lumen_api.js`、`build_viewer` 读 `_build/.../web.js`，都是上一次构建的残留。实测撞到：`mark_checked` 被改成恒 false 时 `check_api` 仍 `RESULT OK`，只有 `moon test` 红。已给 `gate.py` 加第 0 道 `build_js`（重建 js 产物并拷到 `assets/render/`），门禁自己也得穿过构建这道门。
2. **变异脚本必须能自恢复，且不许并发**。本段实测两次事故：脚本中途被中断，`layout.mbt` 停在 MUT-1 的 `on = false`，`.bak` 还留在树上；随后另一个变异进程并发跑同一份源码，文件在 `in_list_of` / `false` / `true` 之间反复跳，期间 `moon test` 时绿时红。最终改成：**恢复只从内存原文写回（不写 `.bak`）** + **在隔离副本里跑**，主仓只读。

