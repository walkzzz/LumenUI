# 规格卡 M2-U：`Row`/`Column` 的 `align` 两轴都生效（API 1.23.0）

> 状态：规格已定，实现与回填见 §6。
> 方法论：CSIV `controlled-sdd-tdd-cybernetics-engineering`（规格 → 实验 → 先红 → 判据 → 实现 → 变异 → 门禁 → 度量 → 台账 → 复盘）。

## §1 目标与非目标

**目标**：`align` 是**九宫格枚举**（`TopLeft` / `TopCenter` / `TopRight` / `CenterLeft` / `Center` /
`CenterRight` / `BottomLeft` / `BottomCenter` / `BottomRight`），九宫格天然是两轴的：
一个轴决定**交叉轴**（每个子在交叉轴上靠哪），另一个轴决定**主轴**（整排在一起靠哪）。

现状只用了**交叉轴**，主轴一律等于 `Left`/`Top`。本段补齐主轴。

**非目标**：

- 不改 `align` 的**值域**（九宫格枚举不动，`Top`/`Bottom` 这种单词仍然不是合法值——实测被拒，见 §2）。
- 不改**单节点的 `alignment`**（那是 `Stack`/`Text`/`Image` 自己在自己盒子里的位置，另一套语义，M2-C 起就有）。
- 不改**交叉轴**行为（`cross_x`/`cross_y` 一个字符不动）。
- 不做 `spaceBetween` / `spaceAround`（九宫格里没有这些值；要做得先改 schema，属另一次审议）。

## §2 起点事实（实测）

`.csiv/exp_m2u.mjs`（API 1.22.0）。统一场景：`Row` 300×120、两个 60×40 的子、`spacing: 0`
→ 整排 120 宽，剩余 180。

| 声明 | rejected | 子 a 的 (x, y) | 子 b 的 (x, y) | 主轴有没有动 |
| --- | --- | --- | --- | --- |
| `Row` 不写 `align` | 0 | (0, 0) | (60, 0) | — |
| `Row align: CenterLeft` | 0 | (0, 40) | (60, 40) | **没动**（x 仍 0） |
| `Row align: Center` | 0 | (0, 40) | (60, 40) | **没动** |
| `Row align: CenterRight` | 0 | (0, 40) | (60, 40) | **没动**（该是 180） |
| `Row align: Top` | **1** | — | — | 值域外，被拒 |
| `Row align: Bottom` | **1** | — | — | 值域外，被拒 |
| `Row align: CenterTop` | **1** | — | — | 值域外（`TopCenter` 才对） |

`Column` 300×300、两个 60×40 的子：

| 声明 | rejected | 子 a 的 (x, y) | 主轴有没有动 |
| --- | --- | --- | --- |
| `Column` 不写 `align` | 0 | (0, 0) | — |
| `Column align: Center` | 0 | (120, 0) | **没动**（y 仍 0，该是 110） |
| `Column align: CenterRight` | 0 | (240, 0) | **没动** |
| `Column align: BottomLeft` | 0 | (0, 0) | **没动**（该是 220） |
| `Column align: Bottom` | **1** | — | 值域外，被拒 |

**三条结论**：

1. **`align` 只有一半落地**：`CenterLeft` / `Center` / `CenterRight` 三者在 `Row` 上给出**完全相同的盒表**
   （都只是竖直居中），说明水平成分被整条丢弃。这是「差异化字段同值化」，比「不生效」更容易被误判成正常——
   因为画面**确实变了**（竖直居中了），只是变错了一半。
2. **主轴缺口在两侧同时存在**：`Row` 缺水平、`Column` 缺竖直。
3. **`cross_x` / `cross_y` 本身是对的**，它们各自就是「取某一轴的成分」：
   `cross_x("TopLeft")=0`、`cross_y("CenterRight")=1`。**只是被用在了交叉轴上，主轴没人用。**

语料实证（11 屏）：`align` 共 4 处、涉及 3 个不同值——
`CenterLeft` × 2（`02_product_list` hdr、`03_detail` title_row）、
`CenterRight` × 2（`03_detail` buy_row、`05_dialog` acts）、
`Center` × 1（`08_profile` stats）、
另有 `Column align: Center` × 1（`07_error` root）。

## §3 口径（拍板）

### 3.1 一个 `align` 拆两轴，函数不新写

| 容器 | 交叉轴（每个子各自靠） | 主轴（整排一起靠） |
| --- | --- | --- |
| `Row` | 竖直 → `cross_y(al)` | 水平 → **`cross_x(al)`（本段新增用法）** |
| `Column` | 水平 → `cross_x(al)` | 竖直 → **`cross_y(al)`（本段新增用法）** |

**不写新的枚举解析函数**：`cross_x` / `cross_y` 已经是「取这一轴的成分」，主轴只是换一个轴去问同一个函数。
这样两轴共用一套词表，永远不会出现「主轴认 `Right`、交叉轴认 `End`」这种分裂。

`cross_x("")=0`、`cross_y("")=0` —— 缺省 `align` 主轴靠前，与改前完全一致（既有屏不写 `align` 的不受影响）。

### 3.2 主轴偏移的算式

```
total = Σ cwd_eff + sp * (n - 1)          // n = 子节点数，n=0 时 total=0
free  = max(cw - total, 0)                // 溢出时为 0，绝不产生负偏移
off   = free * k / 2 (整数除法)           // k = cross_x(al) ∈ {0,1,2}
cursor 从 cx + off 开始
```

三档的落点（`free=180`）：

| k | `off` | 整排 |
| --- | --- | --- |
| 0（Left/Top） | 0 | 贴左（改前行为） |
| 1（Center） | 90 | 居中 |
| 2（Right/Bottom） | 180 | 贴右 |

**溢出保护优先**：`free` 先夹到 0 再算偏移，所以「子节点总宽 > 容器宽」时 `off` 恒为 0（贴左），
不会出现「居中的一排被推到画布外」——既有 B10（Row 子宽夹到剩余宽度）继续兜住单个子，
本段只保证**偏移不为负**。

### 3.3 `Column` 的 `ch` 与 `title_h`

`Column` 的内容区高度是 `h - 2*pad - th`（有 `title` 的 `Card`/`Section` 要扣掉标题高）。
主轴偏移必须在**内容区**里算，不是在整个盒子里算——否则带标题的卡片会整体下沉。

### 3.4 这是**语义修正**，会动既有盒表

`02`/`03`/`08`/`07` 四屏的盒表会变，且变化是**正确的**：

| 屏 | 声明 | 改前 | 改后 | 为什么对 |
| --- | --- | --- | --- | --- |
| `03_detail` buy_row | `CenterRight` | 整排贴左 | 整排贴右 | 语料作者想「价格+按钮靠右」 |
| `05_dialog` acts | `CenterRight` | 整排贴左 | 整排贴右 | 同上（取消/删除靠右） |
| `08_profile` stats | `Center` | 整排贴左 | 整排水平居中 | 「关注/粉丝/获赞」三栏居中 |
| `07_error` root | `Column align: Center` | 三行贴顶 | 三行竖直居中 | 错误页整块居中 |

`02_product_list` hdr 与 `03_detail` title_row 是 `CenterLeft` → 主轴 `off=0`，**盒表必须逐字节不变**
（这是本段的反向判据：改对了语义，不能顺手把 `CenterLeft` 也动了）。

**所以本段不适用 E86**（E86 管「补字段不许动既有盒」），本段是**修正既有字段的语义**，
必须重打 11 屏盒表基线，并在 §6 里逐屏解释 diff。允许动的 4 屏、必须不动的 2 屏，都要有断言。

### 3.5 版本与契约

- `apiVersion` 1.22.0 → **1.23.0**；
- `renderShape` 盒字段不变（**仍 27 字段**）——本段不改盒的**形状**，只改 `x`/`y` 的**取值**；
- `dispatchRules` 追加第 **38** 条：写清 `align` 是九宫格、两轴、主轴偏移算式与溢出保护。

## §4 判据（准出）

实现前先写、必须先红。

| 编号 | 断言 | 属于 |
| --- | --- | --- |
| A98 | `Row align: CenterRight` 的两个子 `x` **不可能是** `0`（真断言红） | 主轴水平 |
| A99 | `Column align: Center` 的子 `y` **不可能是** `0` | 主轴竖直 |
| A100 | `Row` 三档 `left/center/right` 的 a.x 严格递增，且 `right` 时 `a.x + 60 == 300` | 落点精确 |
| A101 | `Row align: CenterLeft` 与不写 `align` 的 a.x **完全相同**（主轴不动） | 反向 |
| A102 | `Row` 三档的 a.y **完全相同**（交叉轴不被主轴带跑） | 正交 |
| A103 | `Row` 子总宽 > 容器宽时 `a.x == 0`（溢出时偏移为 0，不为负） | 溢出保护 |
| A104 | 九宫格 9 个值在 `Row` 上的 a.x 只有 3 种取值，且在 `Column` 上 a.y 只有 3 种 | 词表全覆盖 |
| A105 | 带 `title` 的 `Column`（`Card`）主轴偏移在**内容区**内算（子 y 不小于 `pad + title_h`） | 内容区 |

门禁（`check_api` 第 29 段 29a–29j）：

| 编号 | 断言 |
| --- | --- |
| 29a | `Row` 三档 a.x 差异恰好来自主轴（控制变量：交叉轴 y 三档相同） |
| 29b | `Column` 三档 a.y 同上 |
| 29c | 九宫格 9 值的 (x,y) 组合恰好是 3×3 网格，无缺无重 |
| 29d | `CenterLeft` / `TopLeft` / `BottomLeft` 的 a.x 恒 0（左列） |
| 29e | 溢出时 `off=0`（`a.x==0`），且子宽仍被 B10 夹到剩余宽度 |
| 29f | 真实语料：`08_profile` stats 的 `row.x` 居中（`x + total/2 ≈ 180`），`03_detail` buy_row 贴右 |
| 29g | 真实语料：`02_product_list` hdr 与 `03_detail` title_row 的盒**逐字节不变**（`CenterLeft` 反向） |
| 29h | 两侧绘制**不需要改**（`align` 是布局核的事）：canvas 与 Pillow 的布局字段读取集合不变 |
| 29i | 契约同步：`apiVersion 1.23.0`、盒仍 27 字段、`dispatchRules` 38 条 |
| 29j | `align` 不写时盒与改前**逐字节相同**（缺省不回归） |

## §5 变异（实现后）

| 编号 | 变异 | 靶门 |
| --- | --- | --- |
| MUT-1 | 主轴偏移恒 0（等于没实现） | `check_api` 29a |
| MUT-2 | `Row` 主轴用 `cross_y` 而不是 `cross_x`（问错轴） | 29a |
| MUT-3 | `off` 用 `free * k`（不除以 2，居中也贴右） | 29c / A100 |
| MUT-4 | `free` 不夹 0（溢出时偏移为负） | 29e |
| MUT-5 | `Column` 主轴在整盒高度里算（不扣 `title_h`） | A105 |
| MUT-6 | 交叉轴被主轴带跑（`eff_y` 也用了主轴的值） | 29a / A102 |
| MUT-7 | `CenterLeft` 也被推动（主轴对 0 不早退） | 29g |
| MUT-8 | 偏移加到 `cursor` 上但每个子再加一次（累计漂移） | A100 |

**预判**：MUT-5 有 `MUT-5` 类型的风险——`Card` 的 `title_h` 若某屏为 0，这个变异不可观测（E90）。
所以 A105 的用例必须用**有 `title` 的 `Card`**（`title_h > 0`），先验证 `title_h` 实测非 0 再记分。

## §6 实测回填

### 6.1 先红

| 用例 | 断言 | 红的形态 |
| --- | --- | --- |
| A98 | `Row align: CenterRight` 的 a.x **不可能是** 0 | `false is not true` |
| A99 | `Column align: Center` 的 a.y **不可能是** 0 | `false is not true` |
| A100 | 三档落点 0 / 90 / 180 | `0 != 90` |
| A104 | 九宫格 9 值的 x 只产生 0/90/180 | `0 != 90` |
| A105 | `Column` padding 20 时 a.y 必须 110 | `20 != 110` |

首跑 **223 tests / 5 红**，五条全是真断言红，成因是「主轴没人算」。
A101（`CenterLeft` 不动）/ A102（交叉轴不被污染）/ A103（溢出为 0）是**不变量用例**，
实现前就该绿——它们的价值是防**过度修正**，不是防缺口，已在用例注释里写明。

### 6.2 机械改动

只动 `layout.mbt` 的两处分支（Row 与 Column 各加「先量 total、再求 off、cursor 从 `c+off` 起」），
`cross_x`/`cross_y` **一个字符没动**。版本一处 + 两处旧用例硬写版本 + 契约三处（版本 / 规则 38 条）。

### 6.3 门禁

| 门 | 变更 | 实测 |
| --- | --- | --- |
| `check_api` | 新增第 29 段 **29a–29k（11 条）** | **170 项 RESULT OK** |
| `check_tests` | 下限 215 → **223** | 223 |
| `moon test` | 双后端 | **223/223** |
| `cmd/api` | | 72/72 |
| `check_paint` | 不变（47 项） | 红 0（本段不动绘制） |
| `gate.py` | 8 道 | 全绿 |

**契约断言改成"存在性"**：28j 原来钉 `apiVersion === '1.22.0'` 与 `dispatchRules.length === 37`，
本段一升级立刻误红——而 M2-T 的规则一条没删。改成 `ge(version,'1.22.0')` + 「我的字段在模板里」
+ 「我这条规则还在」，沉淀 **E91**。

### 6.4 四处偏差

1. **A105 的原始设计不可达**（规格设计错误）：原想用「带 `title` 的 `Card`」测
   「主轴偏移在内容区内算」，但 `title` 只在 `Card`/`Dialog`/`ListTile` 上、`align` 只在
   `Row`/`Column` 上，**两者没有交集**（`Card` 写 `align` 被闸门拒）。
   改为测 `padding`：`Column 300×300 padding 20` → `a.y` 必须 **110**；
   按整盒算会得 **130**。测的是同一件事（偏移基准是内容区），且两个值可分辨（E83）。
2. **29c 第一版写错**：把 `Row` 的 x 与 `Column` 的 y 拼成「组合」，得到 9 种，误以为该是 3 种。
   正确断法是「`Row` 里的 `(x,y)` 必须是 9 个**不同点**（3×3 网格），少一个说明两格合并了」。
3. **29g 第一版写错两次**：先与「不写 `align`」比——但 `CenterLeft` 的交叉轴是「竖直居中」、
   不写是「靠上」，本来就不该相同；再与 `Center` 比——主轴又不同（0 vs 90）。
   最后定为**与 `TopLeft` 比 `(x,w,h)`**：主轴同为 0、交叉轴不同，所以 x/w/h 必须全同。
   **教训**：反向判据要先问「这两个声明的哪个成分是相同的」，不能凭直觉抓一个邻近值来比。
4. **MUT-9 首跑 MISS，是「无效变异」**：变异只改了 `if ch - raw_total > 0` 的**条件**，
   返回体仍是 `ch - raw_total`——`h > ch` 时返回值完全相同，**行为没变**。
   这是 E90 的第二次命中，形态比 M2-T 那次更糟（那次是 PIL 兜住，这次是脚本自己写漏）。
   修法：变异体同时改条件与返回体；`check_api` 补 **29k**（110 vs 130 可分辨）→ **10/10 CAUGHT**。

### 6.5 度量

| 指标 | 值 | 口径 |
| --- | --- | --- |
| `p` | 1.0 | 223/223 + 72/72 = 295/295 |
| `c` | **1.0** | 14/14 可测新增行 |
| `τ` | 0.0123 小时 | `tools/mttr.py`，样本 44 条 |
| `e` | 0.0 | 可判 71/88 = 80.7% |
| `H` | **0.3626 healthy** | 与 M2-R/M2-T 同值 |

台账新增 2 条（`major`/`VERIFY` 无效变异、`major`/`GATE` 判据脆弱性）并当场关闭，
结转成 E90 的动作化要求与 E91。**88 条 / 81 闭**。

### 6.6 语料实证（基线重打）

`git diff` 逐盒比对，**只有 3 屏 7 个字段变**，与规格卡 §3.4 的预测完全一致：

| 屏 | 盒 | 字段 | 改前 → 改后 |
| --- | --- | --- | --- |
| `03_detail` | `price` | x | 16 → **102** |
| `03_detail` | `buy` | x | 138 → **224** |
| `05_dialog` | `cancel` | x | 44 → **64** |
| `05_dialog` | `ok` | x | 176 → **196** |
| `08_profile` | `s1` | x | 24 → **30** |
| `08_profile` | `s2` | x | 118 → **124** |
| `08_profile` | `s3` | x | 226 → **232** |

**没变的**：`02_product_list` hdr、`03_detail` title_row（`CenterLeft`，主轴 0）、
`07_error`（`Column align: Center` 但内容已撑满，无剩余空间 → off=0）。
盒数仍 96、越界 0。

### 6.7 欠账

1. **canvas 侧仍无像素判据**（长期债）：主轴正确性只有盒表断言守。29h 反向锁住了
   「绘制层不许掺和 align」，但「布局核算对了吗」在画面上没有像素证据。
   要补就得让门禁跑 headless Chrome 取像素，代价未量。
2. **`spaceBetween` / `spaceAround` 没做**：九宫格里没有这两个值，要做得先改 schema（另一次审议）。
3. **`Row.align` 与子节点 `alignment` 的优先级**：现状是「子自己写了 `alignment` 就用自己的，
   否则继承容器的 `align`」（协议 N3 就近原则）。本段没动它，但**主轴**现在有整排对齐，
   而子自己的 `alignment` 也能改自己的交叉轴——两者叠在一起时，整排映射与个体对齐的交互
   还没有系统用例，只在 N3 有单点覆盖。
