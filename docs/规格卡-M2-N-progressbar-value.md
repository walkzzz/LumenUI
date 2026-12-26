# 规格卡 M2-N：`ProgressBar.value` 真的参与绘制（API 1.16.0）

> 状态：草稿 → 实验已跑（§1）→ 待实现
> 前置：M2-M（1.15.0，提交 `a92a025`）

## 1. 起点事实（实验 `.csiv/exp_m2n.mjs`、`exp_m2n2.mjs`，已跑）

| # | 事实 | 证据 |
| --- | --- | --- |
| 1 | 盒表 19 个字段里**没有任何比例字段** | `[A] 盒的字段: id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec,tone,en,on` |
| 2 | `value:0` / `value:40` / `value:100` 的盒**逐字节相同** | `[B] value=0 == value=40 ? true` ×3 |
| 3 | 两侧绘制都写死 `0.4` | canvas `w * 0.4`；paint `x + w * 0.4` |
| 4 | 语法闸门已把 `value`/`total` 钳在 `[0,100]` | `value:180` → `rejected=1`，`E1b "\`value\` = 180 越界，应在 [0, 100]"` |
| 5 | **11 屏真语料 0 个 `ProgressBar`/`Slider`** | `corpus.mbt` 无匹配 |

结论：`ProgressBar.value` 是「**收了却没人执行**」的第四例（前三是 `dispatch` 的 `on_tap` 之外的动作、`Button.enabled` 声明、`on_change` 声明）。
它是纯声明值（不是运行态），不需要新 state 段，缺口全在「声明 → 盒表 → 绘制」这条链上，掉在中间。

## 2. 语义契约（本卡拍板）

1. **一个字段**：`Box.prog : Int`，**千分比**，域 `[0, 1000]`。
   - 用千分而不是百分：`value:1, total:3` 要能表达成 `333`，百分只有 `33`，绘制层会再舍入一次，两侧就对不齐。
   - **两侧绘制直接用这个整数**（`w * prog / 1000`），谁都不许自己再算一遍比例——否则「同源」只是巧合。
2. **算法**：`ProgressBar` 才有值。
   - `total = int_field(fields, "total", 100)`（**不写 = 100**，即「value 就是百分比」，符合直觉）
   - `total <= 0` → `prog = 0`（除零保护；`total:0` 表达「没有内容」，画空槽）
   - 否则 `prog = (value * 1000 + total / 2) / total`（四舍五入到千分），再钳 `[0, 1000]`
3. **非 `ProgressBar` 恒 `0`**——与 `on` 恒 `false` 同理：`0` 是「没有进度」的诚实默认。
4. `prog` 放盒 JSON **末尾**（`on` 之后），因为它是最新一族。
5. `prog` **不参与布局**（不改 `w`/`h`），只参与绘制。

## 3. 落点

| 文件 | 改动 |
| --- | --- |
| `probe/lumen-moon/layout.mbt` | `Box` 加 `prog`；`prog_of(node)`；`Box` 构造处折入；`layout_json` 末尾加 `,"prog":N` |
| `assets/render/lumen_canvas.js` | ProgressBar 分支：`prog>0` 才画填充，宽 `w*prog/1000` |
| `tools/paint_layout.py` | 同上（Pillow 侧） |
| `schema/api-contract.json` | `apiVersion 1.16.0`；`renderShape.boxes` 20 字段；`note` 加 `prog`；`dispatchRules`/`inputRules` 各加一条「盒表带 prog」 |
| `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION = "1.16.0"` |

## 4. 非目标（本段不动，明确记下）

- `Slider` 的拖拽（要命中测试支持拖动 + 新动词，属另一段）；本段 `Slider` 的 `prog` 恒 0（它是可交互控件，值走 state 而非声明）。
- `ProgressBar.tone`（`tone_of` 目前只对 Button）——留在「tone 族」一起做。
- 进度条的**文字**（`60%` 这种）：库里不生成文案，文案归页面。

## 5. 准出判据（`docs/准出判据.md` 追加 E71）

- **E71**：`prog` 是 `[0,1000]` 的整数；只对 `ProgressBar` 非零；`total` 缺省 100；`total:0` → 0；`value>total` → 1000；
  且**两侧绘制用同一个整数**（扫描像素比例与盒表 `prog/1000` 的差 ≤ 2%）。

### 5.1 用例（先红）

| # | 断言 | 位置 |
| --- | --- | --- |
| A33 | `value:50,total:100` → 盒里 `"prog":500`；`value:0` → `"prog":0`；`value:100` → `"prog":1000` | `cmd/api/m2n_wbtest.mbt` |
| A34 | `total` 缺省 100（只写 `value:60` → 600）；`total:0` → 0；`value:100,total:40` → 1000（钳位）；`value:1,total:3` → 333（四舍五入） | 同上 |
| A35 | 非 `ProgressBar` 盒恒 `"prog":0`；11 屏真语料 `"prog":0` 计数 == 盒总数（无一例外） | 同上 |
| S28 族 | 单元层：`prog_of` 六种输入（含 `total` 缺失、`total<=0`、钳位、四舍五入、非 ProgressBar、`Slider`） | `probe/lumen-moon/m2n_wbtest.mbt` |

### 5.2 门禁（`tools/check_api.mjs` 第 22 段）

- 22a 控制变量：同一份声明只改 `value`，差异键集合恰好 `{prog}`
- 22b `total` 三态（缺省/0/越界钳位）
- 22c 非 ProgressBar 恒 0（Button/Text/Column 各一）
- 22d 真语料零污染（11 屏 `"prog":0` 计数 == 盒总数）
- 22e 布局不受 `prog` 影响（同一盒的 `x/y/w/h` 在 value 三态下完全相同）
- 22f 版本与字段序（`prog` 在 `on` 之后、是盒的最后一个字段）

### 5.3 像素判据（`tools/gate.py` 第 7 道 `check_paint`）

`enabled_pillow.png` 加一行三个 `ProgressBar`（`prog` 0 / 400 / 1000），断言：
蓝色像素的**最右 x** 分别落在槽宽的 `0%`、`40%±2%`、`100%±1%` 处。

## 6. 实测回填

### 6.1 落地清单

| # | 文件 | 改动 | 结果 |
| --- | --- | --- | --- |
| 1 | `probe/lumen-moon/layout.mbt` | `Box.prog`（末尾）· `prog_of` · 构造处 · `layout_json` 输出 · 两处 rebuild | `moon check` 0 error |
| 2 | `probe/lumen-moon/scroll.mbt` | 两处 rebuild 补 `prog` | 同上 |
| 3 | `assets/render/lumen_canvas.js` | ProgressBar 分支按 `b.prog` 画，`prog=0` 只画槽 | 22g 审计 |
| 4 | `tools/paint_layout.py` | 同上（Pillow 侧） | check_paint 5 项 |
| 5 | `schema/api-contract.json` | 1.16.0 · `note` · `renderShape.boxes` · 两条 rules（dispatch 30 条 / input 7 条） | 22f |
| 6 | `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION = "1.16.0"` | 22f |
| 7 | `probe/lumen-moon/m2n_wbtest.mbt` | S28 / S28b–S28f | 全绿 |
| 8 | `probe/lumen-moon/cmd/api/m2n_wbtest.mbt` | A33 / A34 / A35 | 全绿 |
| 9 | `tools/check_api.mjs` | 第 22 段 22a–22g | 22 段 RESULT OK |
| 10 | `tools/check_paint.py` | 新增 5 项 ProgressBar 像素断言（12 → 17） | 红 0 |
| 11 | `tools/check_tests.py` | 基线 161 / 64 | 一致 |

### 6.2 用例与门禁

- `moon test` **161/161**（152 → 161：S28 族 6 + A33–A35 3）
- `cmd/api` **64/64**（61 → 64）
- `check_api` **22 段 RESULT OK**（21 → 22）
- `check_paint` **17 项红 0**（12 → 17）
- 11 屏 **96 盒 0 拒绝**，96 盒 `prog` 全 0
- `gate.py` **8 道全绿**

### 6.3 变异（`python .csiv/mut_m2n.py <1..8>`）

| 变异 | 结果 | 谁抓的（红行） |
| --- | --- | --- |
| MUT-1 用百分而非千分 | CAUGHT | 22a `[["prog"],20,80]` |
| MUT-2 `total` 缺省当 0 | CAUGHT | 22b `[0,0,1000]` |
| MUT-3 去掉钳位 | CAUGHT | 22b `[600,0,2500]` |
| MUT-4 非 ProgressBar 返回自己的 value | CAUGHT | 22c `[0,0,0,50]`（Slider 拿到 50） |
| MUT-5 盒 JSON 不输出 prog | CAUGHT | 22a `[[],null,null]` |
| MUT-6 构造处恒 0 | CAUGHT | 22a `[[],0,0]` |
| MUT-7 canvas 写死 0.4 | CAUGHT | 22g 打印 ProgressBar 分支体 |
| MUT-8 Pillow 写死 0.4 | CAUGHT | check_paint「100% 右端是主色」 |

**8/8 CAUGHT，每条都有明确红行。** 但 MUT-7 第一次批量跑给的是**假 CAUGHT**
（读到 MUT-6 残留产物），单独跑 MISS——脚本已修为「每条变异前重建产物」（E74）。

### 6.4 四件记账事（已登记并关闭）

1. **major GATE**：跨变异产物污染 → 假 CAUGHT。→ 每条前重建；**E74**。
2. **major GATE**：canvas 侧写死时 8 道门禁全绿。→ 补 22g（弱判据，明确标注）。
3. **minor VERIFY**：A33–A35 用盒尾切片数 prog，被 root 干扰。→ 改 `box_field` 按 id。
4. **major RETRO**：`p` 被当「首轮走红率」用了多轮，实为「通过率」。→ **E73**，历史不回填。

### 6.5 度量

`p=1.0`（225/225，口径本轮纠正）· `c=1.0`（9/9）· `d=4.91`（72 条，沿用）·
`e=0.0`（66/73 可判 = 82.2%）· `τ=0.0168`（31 样本）→ **`H=0.3626 healthy`**，
`loopValue 0.6154`（65 闭 / 40 沉淀）。**H 与历史不可比**（p 口径断层）。

### 6.6 与规格的三处偏差

1. **§5.3 像素判据只做了 Pillow 侧**。Pillow 侧 5 项已落到 `check_paint`；
   canvas 侧没有像素判据，只用 22g 源码审计兜。要补需在 headless Chrome 里读 canvas 像素回传，
   成本属「两侧渲染一致性」那件事。
2. **`Slider` 保持 0 的理由要写明**：它可交互，值归 state 不归声明。已写进 `prog_of` 注释与 E72。
3. **不可达分支被删**：规格 §2 写「再钳 `[0,1000]`」，实现后发现下界永不触发——
   `value`/`total` 都是 `[0,100]` 由 E1b 保证。删掉以满足「不留死代码」。
