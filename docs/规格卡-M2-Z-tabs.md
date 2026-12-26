# 规格卡 · M2-Z：`Tabs.active` / `Tabs.count`

- 状态：起草（起点实测已毕）
- 目标 API：1.27.0 → **1.28.0**
- 组件：`Tabs`（叶子，不在 `containers` 内）
- 起手口径：用户「继续开发 无阻塞 不打断 不询问我」；方法论 CSIV

---

## §1 起点实测（`.csiv/exp_m2z.cjs`，API 1.27.0）

### 1.1 第十二例成立

七种写法与「不写」**盒表逐字节相同**：

| 写法 | 盒表 | `bar` 盒几何 | 承接字段 |
|---|---|---|---|
| 不写 | 基线 | `[12,42,336,40]` | `prog:0 frac:0 ph:false sec:false on:false tone:""` |
| `active: 0` | **SAME** | 同 | 同 |
| `active: 2` | **SAME** | 同 | 同 |
| `active: 5` | **SAME** | 同 | 同 |
| `count: 2` | **SAME** | 同 | 同 |
| `count: 4` | **SAME** | 同 | 同 |
| `count: 6` | **SAME** | 同 | 同 |
| `count: 4 + active: 2` | **SAME** | 同 | 同 |

盒仍是 **29 字段**，`tabs`/`tab` 都不存在，`prog`/`frac`/`ph`/`sec`/`on`/`tone` 全落缺省——**没有任何字段承接这两个声明**。

### 1.2 两侧源码各 0 次

| 文件 | `b.active` | `b.count` | `active` | `count` | Tabs 分支 |
|---|---|---|---|---|---|
| `lumen_canvas.js` | 0 | 0 | 0 | 0 | `case 'Tabs'` 1 处 |
| `paint_layout.py` | 0 | 0 | 0 | 0 | `if k == "Tabs"` 1 处 |

两侧 Tabs 分支都只做两件事：**白底矩形** + **底部 2px 灰线**，然后 `return`。`active`/`count` 一次也没被读过。第十一例（`Card.radius`/`Card.elevation`）同型。

### 1.3 语料零覆盖（比 M2-Y 更彻底）

- **11 屏 97 盒，`kind == "Tabs"` 的 0 个。**
- `09_tabs` 是语料里名字唯一带 tabs 的屏，但它的盒构成是 `{Column:2, Row:1, Button:3, Text:1, ListTile:2}`——**源码里 `Tabs` 出现 0 次**。
- 也就是说这套「标签栏」是**手搭的**：`Row` 横排 + 三个 `Button { variant: Ghost }`，靠 `selected: true` + `on_tap: "select:tab_a;show:panel_a;hide:panel_b;hide:panel_c"` 自己实现互斥与切面板。

后果与 M2-Y 的 `Card` 同型、但更重一层：`Card` 至少 schema 与绘制分支对着同一个组件；`Tabs` 是**组件造好了、语料从来不用、绘制只画了两个矩形**。给它接字段能通过全部门禁，屏上一个像素都不变。

### 1.4 顺手测出闸门的真缺口：跨字段约束没人管

单字段域是完备的（先实跑再记码）：

| 写法 | 结果 |
|---|---|
| `active: -1` / `active: 33` / `active: 1.5` | 拒 `E1b` |
| `count: 0` / `count: 33` / `count: heavy` | 拒 `E1b` |
| `Text { active: 2 }`（非 Tabs） | 拒 `E1a: Text 无字段 active` |

但：

```
count: 2 + active: 5  →  rej = 0     ← 放过了
```

两个字段各自都在合法域内（`active∈[0,32]`、`count∈[1,32]`），**合起来是无意义的**：只有 2 个槽位，却说「第 5 个是活动的」。闸门逐字段校验，没有跨字段层，于是这种声明一路走到绘制层——而绘制层如果照 `active` 去算左边界，会算出 `x + w*5/2`，**指示条落到盒外**。

这不是「Tabs 的小毛病」，是闸门的一个类缺口：以后 `Slider { min: 10, max: 5 }`、`ProgressBar { value: 150, total: 100 }`（现在靠 `prog_of` 钳位兜着，属于下游兜底而非声明侧拒绝）都会踩同一块。

---

## §2 形态拍板

`Tabs` 是叶子，不能挂子，也没有 `labels` 字段——所以「槽位里写什么字」本段**无法表达**。三条路：

| 方案 | 内容 | 裁断 |
|---|---|---|
| A | 只接 `count`/`active` 的**几何语义**：`count` 等分出槽位与分隔线、`active` 那格底部出主色指示条；不承诺文字 | **采** |
| B | 另加 `labels: KStr`（"全部,已支付,已取消"），并把语料 `09_tabs` 改写成真 `Tabs` | 排到下段（M2-AA） |
| C | 放弃 `Tabs`，把语料的手搭版视为正解、删掉组件 | 否：schema 有组件、契约已暴露，删是倒退 |

选 A 的理由：本段的性质是**把已声明的字段接到链路上**，不是设计新组件。加 `labels` 会同时动 schema 字段集、语料结构、既有 97 盒（`09_tabs` 重写必动盒），三件事一起做就分不清「哪个改动让哪条判据变绿」。A 做完，`Tabs` 至少是「能表达一个真实可见的标签栏」，且**零像素回归**（见 §3.3）。

B 的欠账**写进 §6 与本卡**，不假装 A 已经解决「Tabs 没有标签」这件事。

---

## §3 口径（会写进契约第 45–47 条）

### 3.1 盒新增两个字段

| 字段 | 名 | 类型 | 缺省 | 域 |
|---|---|---|---|---|
| 30 | `tabs` | Int | `-1` | `-1` = 没写 `count`（不画槽位）/ `>=1` = 槽位数 |
| 31 | `tab` | Int | `-1` | `-1` = 没写 `active` 且没写 `count` / `>=0` = 活动槽位索引 |

哨兵取 `-1` 而非 `0`，理由同 E89：`active: 0`（第一格）与 `count` 的最小合法值 `1` 都是**有意义的显式值**，哨兵必须落在合法域之外。

盒字段顺序：`...,mask,elev,tabs,tab`（共 **31** 字段）。

### 3.2 缺省在布局核解析，绘制层不做判断

- `tabs = int_field("count", -1)`，只有 `kind == "Tabs"` 才有值，其余组件恒 `-1`。
- `tab`：
  - `count` 没写 → `-1`（整条 `Tabs` 按「只有基线」画，与 1.27.0 像素一致）；
  - `count` 写了、`active` 没写 → **`0`**（有槽位就总得有一格亮，等价于 `active: 0`）；
  - 都写了 → `active` 原值。

绘制层只看到 `tabs > 0 → 等分 count 格、tab 那格亮`，**不许自己再判「active 缺省算几」**。理由同 E87（语义色在库侧解析）：两侧各写一遍缺省，就等于给同一个概念两个答案。

### 3.3 等分公式（两侧逐字相同，写进契约）

设盒 `(x, y, w, h)`、`count = tabs`、`i ∈ [0, count)`：

```
左边界  L(i) = x + w * i / count          // 整数除法，向零截断
右边界  R(i) = x + w * (i + 1) / count
格宽    W(i) = R(i) - L(i)
```

三条限制：

1. **除零**：`tabs <= 0` 直接不进这个分支，公式不会遇到 `count = 0`。
2. **不越界**：`R(count-1) = x + w*count/count = x + w`，最后一格右边界正好是盒右边界，**不会溢出**（这是用 `L/R` 而不是 `L + W` 累加的理由——累加会因每格截断而逐渐右偏）。
3. **抽稀**：`W(i) < 4px` 时不画分隔线（1px 线挤在 2–3px 格里只会糊成一条灰带）。这条是**纯视觉下限**，不参与布局、不新增盒。

### 3.4 绘制产物（两侧）

在现状（白底 + 底部 2px `MUTED` 基线）之上**只加两件**：

| 元素 | 位置 | 颜色 | 尺寸 |
|---|---|---|---|
| 槽位分隔 | `x = L(i)`，`i ∈ [1, count)`，画竖线 | `MUTED` `#e5e7eb` | `1px` 宽，`y + 8` 到 `y + h - 4`（上下各让 8/4，不贴边） |
| 活动指示条 | `x = L(tab)`，`y = y + h - 2` | `PRIMARY` `#2563eb`（canvas）/ `PRIMARY`（Pillow） | 宽 `W(tab)`、高 `2px`，**盖在基线上** |

**基线仍画**（`count` 没写时它就是唯一可见物，1.27.0 的像素靠它零回归）；指示条盖上去，视觉上是「这一段亮起来」。

`tab >= count` 到不了绘制层（§4 的 `E3` 在闸门拒），所以这里**不做钳位**——写一个永不执行的分支等于留一块永不被检验的代码（同 `prog_of` 的注释口径）。

---

## §4 判据（准出）

### 4.1 闸门新增 `E3`：跨字段约束

`E3` 为**跨字段**错误码（区别于 `E1a` 无字段 / `E1b` 值域 / `E1c` 结构 / `E2` 延迟挂载）。

本段只落一条规则（`Tabs`）：

| 声明 | 结果 |
|---|---|
| `active: k` 且**没有** `count` | 拒 `E3`：`active` 需要 `count` 才成立 |
| `active: k` 且 `count: n`，`k >= n` | 拒 `E3`：活动槽位越界 |
| `count: n`（不写 `active`） | 通过，`tab = 0` |
| `active: k` 且 `count: n`，`k < n` | 通过 |

规则**只对 `Tabs` 生效**，且写在 `check_line` 里（同一条声明内，比 M2-I 的「同父唯一 selected」更靠前）。

### 4.2 新错误码要暴露的三处

1. `check_api.mjs` 有断言「诊断码集合」的地方要加 `E3`（若没有集合断言，则加在 M2-Z 段里显式判）。
2. `schema/api-contract.json` 的 `note` 或规则里写明 `E3` 存在（不新增字段，只补一句）。
3. `probe/lumen-moon/README.md` 的错误码表。

### 4.3 准出判据编号

- **E96**：跨字段约束属于闸门职责。逐字段域校验拦不住「各自合法、合起来无意义」；这类声明必须在声明侧拒，不许下移到绘制层钳位。（反例：`count: 2, active: 5` 在 1.27.0 通过）
- **E97**：两端共用的几何公式必须写成**边界式**而非累加式。`L(i)=x+w*i/count`、`R(i)=x+w*(i+1)/count` 的最后一格右边界精确等于 `x+w`；累加 `L(i+1)=R(i)` 会因每格截断逐格右偏，末尾丢 1–2px。
- **E95 复用**：两侧机理不同（canvas `fillRect` vs Pillow `rectangle`）→ 只判**存在性 / 单调性 / 边界性**，不判等值。

### 4.4 用例清单（先红）

lib `m2z_wbtest.mbt`：

| id | 断言 |
|---|---|
| A154 | 不写 `count`：`tabs == -1`、`tab == -1` |
| A155 | `count: 4`：`tabs == 4`、`tab == 0`（缺省解析） |
| A156 | `count: 4, active: 2`：`tabs == 4`、`tab == 2` |
| A157 | 非 Tabs 写不了（`Text` 无 `count`，构造 `Node` 直喂）：`tabs == -1`、`tab == -1` |
| A158 | `count: 1`：`tab == 0`、`tabs == 1` |
| A159 | 闸门：`active: 2` 无 `count` → `E3` |
| A160 | 闸门：`count: 2, active: 5` → `E3` |
| A161 | 闸门：`count: 2, active: 1` → 通过 |

`cmd/api` `m2z_wbtest.mbt`：A162–A164（JSON 里 `tabs`/`tab` 出现、`count:4,active:2` 的值、`rejected` 计数）。

### 4.5 像素判据（`check_paint.py` P63–P67）

自建屏（同 M2-Y 的 P56–P62 范式，**不动语料**）：

| 编号 | 判什么 | 判法 |
|---|---|---|
| P63 | `tabs == -1` 与 1.27.0 零回归 | 与「只有基线」的参照图逐像素相同 |
| P64 | `count: 4` 有 3 条分隔线 | 在 `y+20` 高度扫 4 格边界左右 1px，灰像素存在 |
| P65 | `active: 0` vs `active: 3` 指示条位置不同 | 两图在 `[x, x+w/4)` 与 `[x+3w/4, x+w)` 的 `PRIMARY` 计数**互为镜像**（存在性 + 单调性，不判等值） |
| P66 | 指示条宽 = 格宽 | 单独 `count: 2`，`active: 0`：`PRIMARY` 像素的右边界 < `x + w/2 + 2`，`active: 1` 的左边界 > `x + w/2 - 2`（边界性） |
| P67 | `W(i) < 4` 抽稀 | `count: 32`（宽 336 → 每格 10.5px，仍 > 4）**不适用**；改用窄屏 `w: 96, count: 32`（每格 3px）→ 分隔线数 **0** |

> P67 的窄屏要靠外层 `Column { width: 96 }` 造。若实测 `Tabs` 不吃父宽（永远是 336），则 P67 改为「`count` 极大时线数 < `count-1`」的**单调性**判法，并在 §6 如实记录。

### 4.6 canvas 侧（`check_api.mjs` 第 34 段 34a–34j）

用 Proxy 假 ctx（同 33g 范式）判：

| 编号 | 判什么 |
|---|---|
| 34a | `tabs == -1`：`fillRect` 调用数 == 2（白底 + 基线），**没有** `PRIMARY` |
| 34b | `count: 4`：出现 3 次 `#e5e7eb` 竖向 `fillRect`（宽 1–2px、高 < h） |
| 34c | `count: 4, active: 2`：`#2563eb` 的 `fillRect` 起点 x 落在第 3 格（成对判 `active:0` 落在第 1 格） |
| 34d | 指示条高 == 2*S、宽 == 格宽（±1） |
| 34e | 最后一格右边界 == `x + w`（E97 边界式） |
| 34f | `tab` 越界不崩（直喂 `Node` 绕过闸门：`tab=99, tabs=4`）→ 不抛异常（**只判不崩**，因为闸门保证到不了） |
| 34g | 单份 `MUT` 判 `tabs` 读的是 `b.tabs` 不是 `b.count`（源码层） |

---

## §5 影响面清单

| 文件 | 改什么 |
|---|---|
| `probe/lumen-moon/layout.mbt` | `Box` 加 `tabs`/`tab`（第 30/31）、新增 `tabs_of`/`tab_of`、emit 构造、JSON 序列化、**5 处盒复制点**、`Close` 合成盒补 `-1` |
| `probe/lumen-moon/scroll.mbt` | 2 处复制点（上面 5 处的后 2 处） |
| `probe/lumen-moon/check.mbt` | `check_line` 末尾加 `E3` 跨字段规则（Tabs 的 `active`/`count`） |
| `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION = "1.28.0"` |
| `probe/lumen-moon/m2z_wbtest.mbt` | 新，A154–A161 |
| `probe/lumen-moon/cmd/api/m2z_wbtest.mbt` | 新，A162–A164 |
| `assets/render/lumen_canvas.js` | `case 'Tabs'` 重写成块级分支（等分 + 分隔 + 指示条） |
| `tools/paint_layout.py` | `k == "Tabs"` 分支重写（同公式） |
| `schema/api-contract.json` | 1.28.0、31 字段、`dispatchRules` 44→47（45 E96 / 46 E97 / 47 Tabs 绘制口径）、note 提 `E3` |
| `tools/check_api.mjs` | 28f 加 `tabs`/`tab` 白名单、新增第 34 段 34a–34g |
| `tools/check_paint.py` | P63–P67 |
| `tools/check_tests.py` | 基线按实测上调 |
| `assets/render/layout_*.json` | 11 份重生成（每屏 +2 字段，`tabs`/`tab` 恒 `-1`） |
| 文档 | `docs/准出判据.md` E96/E97、`设计概要.md` §13W、`README.md` `### M2-Z`、本卡 §6 回填 |

**不动**：`corpus.mbt`（11 屏仍 97 盒，`Tabs` 仍是 0 覆盖——零回归的前提）。

---
## §6 回填（实现后补）

### 6.1 改动清单

| 侧 | 文件 | 改动 |
| --- | --- | --- |
| 布局核 | `probe/lumen-moon/layout.mbt` | `Box` +`tabs`/`tab`；新增 `tabs_of`/`tab_of`；emit/JSON 序列化各 +2；3 处复制点；`Close` 合成盒补 `-1` |
| 布局核 | `probe/lumen-moon/scroll.mbt` | 2 处复制点 |
| 闸门 | `probe/lumen-moon/check.mbt` | `E3` 两条规则块；`count_v`/`active_v` 记录；`check_file` fatal 判定加 `E3` |
| API | `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION = "1.28.0"` |
| 绘制（canvas） | `assets/render/lumen_canvas.js` | `case 'Tabs'` 3 行 → 24 行（基线 / 分隔循环 / 指示条） |
| 绘制（Pillow） | `tools/paint_layout.py` | `k == "Tabs"` 分支重写 |
| 契约 | `schema/api-contract.json` | `apiVersion 1.28.0`；`boxes` 末尾 `,tabs,tab`（31 字段）；`dispatchRules` 44 → **47**（第 45=E96、46=E97、47=Tabs 契约） |
| schema | `schema/lumen-schema.json` | `Tabs.active.hi` 32 → 31 + `note` |
| 门禁 | `tools/check_api.mjs` | 28f 加 `tabsBad`/`pairBad`；33a 链尾判到 `tab` 且 `ctrFields.length === 31`；新增 **34 段 34a–34k（11 条）**；helper `zScreen`/`zTabs`/`zDiag`/`zCtx`/`zDraw`/`zClusters` |
| 门禁 | `tools/check_paint.py` | 新增 **P63–P69（7 条）** |
| 门禁 | `tools/check_tests.py` | `DEFAULT_MIN_TESTS = 278`；`cmd/api: 87` |
| 用例 | `probe/lumen-moon/m2z_wbtest.mbt` | **新**，A154–A161 + `z_tabs_screen` |
| 用例 | `probe/lumen-moon/cmd/api/m2z_wbtest.mbt` | **新**，A162–A164 + `z_api_screen` |
| 语料 | `assets/render/layout_*.json` | 11 份重生成，每屏 +2 字段恒 `-1`；`09_tabs` 仍 9 盒、11 屏仍 97 盒 |

### 6.2 撞红与纠错（7 次）

1. **变异脚本 5 条静默不匹配**——`read()` 用 `newline=''` 保留 CRLF，多行锚点写 `\n`，
   MUT-1..5 白跑；`skip` 不计汇总、退出码仍 0。修：read 归一 LF / write 恢复原行尾。
2. **34d 期望 90 实测 180**——`drawKind` 的 `w` 已是像素，期望按逻辑宽算。
   修 `wantW = trunc(w*2*3/4) - trunc(w*2*2/4)`。
3. **MUT-4 首轮 MISS**——①变异只改分隔线而 34e 判指示条 ②34b 只数数量
   （720/n 整除时累加式位置全对）。修：变异连指示条一起换 + 新增 34k/P69 位置判 + MUT-13。
4. **审计把 `Tabs.active` 判 REJECT**——基线无 `count` 被 `E3` 拒；补 `count: 3` 仍红
   （`32 >= 3`）；补 `count: 32` 才 VISION。顺带逼出 `hi = 32` 取不到的既有缺陷。
5. **`K()` helper 用法错**——`count` 写到字段表外。改 `K('k', ', count: 32')`。
6. **`check_api` ENOENT**——`cov_m2v.py` 的 `moon clean` 删了 `_build`，重建后重跑。
7. **验收页 ⑦ 只画 0 条线**——`Column { width: 96, padding: 20 }` 内容宽只剩 56，
   `56/16 = 3.5px` 也被抽稀。修：`width` 按内容宽算，外层 `+40`。

### 6.3 变异（13/13 CAUGHT）

MUT-1 `tab` 恒 -1 / MUT-2 `tabs` 恒 -1 / MUT-3 不画基线 / MUT-4 两端累加式
（**首轮 MISS**）/ MUT-5 抽稀阈值 `2*S` / MUT-6 指示条不盖基线 / MUT-7 `E3` 判 `>` /
MUT-8 删「有 active 无 count」规则 / MUT-9 分隔线宽 `2*S` / MUT-10 指示条固定宽 /
MUT-11 `hi` 回 32 / MUT-12 无 count 也设 `tab=0` / MUT-13 Pillow 侧累加式。

结果存 `.csiv/mut_m2z_result.json`，脚本 `.csiv/mut_m2z.py`（可单跑 `python mut_m2z.py MUT-4`）。

### 6.4 门禁数字

| 门 | M2-Y | M2-Z |
| --- | --- | --- |
| `moon test`（全包集） | 273 | **281** |
| `moon test -p cmd/api` | 84 | **87** |
| `check_api` | 214 项 / 33 段 | **224 项 / 34 段** |
| `check_paint` | 62 项 | **69 项** |
| `gate.py` | 8 道 | 8 道全绿 |
| 覆盖率 merged | 0.9082 | **0.9100** |
| 变更覆盖率 `c` | 1.0（6/6） | **1.0（19/19）** |
| 审计 BLIND / VISION / SKIP / REJECT | 11/54/10/0 | **9/56/10/0** |
| `H` | 0.3445 | **0.3469** |
| 台账 | 103 / 98 闭 | **110 / 105 闭** |

### 6.5 与规格卡的偏差全表

| 规格卡写的 | 实际做的 | 原因 |
| --- | --- | --- |
| 盒字段 `tabs`/`tab`，哨兵 `-1` | 一致 | — |
| 缺省：没 `count` → 两字段皆 `-1`；有 `count` 无 `active` → `tab = 0` | 一致 | — |
| 边界式 `L(i)=x+w*i/n` | 一致，且**先乘后除**（`w*i` 先算） | 避免 `w/n` 先截断 |
| 新错误码 `E3` | 一致，另补「有 active 无 count 也 E3」 | 规格卡只写了 `a>=n` 一条 |
| 分隔线 `MUTED` 宽 `S`，`y+8*S` → `y+h-4*S` | 一致 | — |
| 指示条宽=格宽、高 `2*S`、盖基线 | 一致 | — |
| 格宽 < `4*S` 抽掉分隔 | 一致，且**指示条不抽** | 指示条是唯一「当前在哪」的线索 |
| （规格卡未提）`Tabs.active.hi` 调整 | **32 → 31** | `active < count <= 32`，32 取不到 |
| （规格卡未提）`check_tests` 门槛 | 278 / 87 | 用例数变化 |
| （规格卡未提）`Checkbox`/`Switch` 等既有盒 | 恒 `-1`，零回归 | E86 |

**唯一的功能性偏差**：`E3` 多判一条「有 `active` 无 `count`」。
理由：`Tabs { active: 2 }` 不知道分几格，亮第 3 格无从谈起，同属跨字段错误。
这条补上后 34b 与 A160 才有判据可挂（MUT-8 就是删它）。