# 规格卡 M2-M：`on_change` 执行与 `enabled` 变成状态（API 1.15.0）

> 一段一句话：**组件有了状态还不够，状态得能改别的东西。**
> 本段把 `enabled` 从「声明字段」变成「状态」（第七段 `disabled`），
> 并让 `Checkbox` / `Switch` 的 `on_change` 真的执行——「勾选同意 → 提交可用」这条链路第一次能表达。

---

## 1. 起点事实

### 1.1 实验 A：`on_change` 写了等于没写（`.csiv/exp_m2m.mjs`）

语料：

```
Column { id: "root", spacing: 12, padding: 16 }
Checkbox { id: "agree", parent_id: "root", label: "我已阅读并同意", on_change: "enable:submit" }
Button { id: "submit", parent_id: "root", label: "提交", enabled: false }
```

输出：

```
[A] 首帧  submit.en=false  state=""
[A] 点 agree  hit=true kind=Checkbox handled=true state="checked=agree" submit.en=false
[A] 结论：on_change 写了等于没写 —— 勾上了按钮还是禁用
```

翻转成功了（`handled=true`、`state="checked=agree"`），但 `submit` 仍是禁用。`on_change` 这个字段**在解析层是合法的、在运行期是死的**。

### 1.2 实验 B：`enable` / `disable` 不是动词

```
[B] 点 opener(on_tap=enable:b2)  handled=false blocked=false action="enable:b2" state="" b2.en=false
[B] 结论：enable 不是动词 —— 整串不执行，静默失败
```

`action` 原样带出来了，但 `apply_step` 不认识这个动词，整串不执行，**没有一个字说为什么**。

### 1.3 实验 C：`en` 完全由声明决定，状态里没有它的位置（`.csiv/exp_m2m2.mjs`）

```
声明未写 enabled 的按钮：
  render            → en=true
  state="disabled=b"→ en=true  回包 state="disabled=b"
  state="hidden=x"  → en=true
声明 enabled:false 的按钮：render en=false，state="" 时 en=false
```

两件事同时成立：
- 宿主手写 `disabled=b` 会被当**未知段**原样保留（M2-L 的规矩），但对 `en` 毫无作用；
- 声明的 `enabled:false` 在任何 state 下都生效。

也就是说 `en` 只有一个来源（声明），**运行期改不了它**。这是 M2-G 修 `sel`、M2-L 修 `on` 之前的同一个病，第三次出现。

### 1.4 现状不能破坏的东西

```
[D] 点声明禁用的 submit  hit=true blocked=true handled=false state=""
```

M2-J 的「禁用就地吞点击」必须继续成立，而且本段改了 `en` 的来源之后，**它必须按 state 里的禁用集合生效**，而不是按声明。

---

## 2. 为什么现在做

M2-K 让 `Checkbox`/`Switch` 首帧有状态，M2-L 让点一下能翻、状态能存。但翻完之后页面**什么都做不了**：

- 页面写了 `on_change`，库不执行（1.1）；
- 想「勾上才允许提交」，只能靠宿主自己在外面判 `state` 里的 `checked=agree` 再去改按钮的 `enabled` —— 而 `enabled` 是声明，宿主改不了（1.3）；
- 于是 `11_form` 那屏的真实诉求（填完才能提交）在 Lumen 里**无法表达**。

补上这条边之后，Lumen 第一次有「表单闭环」：输入/勾选 → 状态变化 → 别的组件跟着变。这是从「能画、能点」走到「能用」的关键一步。

---

## 3. 目标（六条）

### 3.1 `disabled` 成为第七个状态字段

```moonbit
struct UiState {
  hidden : Array[String],
  selected : Array[String],
  checked : Array[String],
  disabled : Array[String],   // 新：列出来的就是「被禁用」
  scroll : Array[(String, Int)],
  value : Array[(String, String)],
  unknown : Array[String],
}
```

段序固定：`hidden → selected → checked → disabled → scroll → value`，未知段接末尾。
理由：前四个都是「一组处于某状态的 id」，`scroll`/`value` 是「id → 值」，两类分开。

**语义与 `hidden` 完全同构**：列出来的就是被禁用；空集合不写段；`state` 里没有这一段 = **没有任何人被禁用 = 全启用**。

### 3.2 声明的 `enabled` 只是初值

- `init_disabled(nodes)`：`Button` / `Checkbox` / `Switch` 读 `enabled`，写 `false` 就把 id 收进集合；其余组件不看（只这三种支持禁用）。
- **schema 同步**：`Checkbox` / `Switch` 目前没有 `enabled` 字段（写上去会被 E1a 整行拒），本段给它们补上——`Checkbox {checked, enabled, label, on_change}`、`Switch {enabled, label, on, on_change}`，走 `tools/gen_schema.py` 重生成，`fieldsTotal` 346 → 348。
- `init_state` 调它，`render` 把这份初态作为 `state` 回给宿主。

### 3.3 `Box.en` 由 state 决定

- `mark_enabled(boxes, disabled)`：只对 `Button` / `Checkbox` / `Switch` 生效，`en = !(id ∈ disabled)`；其余组件恒 `true`（口径不变：`en==true` 不代表这个组件支持禁用，先看 `kind`）。
- 为什么扩到 `Checkbox`/`Switch`：本段必须能测「禁用的开关点了不翻」（S27g），否则 `blocker → toggle` 这个顺序在开关上没有判据守；而「不同意条款时复选框不可改」是真实需求，不是为测试造的字段。
- `mark_view(boxes, selected, checked, disabled)` 成为视图属性的唯一收口，内部顺序 `mark_selected → mark_checked → mark_enabled`。
- `enabled_of` 降级为只服务 `init_disabled`（与 `on_of` 在 M2-L 里的降级同型）。

### 3.4 两个新动词 `disable:target` / `enable:target`

- `target` 必须是真实存在的 `Button` / `Checkbox` / `Switch`，否则整步走不通（与 `show`/`check` 同纪律）。
- 幂等：已经在集合里再 `disable` 仍算成功、`state` 不变。
- 集合去重，追加顺序按动作顺序。

### 3.5 `on_change` 真的执行

`Checkbox` / `Switch` 被点中并翻转成功后，读该节点的 `on_change`：

- 有 `on_change`：把它当动作串交给 `apply_action`，在**翻转之后的新状态**上执行；
- 没有 `on_change`：行为与 M2-L 一致（翻转本身使 `handled=true`）；
- `on_change` 执行失败：**不撤销翻转**，`handled` 仍为 `true`，`state` 保持翻转后的值。理由见 §7.2。

**执行顺序钉死：`blocker` → `toggle` → `on_change` → `on_tap`。**

- `blocker` 仍最先：`enabled:false`（现在来自 `disabled` 段）的开关点了要 `blocked=true`、`state` 一个字不动，`on_change` 也不许跑；
- `toggle` 在 `on_change` 之前：`on_change` 的语义是「值变了之后」，它必须看到新值；
- `on_tap` 最后：它表示「被点了」，是最泛的一层，两条都写了就都执行。

### 3.6 契约与门禁

- `API_VERSION` → `1.15.0`；`schema/api-contract.json` 的 `renderShape.state`、`dispatchShape.state`、`dispatchRules` 同步。
- `check_api.mjs` 第 21 段（21a–21f）。
- `check_paint.py` 不改（本段无绘制改动：禁用态画法在 M2-J 已经定了）。

---

## 4. 非目标（本段明确不做）

| 项 | 为什么不做 |
| --- | --- |
| `TextField.on_change` | 输入走 `lumen_input`（M2-C 的受控输入链路），要在那条链路上加「值变了之后」的钩子，是另一段 |
| `Slider` / `Tabs` 的 `on_change` | 它们的状态（`value` / `active`）还没建，先有状态才谈变化 |
| `Dialog.on_close` | 需要「关闭」这个动作与 Dialog 生命周期，牵扯可见性之外的语义 |
| `on_change` 失败时回滚翻转 | 见 §7.2：副作用失败不该把用户点下的勾去掉 |
| `dispatchShape.diags` 强诊断 | 改回包形状（第 10 字段），单独一段做 |
| `disabled` + `selected` / `tone` 的组合画法 | 禁用态只有一种灰（M2-J 定的），组合样式要重新设计色板 |
| `Button.loading` | 另一个状态，另一个语义 |

---

## 5. 用例与门禁（先红）

### 5.1 `moon test`（`probe/lumen-moon/m2m_wbtest.mbt`）

| 编号 | 钉什么 | 红的样子 |
| --- | --- | --- |
| S27 | `disabled` 段读写：去重、空集合不写段、与其它段共存 | `UiState.disabled` 不存在 → 编译错 4044 |
| S27b | 六段齐时段序 `hidden;selected;checked;disabled;scroll;value` | 编码顺序错 |
| S27c | `disable` / `enable` 幂等；`target` 不存在或非三种组件走不通 | 动词不认识 → 整串不执行 |
| S27d | `en` 由 state 决定：声明 `enabled:false`，但 state 无 `disabled` 段 → `en=true` | `en` 仍是 false |
| S27e | `on_change` 真执行：点 Checkbox → `submit.en` 从 false 变 true | `on_change` 被忽略 |
| S27f | `on_change` 失败不撤销翻转；`handled` 仍 true | 翻转被回滚 |
| S27g | 顺序：禁用的 Checkbox 点了不翻、`on_change` 不跑（`blocked=true`） | 翻转绕过 blocker |
| S27h | `on_change` 在**新状态**上执行（用 `togglecheck` 之外的动词验证） | 看到旧状态 |

### 5.2 `cmd/api`（`cmd/api/m2m_wbtest.mbt`）

| 编号 | 钉什么 |
| --- | --- |
| A29 | `render` 的首帧 state 折进 `enabled:false`（`disabled=submit`） |
| A30 | 点 Checkbox 的 `on_change` 跨边界生效：回包盒表里 `submit.en=true` |
| A31 | 宿主不递回 state 时 `enabled:false` 失效——**把危险的默认显式断言下来**，不许沉默 |
| A32 | 点禁用按钮仍 `blocked=true`（M2-J 不回归），且 `state` 一字不动 |

### 5.3 门禁第 21 段（`check_api.mjs`）

| 编号 | 判据 |
| --- | --- |
| 21a | 控制变量（state 侧）：同一份声明，只改 state 里有没有 `disabled` 段，两盒差异键**恰好只有 `en`**（E59） |
| 21b | `on_change` 真执行：点 `agree` 后 `submit.en === true`，且 state 含 `checked=agree` |
| 21c | 顺序：`blocked` 时 `on_change` 不跑（禁用开关点了，`submit.en` 不变） |
| 21d | `on_change` 幂等/可逆：勾上→`disable`，取消勾选→`enable` 若页面写了两条，两次点击后 `en` 回到 true |
| 21e | 真语料零副作用：11 屏 0 拒绝、96 盒、无一个 `en=false`（语料零 `enabled:false`） |
| 21f | 版本一致：render 回包 `1.15.0` == 契约 `apiVersion` |

### 5.4 变异检验（`mut_m2m_sandbox.py`，隔离副本内跑）

| 变异 | 必须被谁抓 |
| --- | --- |
| MUT-1 `mark_enabled` 恒 true | 21a（差异键消失） |
| MUT-2 `mark_enabled` 恒 false | 21a / 19c（非 Button 也变 false） |
| MUT-3 `init_disabled` 不折声明 | A29 / 21a |
| MUT-4 `on_change` 不执行 | 21b |
| MUT-5 `on_change` 放在 `toggle` 之前（用旧状态） | S27h |
| MUT-6 `disable` 动词不校验 `kind` | S27c（对 `Text` 用 `disable` 应失败） |
| MUT-7 schema 没给 Checkbox/Switch 补 `enabled` | 语料写入 `enabled:false` 被 E1a 整行拒，S27g 的盒子里根本没有那个开关 |

---

## 6. 风险与回退

| 风险 | 应对 |
| --- | --- |
| `en` 改由 state 决定后，**宿主不递回 state 会让禁用失效**（能误点删除） | 这是本段最大的风险，见 §7.1：契约用最强措辞、门禁 A31 显式断言这个事实、`play.html` 与 11 屏生成都走真实链路 |
| `UiState` 从六字段变七字段，所有字面量要补 | 与 M2-L 同样的机械改动；这次先写脚本一次性补齐（含 `value:` 为变量的写法，M2-L 在这里踩过两次） |
| `mark_view` 从三参变四参，七处调用点 | 一次性脚本接线，改完 `moon test` 必须仍 140/140 |
| `on_change` 里的动作串写错，点击变成「翻转成功但副作用静默失败」 | 明示不做回滚（§7.2），但 `state` 一定如实反映翻转结果；副作用失败的诊断留给后续 `diags` |

**回退方式**：本段所有改动都在 `event.mbt` / `layout.mbt` 与调用点接线层，`git revert` 单个提交即可回到 1.14.0 的行为，无数据迁移。

---

## 7. 诚实边界（写清楚，不许糊）

### 7.1 危险的默认：不递回 state 就等于「全部可用」

`disabled` 段缺失 = 没人被禁用。这条与 `checked` 完全同构，但**后果严重得多**：勾选态错了只是显示错，禁用态错了是**能误点危险按钮**。

所以：
- 契约 `renderShape.state` 的说明用最强措辞（「不递回 = 禁用全部失效」）；
- 门禁 21f/A31 把「不递回时 `en` 会变 true」**显式断言下来**，不让它成为没人知道的坑；
- 不在库里做「state 为空就回落到声明」的兜底——那会让「state 是唯一真相」这条刚落地的规矩第三次破功（M2-G、M2-L 各破过一次）。

### 7.2 `on_change` 失败不回滚翻转

翻转是控件本体语义（用户点下去了，勾就该在），`on_change` 是副作用。副作用失败就把勾去掉，用户看到的是「我点了但没反应」，比「点了，勾上了，但后面那步没成」更难排查。

因此：`on_change` 走不通时，`handled` 仍为 `true`，`state` 停在翻转后的值，失败本身**暂时不可见**——这条是本段最大的可见性缺口，明写在这里，不假装有诊断。

### 7.3 只覆盖两个组件

`on_change` 只在 `Checkbox` / `Switch` 上生效（它们的「变化」等于「翻转」，语义无歧义）。`TextField` / `Slider` / `Tabs` 的 `on_change` 仍然写着不生效——**这是明确的不支持，不是 bug**，但文档必须说出来。

### 7.4 `disable` 只认三种组件

`mark_enabled` 只对 `Button` / `Checkbox` / `Switch` 生效，其余组件恒 `true`。`disabled` 段里写了别的 kind 的 id 也不会报错（库不替宿主判断），但那个 id 没有任何效果——与 `checked` 段里写 `Text` 的 id 同型。

`Slider` / `Tabs` / `TextField` 没有 `enabled` 字段，也不在本段范围。

### 7.5 段序变更的兼容性

`disabled` 插在 `checked` 与 `scroll` 之间。旧串（1.14.0 的 `hidden;selected;checked;scroll;value`）能被新版本读（`parse_state` 按键认段，不依赖位置），新串给旧版本会多出一个未知段（被当 `unknown` 保留，不影响语义）。**双向兼容**，但版本号必须升，因为宿主如果按位置切段就会错——契约里明写「按 `;` 切段、按 `=` 认键，不许按位置」。

---

## 8. 实测结果

### 8.1 落地清单

| # | 文件 | 改动 | 结果 |
| --- | --- | --- | --- |
| 1 | `schema/lumen-schema.json` | `Checkbox`/`Switch` 补 `enabled`（KBool） | `fieldsTotal 346 → 348`，`gen_schema.py` 幂等重生成 |
| 2 | `probe/lumen-moon/event.mbt` | `UiState` 加 `disabled`（第六段，排 `checked` 后）；`parse_state` local+分支+七字段返回；`encode_state` 段；`init_disabled`；`init_state` 七字段；`apply_step` 的 `disable`/`enable` 动词；`dispatch` 的 `on_change` 执行 | 编译通过，`UiState` 字面量补 20 处 |
| 3 | `probe/lumen-moon/layout.mbt` | `enabled_of` 从「只 Button」扩到 Button/Checkbox/Switch；`mark_enabled`；`mark_view` 三参→四参 | `mark_view` 九处调用点接线 |
| 4 | `probe/lumen-moon/m2m_wbtest.mbt` | S27 / S27b / S27c / S27d / S27e / S27f / S27g / S27h | 全绿 |
| 5 | `probe/lumen-moon/cmd/api/m2m_wbtest.mbt` | A29 / A30 / A31 / A32 | 全绿 |
| 6 | `tools/check_api.mjs` | 第 21 段 21a–21f；并修 18a/21b/21c/21d 的空指针（E70） | `21 段 RESULT OK` |
| 7 | `schema/api-contract.json` | 1.14.0 → 1.15.0：`note`、`renderShape.state`（v6 段序）、`dispatchShape.state`/`handled`、`dispatchRules` 25 → 29 条 | 与 `API_VERSION` 一致（21f 钉） |
| 8 | `tools/check_tests.py` | 基线 140 → 152、`cmd/api` 57 → 61 | 与实测一致 |
| 9 | `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION = "1.15.0"`；三处 `mark_view` 加 `st0.disabled` | — |

### 8.2 用例与门禁

- `moon test` **152/152**（140 → 152，新增 8 条 S27 族）；`cmd/api` **61/61**（57 → 61，A29–A32）
- `check_api` **21 段 RESULT OK**（20 → 21）；`check_paint` 12 项红 0（本段无绘制改动）
- 11 屏 **96 盒、0 拒绝**，且 **0 个 `en=false`、0 个 `disabled` 段**（21e）
- `gate.py` **8 道全绿**

### 8.3 变异（`python .csiv\mut_m2m.py <1..7>`）

| 变异 | 结果 | 谁抓的（红行） |
| --- | --- | --- |
| MUT-1 `mark_enabled` 恒 true | CAUGHT | `check_api` 18a `[true,"sub",true,false,"sub","hidden=tip",true]` |
| MUT-2 `mark_enabled` 恒 false | CAUGHT | `check_api` 18b（`handled=false, blocked=true` 的完整回包切片） |
| MUT-3 `init_disabled` 不折声明 | CAUGHT | `check_api` 18a |
| MUT-4 `on_change` 不执行 | CAUGHT | `check_api` 21b `["disabled=submit","checked=agree;disabled=submit",false,true]` |
| MUT-5 `on_change` 用翻转前的状态 | CAUGHT | `check_api` 21b `["disabled=submit","",true,true]` |
| MUT-6 `disable` 不校验 kind | CAUGHT | `moon test` S27c `:104 FAILED: true != false` |
| MUT-7 schema 撤掉 `enabled` | CAUGHT | 修 E70 后 `check_api` 明确红 `FAIL 18a 目标盒 sub 根本不存在（rejected=1）`；修之前是 `TypeError`（红行数 0） |

**7/7 CAUGHT，每条都有明确红行。**

### 8.4 三件记账事（已登记并关闭）

1. **major GATE**：变异脚本被外部 kill 后源码停在变异态，启动无自检。→ `mut_m2m.py` 加 `selfheal()`；判据 **E69**。
2. **major GATE**：`check_api` 18 段在语料被整行拒时解引用 `undefined` 崩溃、红行数 0。→ 18a/21b/21c/21d 全部加空保护并显式 `bad`；判据 **E70**。
3. **minor VERIFY**：21d 把 toggle 语义写成「连点两次不变」；A29/A30 的 `en:true` 计数误判字段定义域（`en` 对每个盒都存在）。→ 判据改为「副作用不漂移」与计数 3；口径补进 **E55 附注**。

### 8.5 度量

`p=0.5`（9/18，本项目最高，口径见 `设计概要.md` §10）· `c=0.98`（49/50，由新沉淀的 `tools/cov_delta.py` 算）· `d=4.91`（69 条，沿用窗口）· `e=0.0`（62/69 可判）· `τ=0.0178`（29 样本）→ **`H=0.2737 healthy`**，`loopValue 0.5968`（62 闭 / 37 沉淀）。

### 8.6 与规格的偏差（诚实记录）

1. **§5.3 原 21d 的判据不可实现**：原写「勾上→`disable`、取消→`enable` 若页面写了两条」，
   但 schema 里 `on_change` 只有**一条**动作串，页面无法按方向写两条。改为「副作用不漂移」。
   若将来要支持方向相关动作，需要改 schema（两个字段），那是另一段的事。
2. **`disabled` 的生效范围**：规格 §3 原写「只 Button」，实现时扩到 Button/Checkbox/Switch——
   因为「勾选同意 → 提交可用」要求开关本身也能被禁用（S27g 的判据需要），
   且 schema 已给两者补了 `enabled`。
3. **`init_disabled` 的判据**（`!bool_field(..., true)`）与 `Box.en` 老口径一致：
   写 `false` 才禁用，不写/写 `true` 都可用。这条在 M2-M 之前只对 Button 生效。

