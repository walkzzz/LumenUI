# 规格卡 M2-X：`Dialog.closable` 长出 `×`，并把「命中顺序」钉到「绘制顺序」上（API 1.26.0）

> 状态：规格已定，实现与回填见 §6。
> 方法论：CSIV `controlled-sdd-tdd-cybernetics-engineering`。

## §1 目标与非目标

**本段要解决两件事，一件是能力、一件是缺陷，而缺陷是能力的前置条件。**

### 1.1 能力：`Dialog.closable` 是第十例「闸门认、链路不认」

`exp_m2x.cjs`（API 1.25.0 实测）：

| 写法 | `rejected` | 盒数 | Dialog 盒键数 | 盒里有没有 closable / on_close |
| --- | --- | --- | --- | --- |
| 不写 `closable` | 0 | 6 | 28 | 都没有 |
| `closable: true` | 0 | 6 | 28 | 都没有 |
| `closable: false` | 0 | 6 | 28 | 都没有 |
| `closable: true, on_close: "…"` | 0 | 6 | 28 | 都没有 |
| `closable: 1` | 1 | 3 | — | `E1b` |
| `closable` 写在 `Text` 上 | 1 | 5 | — | `E1a:Text 无字段 closable` |
| `on_close` 写在 `Text` 上 | 1 | 5 | — | `E1a:Text 无字段 on_close` |

四种合法写法给出的 Dialog 盒**逐字节相同**（`JSON.stringify` 相等），
`lumen_canvas.js` 里 `closable` 出现 **0** 次、`fillText("×")` 出现 **0** 次
（源码里那唯一一个 `×` 是 `<figcaption>` 的 `${W}×${H}`）。
所以：**写了 `closable: true` 的对话框右上角什么也没有，点也点不到，还不报错。**

### 1.2 缺陷：命中顺序与绘制顺序不同源（05_dialog 实测 5232 个点）

`hit_test` 现在的口径是「按 `depth` 取更深的」，那是「最内层」的近似。
覆盖层打破了这个近似：`05_dialog` 里 `confirm` 的 `depth` 是 **1**（它是 `root` 的直接子），
而它盖住的 `row1`/`row2` 的 `depth` 是 **2**（它们是 `bg` 的子）。
屏幕上 `confirm` 画在 `row1` 之后（后画在上），命中却把点给了 `row1`。

`exp_m2x2.cjs` 对 11 屏语料做 6px 网格采样（33720 点）：

| 屏 | 分歧 |
| --- | --- |
| 01/02/03/04/06/07/08/09/10/11 | **0** |
| 05_dialog | **542**（该屏全部采样点的 1.61%） |

`probe_m2x_dialog.cjs` 用 2px 网格细化，分歧只有两种形状：

```
confirm <- row1 : 3704 点
confirm <- row2 : 1528 点
```

即**被对话框挡住的两行列表仍是可点靶子**。用户看到的是一层不透明的对话框，
点下去触发的却是被它遮住的订单卡片。

**这两件事必须一起做**：`×` 落在标题行右端，那个位置正压在 `row1` 上方（296..320 × 10..34
与 row1 的 16..344 × 16..64 重叠）。**不先修命中顺序，`×` 会被 `row1` 抢走**——
新能力会立刻退化成「画了个点不动的叉」。

**非目标**：

- 不做遮罩点击关闭（点遮罩空白处关对话框）——那是另一个语义问题，见 §3.6 明文限制；
- 不做 `Dialog.enter` 入场动画（schema 认、无动画系统）；
- 不做 `ScrollView.direction/scrollbar/bounce`（BLIND 里剩的另一组，属于滚动容器，另开一段）；
- 不改 `hit_path` 的 parent 链回溯算法（它已经是正确的，错的是 `hit_test` 的取舍）。

## §2 起点事实（实测）

1. `05_dialog` 8 盒：`root/bg/row1/row2/confirm/acts/cancel/ok`，
   `confirm` 矩形 `(20,7,320,122)` `depth=1`；`row1 (16,16,328,48) depth=2`；
   点 `(30,20)` 在 confirm 内、也在 row1 内 → 现在答 `row1`，屏上画的却是 confirm。
2. `pt (200,100)` → `ok`，`pt (30,80)` → `row2`。**只有落在 Dialog 与后代之外的区域被抢**，
   落在 `ok`/`cancel` 上的点是对的（它们 depth 3 > 2）。
3. 10 屏语料里没有任何覆盖层，所以「改成后画者优先」对它们是**零影响**——
   这一条是改判据的安全垫，必须写进用例。
4. `Dialog.on_close` 是 `KBind`，`on_close: close_me`（裸词）与 `on_close: "close_me"`（带引号）
   **都 rej=0**——与 `on_tap` 同一套绑定词法。
5. 语料里 `on_close` 写的是 `"close_confirm"`，而 `apply_step` 的动词表里**没有** `close_confirm`
   → 就算接通，点了也只会 `handled=false`。所以本段必须把语料这条改成真动作（`hide(confirm)`），
   否则「点了能关掉」是假的。
6. `hit_path` 的循环上界是 `chain.length() <= h.depth`；合成盒 `depth = Dialog.depth + 1`，
   链长正好 `depth + 1`，**不需要动 `hit_path`**。

## §3 口径（拍板）

### 3.1 `hit_test`：后画者优先，`depth` 不再参与取舍

```moonbit
// 之前：if b.depth >= cur.depth { best = Some(b) }
// 之后：只要命中就覆盖（盒表顺序 = 绘制顺序 = 后画在上）
if inside { best = Some(b) }
```

**为什么这是唯一正确的口径**：两侧绘制层都是「按盒表顺序依次铺」，后铺的像素盖掉先铺的。
用户点下去期望命中的是**他看见的那个**像素的主人。`depth` 只描述声明树的层级，
它和「谁盖住谁」在覆盖层出现时**必然分裂**（`Dialog` 是 `root` 的直接子，却盖在 `bg` 的后代上面）。
拿 `depth` 近似「最内层」在 M1-C 当时是合理的（那时没有覆盖层），现在它已经错了 5232 个点。

**它不改任何既有结果**：§2.3 实测 10 屏 0 分歧，改后仍 0。改的是「有覆盖层的屏」，
而语料里只有 `05_dialog` 一屏有覆盖层。

### 3.2 `×` 是一个**合成盒**，不是装饰

```
id     <Dialog 的 id> + "__close"
kind   "Close"
parent <Dialog 的 id>
x      fx + w - pad - 24        // pad = Dialog 的 padding（缺省 24）
y      fy + (th - 24) / 2       // th = 标题带高（有标题 30，无标题 0）
w, h   24, 24
depth  Dialog.depth + 1
label  "×"
size   16
```

**为什么必须是盒**：它要能被点到，而命中、冒泡、状态覆盖（`mark_view`/`apply_scroll`）
全都只认盒。做成「绘制层顺手画的一个叉」等于又造一个「看得见点不到」的东西——
那正是本段要消灭的形态。

**为什么在 `emit` 的容器分支**末尾追加**而不是 `sizeof` 里**：`×` 不参与流式布局。
放进 `kids_of` 会被当成一行子内容，把 Dialog 的自动高度从 122 撑到 150（副作用式改几何）。
所以它是在子节点**全部落位之后**直接 `push` 的一个绝对定位盒：
几何零影响（E86 的语义在此成立：Dialog 自身四坐标一个字节不变）。

**为什么放在子节点之后**：盒表顺序 = 绘制顺序。放在最后才能保证它画在 Dialog 与所有后代之上
（`05_dialog` 的 `acts/ok` 是 Dialog 的后代，也会盖住标题行右端）。

**id 冲突**：合成前若 `nodes` 里已存在 `<id>__close`，**不合成**（不猜、不覆盖用户声明的节点）。
这条要写成用例，因为「静默生成一个同 id 的盒」会让 `hit_path` 的回溯走进死循环。

### 3.3 `×` 的动作来自 **Dialog 的 `on_close`**，不来自 `×` 自己

命中盒 `kind == "Close"` 时，`dispatch` 沿 `parent` 找到 Dialog 节点，取它的 `on_close`。
`handler` 记为 `Close` 盒自己的 id（谁被点了就报谁），`action` 是那条动作串。

**为什么不是给盒加第 29 个字段 `act`**：盒表 28 字段已经稳定，加一个「只有合成盒非空」的字段
会把 96 个盒的逐字节形态全动一遍，且所有盒复制点（现在 5 处）都要补——
**收益是一个纯冗余的传播**：`on_close` 已经在节点上，`dispatch` 手里就有 `nodes`。
判据 E86 的反面也是这条：补字段必须证明「不补就做不到」。

**为什么 `handler` 不报 Dialog 的 id**：`handler` 的语义是「谁接住了这一下」，
用户点的是叉。对话框因此被关掉是 `action` 的效果。两者分开才问得清
「叉被点了但没关」和「对话框自己接了点击」的区别。

### 3.4 `×` 的绘制：两侧各一个分支，常量同值

```
canvas  : 圆角浅底（rgba(0,0,0,0) 不填充）+ 居中 '×'，色 #6b7280（= on_surface_variant），16px
Pillow  : 同上，字体 DejaVuSans，anchor 居中
```

**不画 hover、不画按下态**：两侧都没有指针状态机（同 M2-B 的「无动画」纪律）。
画一个假的 hover 等于承诺一个做不到的交互。

### 3.5 语料 `05_dialog` 的 `on_close` 改成 `hide(confirm)`

原值 `close_confirm` 不在 `apply_step` 的动词表里，点了 `handled=false`。
改成真动词之后，**「点叉 → 对话框消失」是端到端可验的**，
验收图可以直接给「点之前 / 点之后」两态。
这不是为了凑图——语料里躺着一个永远不会生效的绑定，本身就是缺陷（同 `mask` 那条）。

### 3.6 明文限制（写进契约 dispatchRules）

1. 遮罩不参与命中测试：点遮罩空白处**什么也不发生**（不是「关闭对话框」）。
   为什么不做：`mask` 是绘制属性，让它同时是交互属性会让「我要遮罩但不想被点关」无法表达；
   而 `Dialog` 目前没有「可点空白」的表达位置。留待需要时单独设计。
2. `×` 不参与 `enabled`：`Dialog` 没有 `enabled` 字段，`Close` 盒的 `en` 恒 `true`。
3. `×` 只出现在 `closable: true` 的 `Dialog` 上；`closable: false` 与不写等价（同 `mask`，
   `false` 既是缺省也是正确语义，不需要哨兵）。
4. 同屏多个 `closable` Dialog 各有一个 `×`，id 由各自的 Dialog id 派生，互不冲突。

## §4 判据

### 4.1 用例（`m2x_wbtest.mbt`，lib）

| 编号 | 断言 |
| --- | --- |
| A125 | `closable: true` 的 Dialog 多出且只多出一个 `kind=="Close"` 的盒，`parent` 指向该 Dialog |
| A126 | 不写 / `closable: false` **都不出** `Close` 盒（`false` 与缺省等价） |
| A127 | `Close` 盒矩形 = `(fx+w-pad-24, fy+(th-24)/2, 24, 24)`；Dialog 自身四坐标与不写时**逐字段相同** |
| A128 | `Close` 盒在盒表里排在 Dialog 的**所有后代之后**（顺序 = 绘制顺序） |
| A129 | 用户已声明 `<id>__close` 时不合成（且不产生同 id 两盒） |
| A130 | 无标题的 `closable` Dialog 也出 `×`，且 `y` 不为负、不越出 Dialog 矩形 |

### 4.2 用例（`cmd/api/m2x_wbtest.mbt`）

| 编号 | 断言 |
| --- | --- |
| A131 | `lumen_dispatch` 点 `×` 中心 → `id == "<d>__close"`、`kind=="Close"`、`action == on_close` 的值 |
| A132 | 上条 `on_close: "hide(d)"` 时，回包的 `state` 里 `hidden` 含 `d`，且 `boxes` 里不再有 `d` |
| A133 | `closable` 但没有 `on_close` → 命中 `×` 时 `handler==""`、`action==""`、`handled=false`、`hit==true` |
| A134 | `on_close` 裸词（KBind）与带引号两种写法取到**同一条** `action` |

### 4.3 用例（命中顺序，`m2x_wbtest.mbt` + `cmd/api`）

| 编号 | 断言 |
| --- | --- |
| A135 | 覆盖层场景：`Stack` 里 `Dialog`（depth 小）盖住 `ListTile`（depth 大），点重叠区 → `Dialog` |
| A136 | `05_dialog` 点 `(30,20)` → `confirm`（改前是 `row1`）；点 `(200,100)` 仍 → `ok` |
| A137 | 网格采样自证：对每屏语料按 4px 网格，`lumen_hittest` 的答案 == 「盒表顺序最后一个包含点的盒」，分歧 0 |
| A138 | 10 屏无覆盖层语料的命中结果与 1.25.0 **逐点相同**（改判据不许动无覆盖层的行为） |

### 4.4 门禁（`check_api` 第 32 段 32a–32n / `check_paint` P52–P55）

- 32a `Close` 盒字段齐全且值域合法（`kind` 是 `Close`、`label` 是 `×`、`parent` 是 Dialog）
- 32b 两侧源码常量审计：`Close` 字面量在 `lumen_canvas.js` 与 `paint_layout.py` 各出现 ≥1 次
- 32c 契约 `dispatchRules` 含「命中顺序 = 盒表顺序」与三条限制
- 32d `05_dialog` 盒 8→9、`Close` 恰好 1 个、`confirm` 几何不变
- 32e 点 `×` 前后 `state.hidden` 的差分（端到端）
- 32f 4px 网格采样分歧 0（对 11 屏全量）
- 32g `Close` 盒不出现在非 `closable` 的 Dialog 上（11 屏里只有 05_dialog 有）
- P52 `05_dialog` 的 `×` 像素：`(292..316, 10..34)` 内有墨色、且不含纯白（证明真画了）
- P53 同一屏不画 `×` 的对照（`closable:false`）该区域为 Dialog 底色
- P54 点叉后重绘：`confirm` 区域恢复成背景内容（`hide` 生效的像素证据）
- P55 `×` 不越出 Dialog 右边界（右侧 4px 内无墨）

实现时**多出两条**，都是被变异逼出来的，记在这里而不是偷偷加：

- 32h `Close` 排在父 Dialog 的**全部后代**之后（E94 推论一；实测 index 8 > 父 4 > 末子 5）
- 32i 点遮罩空白什么也不发生（遮罩不参与命中，`handled=false`）
- 32j 用户已声明 `<id>__close` 时不合成（只剩用户那个 `Text`）
- 32k `hit_test` 源码里没有 `depth` 比较（E94 的另一半；32f 只能证明「今天这 11 屏对了」）
- 32l 叉的语义域：`radius=-1`、`fit`/`tone`/`ink` 空（第一次跑 `check_api` 时 28f 抓到的正是 `radius:0`）
- 32m **canvas 真画了叉**：`drawBox` 喂假 ctx，断言 `fillText("×")` + `fillStyle=MUTED_INK` + `font 32px`
- 32n `vis=false` 的叉不许产生任何 ctx 调用

### 4.5 新判据 E94

> **命中顺序必须等于绘制顺序**：`hit_test` 只许按盒表顺序取最后一个包含点的盒，
> 不许用 `depth` 近似「最内层」。判据两层：(a) 采样一致性（每屏网格采样，答案 == 顺序法答案）；
> (b) 反例（构造「覆盖层 `depth` 小于被覆盖兄弟」的屏，重叠区必须给覆盖层）。
> 推论：任何「合成盒」都必须排在它所覆盖的盒**之后**，否则它与 E93 一样会把顺序当巧合。

## §5 版本与影响面

| 项 | 1.25.0 | 1.26.0 |
| --- | --- | --- |
| `API_VERSION` | `"1.25.0"` | `"1.26.0"` |
| 盒字段 | 28 | **28（不变）** |
| `dispatchRules` | 40 | **42** |
| `05_dialog` 盒数 | 8 | **9** |
| 11 屏盒合计 | 96 | **97** |
| `lumen test` 用例 | 242 | **258**（默认包集）+ 81（`cmd/api`） |
| 审计 BLIND | 14 | **13**（`Dialog.closable` 转 VISION；`Dialog.on_close` 仍登记为交互路 SKIP，由 32e/A131 行为判据守） |

**盒数变化是能力增长的必然**（新增一个有位置、能命中的盒），不是「补字段动了既有盒」，
所以 E86 不适用；但**既有 96 个盒的几何必须一个字节不变**，这一条要单独钉。

## §6 实现回填（完成后写）

### 6.1 改动文件

| 文件 | 改动 |
| --- | --- |
| `probe/lumen-moon/layout.mbt` | `hit_test` 去掉 `depth` 比较（E94）；`emit` 容器分支末尾合成 `Close` 盒（29 行，含钳位与 id 冲突让开） |
| `probe/lumen-moon/event.mbt` | `dispatch` 把 `find_handler` 换成 `Close` 特判（沿 `parent` 取 `on_close`） |
| `probe/lumen-moon/corpus.mbt` | `05_dialog` 的 `on_close: "close_confirm"` → `"hide:confirm"`（原值不在动词表里） |
| `probe/lumen-moon/m2x_wbtest.mbt` | 新，A125–A130 / A135 / A136 / A138 / A141 |
| `probe/lumen-moon/cmd/api/m2x_wbtest.mbt` | 新，A131–A134 / A139 / A140 |
| `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION = "1.26.0"` |
| `assets/render/lumen_canvas.js` | `case 'Close'`（居中灰叉，不画 hover） |
| `tools/paint_layout.py` | `if k == "Close"`（同口径，`MUTED_INK`） |
| `schema/api-contract.json` | 1.26.0 / `dispatchRules` 42 条 / 盒仍 28 字段 |
| `tools/check_api.mjs` | `nativeBoxes` 基准（8 处 `=== 96` 全改）+ 第 32 段 32a–32n |
| `tools/check_paint.py` | P52–P55（`close_paint()` 成对控制变量） |
| `tools/check_tests.py` | 下限 240→258、`cmd/api` 72→81 |
| `assets/render/layout_*.json` | 11 份重生成（05_dialog 9 盒，含 `confirm__close`） |

### 6.2 撞红与纠错（5 次）

1. `Array.find` 在 MoonBit **不存在** → A136 改手写循环。
2. `for extra in [[], [...]]` 数组字面量类型推断失败 → 先声明 `let none : Array[(String,String)] = []`。
3. **A135 一开始红**：Stack 里 Dialog 自动高度 78 垂直居中到 `y=161`，与 `row1`（16..64）不重叠
   → 给 Dialog `height: 400` 撑满（`dy0<cy` 被钳到 0）。**这说明「构造一个覆盖层用例」本身要小心**：
   覆盖层必须真的盖住目标，否则用例在测空气。
4. **动作语法是冒号不是括号**：语料写 `hide:hint`，我按直觉写成 `hide(d)`，`split_verb` 只认 `:`，
   点了 `handled=false`。且**裸词不能含冒号**（`on_close: hide:d` → `E0 Unexpected token ':'`），
   所以 `on_close` 想写动作必须加引号 → A134 改测「裸词 vs 引号等价 + 裸词带冒号必 E0」。
5. **A132 数错了层**：`count_of(out, "\"id\":\"d__close\"")` 把回包**顶层**的 `id`（谁被点了）
   也数进去 → 改用 `boxes_part(out)` 只数 boxes 段。

### 6.3 变异（10 条，首轮 9/1 → 修后 10/10）

| # | 变异 | 首轮 | 抓它的判据 |
| --- | --- | --- | --- |
| MUT-1 | `hit_test` 退回 `depth` 法 | CAUGHT | 32f：分歧 530/2145，首个 `05_dialog(20,20)` 实际 `row1` 顺序 `confirm` |
| MUT-2 | 叉的 `x` 少减一个 `pad` | CAUGHT | 与 native 逐字段 + A127 |
| MUT-3 | 叉的 `parent` 写成空 | CAUGHT | 32a / 32e / 32h（14 行红） |
| MUT-4 | `dispatch` 不认 `Close` | CAUGHT | 32e / A131 |
| MUT-5 | id 冲突仍合成 | CAUGHT | 32j / A129 |
| MUT-6 | 叉的 `radius` 给 0 | CAUGHT | 28f（`radius` 语义域） |
| MUT-7 | `closable` 缺省就出叉 | CAUGHT | A139 / 32g |
| **MUT-8** | **canvas 不画叉（删 `fillText`）** | **MISS** | 当时无判据 → 补 32m/32n 后 CAUGHT |
| MUT-9 | Pillow 画叉用白 | CAUGHT | check_paint P52 |
| MUT-10 | 叉的 `y` 不居中 | CAUGHT | 与 native 逐字段 + A127 |

MUT-8 是本段最有价值的一次 MISS：它暴露了「canvas 侧只有语法审计」的欠账，
不是修一个数字，而是补两道判据（32m 行为 + 32n 边界）。修完必须**复跑**它才算真关。

### 6.4 门禁数字（1.26.0）

| 门 | 结果 |
| --- | --- |
| `moon test` | **258/258**（默认包集）+ `cmd/api` **81/81** |
| `check_api` | **202 项 / 32 段，RESULT OK** |
| `check_paint` | **55 项，红 0** |
| `check_tests` | 下限 258 / 81 |
| 11 屏盒 | **97**（05_dialog 9） |
| `gate.py` | **8 道全绿** |
| 覆盖率 merged | **1281/1411 = 0.9079** |
| 变更覆盖率 c | **1.0（16/16）**，87 行落在采不到的位置 |
| 审计 BLIND / VISION / SKIP | **13 / 52 / 10** |
| H | **0.3434（healthy）** |
| 台账 | **98 条 / 93 闭**（本段新增 4 条，全部当段关闭） |
| 复盘 open | 5 条，全是历史遗留（skill 侧 3 + D32 Button 1 + 台账 found_phase 1），本段 0 新增 |

### 6.5 与规格卡的偏差（如实）

| 规格卡原计划 | 实际 | 原因 |
| --- | --- | --- |
| `dispatchRules` 41 条 | **42 条** | 拆成「E94/命中顺序」与「closable 契约 + 三条限制」两条，合一条会让宿主分不清「顺序」与「这个字段」 |
| 用例「约 253」 | **258 + 81** | 多出 A141（覆盖率补口）与 A139/A140（边界/覆盖区命中） |
| 审计 BLIND → 12 | **13** | `Dialog.on_close` 是交互路字段（`INTERACTION_ONLY`），审计**永远**把它判 SKIP，不是本段能改的；它的消费由 32e/A131 守 |
| 32a–32l（12 条） | **32a–32n（14 条）** | 32h/32i/32j/32k 是从 E94 推论与「id 冲突」推出来的，32m/32n 是 MUT-8 逼出来的 |
| P52 取样 `(292..316, 10..34)` | 用 `close_boxes_on.json` 读矩形，不硬编码 | 硬编码坐标一改布局就失效（E91 的同精神） |
