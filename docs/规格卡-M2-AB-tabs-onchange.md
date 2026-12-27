# 规格卡 M2-AB：`Tabs` 的段点得动（本体育义 + `on_change`）与 `E1d`（非容器不许挂子）

- 任务号：M2-AB
- 契约：API 1.29.0 → **1.30.0**
- 上游欠账：M2-AA §7 第 1 条（`on_change` 未接）、第 2 条（`E1d` 未落地）；M2-Z §13W.10

---

## 1. 起点审计（`.csiv/exp_mab.cjs`，1.29.0 实跑，先量不先猜）

### 1.1 口径更正：M2-AA 那份实验的 `dispatch` 参数是错的

`lumen_dispatch` 的签名是 **4 参**（`source, state, x, y`）。`exp_maa.cjs` 里写成了 5 参
（多传一个 `id`），于是「点 `(280,30)` → `hit=false`」这格的参数整体右移，
**那一格不可信**。本段用 4 参重测，结论见 1.2——**M2-AA 的「Tabs 是叶子、不下盒表」
不受影响**（它由盒表直接证明），但「点不动」这格要按本段的实测重写。

### 1.2 七组实测

| 测什么 | 实测（1.29.0） |
| :--- | :--- |
| 真 `Tabs` + 3 段，点第 2 段中心 `(180,30)` | `hit=true id=t1 kind=Button handler="" action="" handled=false state=""` |
| 点第 3 段 `(300,30)` | 同上（`id=t2`）——**点段什么也不发生** |
| 点段底部 `(180,46)` | 照旧命中段（段高 36 覆盖到 y=48） |
| 点父盒底部 4px `(180,50)` | `hit=true id=bar kind=Tabs handled=false`——父盒没有任何点击语义 |
| 段上写 `on_tap: "select:t1"` 再点 | `handled=true handler=t1 action=select:t1 state="selected=t1"`——**能切，但每段都得手抄自己的 id** |
| `Tabs { on_change: "hide:t2" }` + 段无 `on_tap`，点第 2 段 | `handled=false`、盒数仍 5——**`on_change` 完全不执行** |
| 对照：`Checkbox { on_change: "disable:go" }` 点一下 | `handled=true state="checked=cb;disabled=go"`——M2-M 那一层是好的 |

### 1.3 `E1d` 的影响面（同一脚本第 5、6 组）

| 输入 | `check` | 盒表 | 子在哪 |
| :--- | :--- | :--- | :--- |
| `Button` 挂 `Text` | `rej=0`，**零诊断** | `Column:root, Button:b` | **不在** |
| `Text` 挂 `Text` | `rej=0`，零诊断 | `Column:root, Text:p` | **不在** |
| `ListTile` 挂 `Button` | `rej=0`，零诊断 | `Column:root, ListTile:li` | **不在** |
| `Slider` 挂 `Text` | `rej=0`，零诊断 | `Column:root, Slider:s` | **不在** |
| 两级 `Button→Text→Text` | `rej=0 deferred=0 mounted=4` | 2 盒 | 两个都不在 |

**这就是 D78 的整族形态**：不是 `Tabs` 特殊，是**所有非容器**挂子都被静默吞掉。
`mounted=4` 与盒表 2 盒同时成立，说明「挂上了」这个词在今天的实现里有两个意思。

11 屏语料的父子对全部合法（`Column>Text/Image/TextField/Row/Button/ListTile/Divider`、
`Row>Text/Button`、`Stack>Column/Dialog`、`ScrollView>Column`），**非容器作父 0 处**——
所以 `E1d` 上线**不破现有语料**。

---

## 2. 决断

### 2.1 段点击是**控件本体育义**，不是页面的事

与 M2-L 对 `Checkbox` 的论证同构：`Checkbox` 点一下就是「把我翻过来」，这是它作为控件的定义；
让宿主写 `on_tap: "togglecheck:cb"` 等于强迫他把自己的 id 抄一遍，**抄错就静默不生效**。

`Tabs` 的段同理：点第 2 段就是「把第 2 段选上」。要求每段手抄 `on_tap: "select:<自己>"`
有三个代价（实测都在）：抄错静默、每加一段要改两处、`E1d` 之后段只能是叶子，
「段自己带动作」和「段是数据」两件事被搅在一起。

**做法**：命中盒的**父是 `Tabs`** → 自动 `select:<段 id>`（同父互斥由已有的 `select_one` 保证）。
不新增动词。

### 2.2 `Tabs.on_change` 在切段之后执行

签名已经存在（`on_change: KBind`），语义与 M2-M 一致：**看到变化之后的世界**。
它挂在父 `Tabs` 上（段是数据，不是控件），所以「谁的 `on_change`」这条要单独说清：
**开关读自己、段读父**。

### 2.3 `E1d`：非容器挂子必须被拒，不许静默丢弃

规则：`parent_id` 指向的节点**存在**、但它的 `kind` 不在容器集（7 个）→ 整行拒，码 `E1d`。
父不存在仍走既有 `E2`（软失败，宿主可以稍后补齐）——两者语义不同，不许合并：

- `E2`（软）：父还没来，这条子**可能**是合法程序的一部分 → `deferred`，不拒；
- `E1d`（硬）：父来了，但它是叶子 → 这条子**永远**不可能被排出来 → 拒。

**连带**：若子挂在一个被 `E1d` 拒掉的节点下，子也拒（父不存在于 `keep`），迭代到不动点。
理由：只拒父不拒子，子会变成「父在但父不在树里」的孤儿，盒表与节点数的等式又被破坏一次。

### 2.4 `D32`（`Button` 可挂子）的处置

已拍板「不动」的意思是不专门为它改设计；但本段实测证明它今天的真相是
**「挂了等于没挂」**（子不进盒表、零诊断）。这不是「可挂子」，是「静默忽略」。
所以本段不动 `Button` 的绘制，只把这条**说清**：`Button` 不是容器 → 挂子 → `E1d`。
`D32` 由 `E1d` 收口，状态从「已拍板不动」改为「已被 E1d 收口（1.30.0）」。

---

## 3. 契约变更（1.29.0 → 1.30.0）

| 项 | 变化 |
| :--- | :--- |
| 错误码 | **新增 `E1d`**（非容器挂子），与 `E1a/E1b/E1c/E3` 同级 → 整行拒 |
| `Tabs` 段点击 | 命中盒的父是 `Tabs` → 自动 `select:<段 id>`；`handled=true` |
| `Tabs.on_change` | 段变化后执行（先于段的 `on_tap`） |
| `dispatchShape` | 不变（`handler` 仍是段 id，`action` 仍是段自己的 `on_tap`） |
| 盒字段 | **不变，31 个**（E86） |
| `dispatchRules` | +2（段点击自选中、`E1d` 不是 dispatch 规则，故只 +2 → 49） |

---

## 4. 预置判据（实现前先红，八条）

| 编号 | 判据 | 现在 |
| :--- | :--- | :--- |
| P1 | 点段（无 `on_tap`）→ `handled=true`、`state` 含 `selected=<段>`、`sel` 搬到该段 | 红：`handled=false`、`state=""` |
| P2 | `Tabs.on_change` 在切段后执行，看到的是切段后的状态 | 红：完全不执行 |
| P3 | 段的 `on_tap` 与切段**并存**：先切段、再跑 `on_tap`，`handler` 报段 id | 红：只有 `on_tap` |
| P4 | `on_change` 失败**不回滚**切段（同 S27f 的翻转口径） | 红：无切段可回滚 |
| P5 | `disabled` 的段点了不切（blocker 优先，state 一个字不动） | 绿（既有 blocker） |
| P6 | `E1d`：`Button` 挂 `Text` → `rejected=1`、码 `E1d`、子不进 nodes、`mounted` 与盒表一致 | 红：`rej=0` 且静默丢弃 |
| P7 | `E1d` 不误伤：7 个容器各挂一子全绿；父不存在仍走 `E2` 软失败 | 需构造 |
| P8 | `E1d` 连带：`Button→Text→Text` 两条都拒（不动点） | 红：两条都静默丢 |

---

## 5. 顺序口径（写死，一处实现）

`dispatch` 在命中之后的执行顺序：

```
blocker（en==false 吞掉）
  → 控件本体育义（Checkbox/Switch 翻转；Tabs 段切段）
  → on_change（开关读自己、段读父 Tabs；失败不回滚本体育义）
  → find_handler / on_tap（页面业务动作）
```

理由（三条，都可回指到已有判据）：

1. **禁用优先**：`enabled:false` 的段点了不许切（P5，同 A27）；
2. **本体先于副作用**：`on_change` 的标签就是「change」，它必须看到变化之后的世界（P2、S27h）；
3. **副作用先于业务**：`on_tap` 是页面自己的动作，它看到的是「副作用已经生效」的世界（M2-M 原话）。

---

## 6. 实现清单

1. `probe/lumen-moon/check.mbt`：结构层加 `E1d` 判定（父存在 + 父非容器 → 拒；连带迭代到不动点）；
   `E1d` 进 fatal 码表；`diags` 带行号（用 `id → 行号` 小表，复用 `tab_lines` 的做法，改名 `id_lines`）。
2. `probe/lumen-moon/event.mbt`：`dispatch` 里加「段切段」一步；
   `on_change` 的来源从「命中节点」改为「开关=命中节点、段=父节点」。
3. `probe/lumen-moon/corpus.mbt`：`09_tabs` 删掉每段的 `on_tap`（改由本体育义切段）+ `Tabs { on_change }` 接上。
4. `schema/lumen-schema.json`：`containers` 不变；`E1d` 写进契约 note 与 `api-contract.json`。
5. `cmd/api/api.mbt`：`API_VERSION = "1.30.0"`。
6. `tools/check_api.mjs`：第 36 段（36a–36k）。
7. `tools/check_paint.py`：点段后指示条搬家（P77–P78）。
8. `m2ab_wbtest.mbt`：A175–A182。

---

## 7. 本轮**不**做（写清楚，不留暗账）

1. **`tabto:` 动词不做**：`select:<段 id>` 已能表达「设成哪一段」；再加一个按序号的入口
   就是「同一能力的第二个入口」，正是 M2-I 收口过的那类问题。
2. **键盘/无障碍**：全项目都没有。
3. **窄段降级（D80）**：仍独立一段。
4. **`Tabs` 在 `ScrollView` 里的裁剪样本**：仍缺。
5. **`E1d` 的跨行语义不改 `E2`**：父不存在仍是软失败，不升级为拒——宿主可能先画骨架后补数据。

---

## 8. 撞红与偏差（收口时回填）

### 8.1 先红的第一次编译就是红的（by construction）

`m2ab_wbtest.mbt` 第一版第 41 行：

```
let vis = with_values(with_drag(filter_hidden(nodes, st.hidden), st.value), st.drag)
```

`with_drag` 要 `Array[(String,Int)]`（drag 表），`with_values` 要 `Array[(String,String)]`（value 表），
参数表反了。照 `event.mbt:846` 的真实顺序 `with_drag(with_values(...))` 改对。
第 207 行 `let mut codes` 的 `mut` 未被需要（只有 `push`，`Array` 是引用类型），去掉。

按 TDD 纪律，编译失败也算合法红灯；但这一处不是「因目标行为缺失而红」，是**测试自己写错**，
所以先修到「只因缺行为而红」再继续。

### 8.2 第一条真红是 6 条，A179/A181 一开就绿

修好编译后：

```
Total tests: 299, passed: 293, failed: 6
A175 FAILED `false` is not true                       ← 点段 handled=false
A176 FAILED `false` is not true                       ← on_change 不执行 → handled=false
A177 FAILED "hidden=t0" != "hidden=t0;selected=t2"    ← 段自己的 on_tap 跑了、切段没跑
A178 FAILED `false` is not true
A180 FAILED `0 != 1`                                  ← E1d 没拒
A182 FAILED `0 != 2`
```

A179（禁用段）与 A181（7 容器全绿 + 父不存在走 E2）**一开就绿**：前者由既有的 blocker 扫描
保证，后者是「防过度」的守卫。这不是判据失效——它们钉的是「新规则不许把这些弄坏」，
起点就绿正是要的状态（负向守卫的合法形态）。

### 8.3 A178 挑错了失败样本（D84）

初版用 `on_change: "hide:nope"`，跑出来：

```
A178 ... FAILED: "hidden=nope;selected=t1" != "selected=t1"
```

原因：**`hide` 对不存在的 id 是成功的空操作**（M2-G 定：隐藏一个还没来的节点不是错误）。
改用 `show:nope`（`show` 要求目标存在，M2-F 定）才真失败。教训写在 D84：
「失败样本」必须自己先证明会失败——判据选错输入与实现写错，在红灯里长得一样。

### 8.4 A183 是补出来的：A176 钉不住顺序

A176 判 `hidden=t2;selected=t1` 且盒数 5→4。但 `hide:t2` 与 `select:t1` 互不相干，
**谁先谁后终态一样**——它能证明「on_change 被接线了」，证明不了「它看到切段之后的世界」。

补 **A183**：`Tabs { on_change: "select:t2" }` 点第 2 段 → 终态必须亮 `s2`（on_change 赢过本体）；
顺序反了则本体随后把选中拉回 `s1`。这是「动作语言没有条件语义」下唯一能分辨顺序的构造。
A183 一开就绿（实现顺序本来就对），它作为**回归锁**存在：变异 AB-5 一来就红。

### 8.5 `E1d` 第一版的「不动点迭代」不可达（D83）

第一版按规格卡写的「连带迭代到不动点」：

```
let gone : Array[String] = []
let mut changed = true
while changed { ... if in_list(gone, nd.parent) { ... } ... }
```

变异 AB-9（关掉 `gone` 连带，`if false && ...`）→ **A182 仍全绿**。查清原因：所有节点的父都在
**同一批** `keep` 里，`A→B→C` 这种链在一趟就同时命中 B 与 C（B 的父 A 是叶子、C 的父 B 是叶子），
「父刚被这一轮拒掉」这个状态永远不存在。

改成单趟 `for nd in keep`，删 `gone`/`changed`/`while`。变异 AB-9 换成「E1d 只对 Button 生效」→
CAUGHT（红 A180/A182）。教训：**不可达分支 = 没有判据的实现**，只有变异能暴露它。

### 8.6 `mut_ab.py` v1 把编译失败记成 SURVIVED（D82）

v1 只看 `FAILED` 行；变异体编译不过时既没有 `Total tests:` 也没有 `FAILED` → 判 SURVIVED。
首轮 3 条 SURVIVED 里 AB-11 是假阴性。v2 先校验 `Total tests:` 行，缺失即记 `BUILD-ERR`
（不算 CAUGHT 并打印前 4 行编译错误）。修后 15/15 CAUGHT、0 SURVIVED、0 BUILD-ERR。

### 8.7 段点击的两处守卫都不可达，删掉（变异 AB-14）

第一版写成：

```
if !toggled && h.parent != "" { ... if pk == "Tabs" { ... } }
```

AB-14（去掉 `!toggled`）SURVIVED。查清：
- `!toggled` 不可达——blocked 早已 `return`，`toggled` 又只对 Checkbox/Switch 成立；
- `h.parent != ""` 也不可达——顶层节点 `parent` 是空串，`kind_of` 返回 `None`，`pk` 仍是 `""`。

两条都删。删掉后暴露出一个**没有判据的语义**：Tabs 下挂 `Checkbox` 到底算不算段？
补 **A184**（`checked=cb1` 与 `selected=cb1` 同时成立、`sel` 只一个）把它定下来：
**本体语义按来源各自成立、不互斥**（一个节点既可以是开关，也可以是父容器的段）。
变异 AB-15（段只认 `Button`）→ 红 A184。

### 8.8 `check_api` 第 36 段第一版 TypeError（D81）

照 MoonBit 用例写了 `g.nodes.length === 2`，直接崩：

```
TypeError: Cannot read properties of undefined (reading 'length')
    at tools/check_api.mjs:3397
```

`lumen_check` 的返回是 `{mounted, rejected, deferred, diags}`，**没有 `nodes`**。
改判 `mounted===2`（本段两者等价：被拒的行不扣 `mounted` 正是 D78 的病）。
「拒完之后树里剩哪些节点」在调用面不可观测 → 记 D81（open，加字段要升版）。

### 8.9 实现清单与规格卡的偏差（§6 vs 实际）

| §6 计划 | 实际 | 原因 |
|---|---|---|
| `E1d` 连带「迭代到不动点」 | 单趟 | 8.5：迭代不可达 |
| `check_paint.py` 加 P77–P78（点段后指示条搬家） | **没做** | 指示条按 `sel` 画，`sel` 本来就在 `box` 里；点段后搬家这条路径已被 `check_api` 的 `zDraw` 记账覆盖（35k），`check_paint` 只跑 Pillow 单盒渲染、没有「点击前后」的链，加进去只能造假判据 |
| `corpus.mbt` 的 `09_tabs` 加 `Tabs{on_change}` | **没加** | 面板显隐必须**按段不同**，静态动作串无条件语义，`on_change` 表达不了；段上留 `show/hide`，`select:` 删掉（本体育义接管）。代价：`Tabs.on_change` 在 11 屏语料 0 使用 → D85 |
| `containers` 写进 `schema/lumen-schema.json` | 不变 | 1.29.0 已含 `Tabs`，7 个容器没增没减 |
| `check_api` 第 36 段 36a–36k | 36a–36j（10 条） | 原计划 11 条里「E86 盒字段仍 31」与「`dispatchShape` 不变」并进页脚说明与 35i，避免同一条判据两处写、两处漂 |

---

## 9. 收口读数（实测，1.30.0）

| 项 | 读数 |
|---|---|
| `moon test` | **301 / 301**（本段新增 A175–A184 十条） |
| 变异 | **15 / 15 CAUGHT**（0 SURVIVED、0 BUILD-ERR） |
| 变更覆盖率 `c` | **1.0**（24/24 可测新增行：`check.mbt` 13 + `event.mbt` 11） |
| 合并覆盖率 | 1370 / 1500（M2-AA 是 1351 / 1481） |
| `check_api` | **248 项 / 36 段**（第 36 段 36a–36j） |
| `check_paint` | 76 项红 0（本段未改绘制） |
| 门禁 | `gate.py` 八道全绿 |
| 台账 | 120 条 / **111 闭 / 9 开**（新增 D81–D85；D82/D83/D84 已修已关；D32 按 `E1d` 收口关闭） |
| 度量 | H = **0.3485** healthy；p=1.0、c=1.0、d=4.91(carried)、e=0.0099、τ=0.2438 h |
| 契约 | 1.29.0 → **1.30.0**：`dispatchRules` 47→49，盒字段仍 **31**，`dispatchShape` 不变 |
| 验收图 | `tabs3_accept.png`（八格，2640×2600）+ `canvas_live.png`（11 屏，2400×3600） |

### 9.1 本段真正学到的三件事

1. **判据写在哪里，就决定了错误会长什么样。** `E1d` 必须在结构层判（父可能排在子后面），
   放在逐行阶段就只能靠「静默丢弃」——而静默丢弃在 11 个版本里都没人发现。
2. **「顺序」这种要求，只有能被状态编码分辨时才是判据。** A176 看着像在钉顺序，其实钉不住；
   真正分辨它的是 A183 的 `select:t2`。判据不是「写了一个看起来相关的断言」。
3. **变异检验的价值不在「证明判据强」，在「证明实现里有不可达的分支」。** 本段 3 条 SURVIVED
   查下去全是真问题（2 条不可达守卫 + 1 条脚本假阴性），没有一条是「判据太弱」。
