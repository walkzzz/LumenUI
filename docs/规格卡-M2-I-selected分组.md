# 规格卡 M2-I：`selected` 的两个入口必须给同一个答案

> 风险档位：**M**
> 前置：M2-H（API 1.10.0，门禁 16 段，`moon test` 110 / `cmd/api` 47，`gate.py` 六道全绿）
> 状态：SPECIFY

## 1. 现象：同一个「选中」，声明说可以有两个，动作说只能有一个

实测（`.csiv/exp_m2i.mjs`，语料里 `Button` 必须带 `on_tap`，否则点击不执行任何动作——第一版实验就栽在这里，是假阴性）：

```
声明两个同父 selected:true →
  state = "selected=a,b" | sel = a,b        ← 首帧两个都亮
  rejected = 0 | diags = []

从 state="selected=a,b" 点 b:
  handled = true | state = "selected=b"      ← 动作侧立刻收敛成一个

不同父各一个：state = "selected=a,b"        ← 合法，跨组独立
  点 b 后 state = "selected=a,b"            ← 也没动 a，符合预期
```

两句话概括：
1. **`select:` 动作是同父互斥的**（`select_one` 保留 `parent(s) != par` 的）。
2. **`selected: true` 声明完全不互斥**——同一个父下写两个，首帧就两个都亮，直到用户点一下才自动"修好"。

这类缺陷最阴的地方在于：**所有交互测试都会绿**（点一下就对），坏的只有首帧。与 D24（`09_tabs` 首帧三块面板全显）完全同型——同一个病，上一轮在 `visible` 上，这一轮在 `selected` 上。

## 2. 为什么必须收口（而不是"宽容一点"）

因为这是**协议自相矛盾**，不是"宽松的便利"：

| 入口 | 同一父下两个 `selected` | 结果 |
| --- | --- | --- |
| 声明 `selected: true` | 允许 | 两个都亮 |
| 动作 `select:x` | 不允许 | 只剩一个 |
| 宿主手写 `state=selected=a,b` | 允许 | 两个都亮，点一下收敛 |

宿主于是无法回答"这一组当前选中谁"——首帧答案和运行态答案不同。CSIV 五条教训的第 1 条正是：**协议歧义是乘法放大的**，一个裸枚举错误能吃掉 32 行。

而且 `selected` 的语义边界已经被 schema 划清了：多选盒子有自己字段（`Checkbox.checked` / `Switch.on`），"组内当前项"是 `selected` 唯一可能的意思。既然 `select:` 已经按"同父即一组"实现，声明侧没有第二个合理答案。

## 3. 目标

1. `check_file` 增加跨行约束：**同一 `parent_id` 下只允许一个 `selected: true`**。
   语义与 `select:` 动作**完全一致**（同父即一组）。
2. 冲突时**后出现的整行被拒**（`rejected += 1`，节点不进 `nodes`），并产一条 diag：
   - `code`: `E-SELGROUP`
   - `msg`: 「父级 `X` 下已有 selected:true 的 `Y`，同一组只能有一个选中项」
3. 先出现的那个**保留**（确定性：按行序，先写先赢）。
4. **顶层不参与**（`parent_id` 为空串的节点跳过检查）：屏幕上没有"顶层选中组"这个概念，
   多个无父节点本身是另一类问题，不在本段。
5. `selected: false` 与不写等价，不占组。
6. 不改 `dispatch`/`init_state` 的任何行为——收口在闸门一侧，宿主手写 `state=selected=a,b`
   仍然合法（那是宿主的自由，且点一下即收敛）。这一点必须写清：**本段不假装能拦住手写状态**。

## 4. 非目标

1. 不给 `selected` 加"分组 id"（`group: "tabs1"`）——那会把"同父即一组"这个既有口径推翻，
   且 `select:` 动作也得跟着改，属另一个 CR。
2. 不改 `sel` 的绘制（仍是描边 + 底线）；不设计 `sel × tone` 叠加。
3. 不校验 `selected: true` 必须落在"可选中组件"上（`Text` 写 `selected: true` 现在也能亮）——
   这是另一条口子，记进诚实边界。
4. 不动 `Tabs.active` / `Checkbox.checked` / `Switch.on` / `Button.enabled|loading` 这些
   **同样"声明了没人搬"的字段**——它们是 D25/D26 的兄弟，属下一段（见 §7）。

## 5. 测试清单（先红后绿）

| 编号 | 层 | 断言 | 预期红灯 |
|---|---|---|---|
| S20 | 白盒（库包） | 同父两个 `selected: true` → `rejected=1`、`nodes` 里只有先出现的那个、diags 含 `E-SELGROUP` 且点名父 id 与占位者 id | 红（现在 `rejected=0`、两个都在） |
| S21 | 白盒（库包） | 不同父各一个 → `rejected=0`、两个都进 nodes；`selected: false` 不占组 | 绿（防过度收紧） |
| S22 | 白盒（库包） | 顶层（`parent_id` 为空）多个 `selected: true` 不判冲突 | 绿（顶层没有「选中组」概念） |
| A19 | API | 撞车语料经 `lumen_render` 出来：`rejected=1`、`E-SELGROUP` 出现在 `diags`、`state` 只带先写的那个、被拒者无盒 | 红 |
| A20 | API | 声明侧与动作侧收敛到同一个 state：同屏改两次（写 `selected: true` vs 点 `select:`）只留一个 | 绿 |
| 门禁 | `check_api.mjs` 第 17 段 | 17a 撞车被拒 + diag 点名；17b 不同父不冲突 + `selected:false` 不占组；17c 真语料 `09_tabs` 无副作用 | — |

## 6. 风险与回退

- **风险**：`check_file` 加跨行状态会让"逐行独立校验"变成"有记忆的校验"，若实现把状态记错，
  可能误拒本来合法的屏。回退判据：11 屏落盘盒数任何一屏变化 → 立刻回退（本段不该改变任何屏幕的几何）。
- **风险**：错误信息不够具体（说"某处冲突"而指不出两个 id）。diag 必须同时给出 parent、已有者 id，
  且 `line` 指向被拒的那一行。
- 回退方式：删掉 `check_file` 里那 3 行（`sel_groups` 的 push/判重），其余不动。

## 7. 诚实边界

- **拦不住手写状态**：宿主传 `state=selected=a,b` 仍然两个都亮。闸门管的是源码声明，
  不是运行时状态。要拦它得在 `decode_state` 里做归一，那是另一个决定（会让"宿主的手写状态"变成不可信）。
- **`selected: true` 不校验组件类型**：`Text`/`Column` 写 `selected: true` 也会亮（画一条描边）。
  本段只收口"同父撞车"，不收口"这东西本来该不该被选中"。
- **字段消费的整族问题**：`Tabs.active`、`Checkbox.checked`、`Switch.on`、`Button.enabled`、
  `Button.loading` 目前**都是声明了没人搬**（D25/D26/D29 的同族）。本段只治 `selected` 的协议矛盾，
  不假装把整族都解决了。

## 8. 实测结果

### 8.1 落点

| 文件 | 改动 |
|---|---|
| `probe/lumen-moon/check.mbt` | 新增 `selected_true(node)`（读 `fields` 里的 `selected`，`unquote` 后比 `"true"`）、`owner_of(owner, parent)`（说清占位者 id）；`check_file` 加 `sel_groups`/`sel_owner` 两个跨行表，在 `fatal=false` 分支里判「父非空 + `selected: true` + 父已占用」→ `rejected+1` + `diags.push(E-SELGROUP)`，否则挂载并登记组 |
| `probe/lumen-moon/m2i_wbtest.mbt` | S20/S21/S22 |
| `probe/lumen-moon/cmd/api/m2i_wbtest.mbt` | A19/A20 |
| `tools/check_api.mjs` | 第 17 段 17a–17c |
| `tools/check_tests.py` | 基线 110→115、`cmd/api` 47→49 |
| `schema/api-contract.json` | `apiVersion` 1.10.0→**1.11.0**；`renderShape.rejected` / `diags` / `note` 写清「rejected 含语义冲突」与码表 |
| `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION="1.11.0"` |

几何零改动：11 屏落盘盒合计仍是 **94**（`regen_layouts` 后逐屏核对，`09_tabs` 仍 9 盒）。

### 8.2 为什么升版（形状没变，行为变了）

`diags` 的 shape 仍是 `{code,line,msg}`，但**同一段语料的可观察输出变了**：`rejected` 0→1、盒表少一个。
宿主按旧契约会把「整行被拒」误读成「布局丢了个按钮」。所以按「可观察行为变化即升版」处理，并把
`rejected` 的语义写进契约（不再只是语法错误计数）。

### 8.3 先红后绿：首轮三条全红，其中两条是我自己写错用例

首轮 `moon test`：

```
S20 failed: `4 != 3`      ← 合法红灯（目标行为缺失：两个都挂上了）
S21 failed: `6 != 5`      ← 用例错：节点数我数错了，root+r1+r2+a+b+c 是 6 个
S22 failed: `1 != 0`      ← 用例错：给 `Row` 写了它没有的 `label`，被 E1a 整行拒
```

按 D25 的纪律「实验跑出来的缺陷先当自己的错」，先改语料再谈实现。改完只剩 S20 一条红，再动手。

### 8.4 第 17 段输出

```
PASS 同父撞车被拒：tab_second 掉行、tab_first 保留、diag E-SELGROUP@L4 指向 tabs/tab_first
PASS 跨组独立：r1/a 与 r2/b 同时选中，selected:false 的 c 不占组
PASS 真语料无副作用：09_tabs 仍 9 盒、0 拒绝、无 E-SELGROUP
RESULT OK
```

### 8.5 变异检验（`.csiv/mut_m2i.py`）

| 变异 | 结果 | 抓住方 |
|---|---|---|
| MUT-1 组检查恒 `false`（等于没做互斥） | CAUGHT | `moon test` 2 红 + 17a |
| MUT-2 组检查恒 `true`（收过头，同父第一个也拒） | CAUGHT | `moon test` 4 红 + 17a/17b/17c、`09_tabs` js/native 不一致 |
| MUT-3 diag 里去掉了占位者 id | CAUGHT（**第二轮才抓到**） | 17a + S20 |

MUT-3 首轮 **SURVIVED**：17a 原本断言 `msg.includes('a')`，而 `"tabs"` 这个词本身就含字母 `a`，
于是判据恒真。S20 同样中招（用的 id 就是 `a`/`b`）。改成完整 token（`tab_first`/`tab_second`）
并加 `!msg.includes('tab_second')` 后才抓住。**这是同一类陷阱第三次出现**（前两次：17b 用
`state.includes('c')` 判「有没有选中 c」，而 `"selected"` 含 `c`；17a 用 `state.includes('b,')`）。

由此固化两条判据纪律，写进准出判据：

1. 判「字符串里有没有某个 id」**必须用分隔符边界正则**，不许 `includes`；
2. 判「诊断有没有点名某个 id」**必须用不会出现在上下文里的完整 token**，不许用单字母 id。

### 8.6 视觉验收

`assets/render/selgroup_accept.png`（1180×720，`.csiv/selgroup.html` 驱动，脚本同 `play.html`）：

- 左：同父两个 `selected: true` → 屏上只有「先写的(该亮)」一个 Ghost 带选中描边，
  「后写的(应被拒)」**整行不出现**；诊断栏 `rejected=1`、`E-SELGROUP` 点名 `tabs` 与 `tab_first`；
- 右：不同父各一个 → 两个 Ghost 都带选中描边；`rejected=0`、`diags=[]`。

截图里状态行会显示成 `selected=g1_a ⇄ b` 之类的怪符号——回原始字节核对过是
`selected=g1_a,g2_b`（码点逐个打印确认），是字体显示问题，不是数据问题。
**证据文件会骗人（D29 同族）：看着像乱码，回原始字节才算数。**

### 8.7 与 §1 实验的对照

`?state=` 这条路没变：宿主手写 `state=selected=a,b` 依旧两个都亮（§7 已声明拦不住）。
本段只让**源码声明**这一个入口和动作侧对齐，实验里「点一下才收敛」的现象在声明侧已不再出现——
因为撞车那一行根本进不了屏。
