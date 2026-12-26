# -*- coding: utf-8 -*-
"""§13K 追加（修误判）+ 规格卡 §6 回填。"""
import io

# ---- §13K ----
P = r"D:\forMoonbit365\LumenUI\设计概要.md"
s = io.open(P, encoding="utf-8").read()
BLOCK = """
### 13K M2-N 已落地：`ProgressBar.value` 从「收了没人读」到「盒表里有千分比」

实验先钉死了三件事（`.csiv/exp_m2n.mjs`、`exp_m2n2.mjs`）：

| 事实 | 证据 |
| --- | --- |
| 盒表 19 个字段里没有任何比例字段 | `[A] 盒的字段: …tone,en,on` |
| `value:0` / `40` / `100` 的盒**逐字节相同** | `[B] value=0 == value=40 ? true` ×3 |
| 两侧绘制都写死 `0.4` | canvas `w * 0.4`；paint `x + w * 0.4` |

这是「收了却没人执行」的**第四例**（前三是 `on_tap` 之外的动作、`Button.enabled` 声明、`on_change` 声明）。
与前三例不同：它**不需要新的状态段**——`value` 是声明值不是运行态，
缺口全在「声明 → 盒表 → 绘制」这条链上，掉在中间那段。

**落点**：`Box.prog : Int`（千分比 0..1000，接在 `on` 之后）· `prog_of`（`layout.mbt`）·
`layout_json` 末尾输出 · canvas 与 Pillow 两侧都只做 `w*prog/1000` · API 1.16.0。

四个决定值得单独记：

1. **千分比，不是百分**。`value:1, total:3` 要能表达成 `333`；只给百分（`33`）时绘制层还得
   再乘再除，两侧各自舍入就必然对不齐——「盒表与像素同源」会退化成巧合。
2. **`total` 不写按 100**。最直觉的写法（只写 `value: 60`）必须就是 60%。
   若按 0 处理，最直觉的写法反而画空槽——这是变异 MUT-2 专门钉的那条。
3. **`prog` 不进状态串**。它是常量不是状态。塞进去等于让宿主每次点击回填一个从不变化的值。
4. **`Slider` 恒 0**。滑块可交互，值归 state 不归声明；现在给它算出 prog，
   等于宣布「声明值就是滑块的真相」——那是拖动段才敢说的话。

**判据（E72）与它的两支**：`prog` 是唯一真相、两侧只许用这个整数；
不可达分支不留（`if raw < 0` 删掉，因为闸门 E1b 已保证 `value>=0`，`raw` 不可能为负）。
删掉后变更覆盖率才到 9/9 = 1.0——**为拿覆盖率而留死代码，是把指标当目标**。

**本段三个坑，一个比一个值钱**：

- **假 CAUGHT**（major）：变异脚本只在文件是 `.mbt` 时才重建产物。MUT-7（canvas 写死 0.4）
  批量跑 CAUGHT、单独跑 MISS——那个 CAUGHT 是 MUT-6 残留产物的红。这是最危险的一类假绿：
  它让「判据覆盖了 canvas」凭空成立。处置：每条变异前强制重建（**E74**）。
- **canvas 侧根本没判据**（major）：`check_paint` 只验 Pillow 侧像素。canvas 侧把比例写死时
  `live.html` 肉眼看仍然「对」，8 道门禁全绿。处置：补 22g 源码审计，并**明确标注它是弱判据**——
  改个变量名就能骗过去，但它是目前唯一能区分「读 prog」与「写死」的判据。
  像素级的 canvas 断言仍缺，留给「两侧渲染一致性」那件事一起做。
- **`p` 口径错了很多轮**（major RETRO）：`p` 是「通过率」，不是「首轮走红率」，方向相反，
  历史 H 因此系统性低估约 0.075。本段起改对（`p=1.0`），历史**不回填**并在 §10 标断层（**E73**）。

**怎么读本段的数**：`H=0.3626` 与历史不可比（p 口径变了）。同一口径内它说明
「能测的都满了」——但 `c=1.0` 只建立在 9 行上、`e=0` 的原因是「还没上线」。
先红纪律上本段并不好：新增 16 条判据里只有 3 条先红，其余 13 条是实现完才写的。
"""
if "### 13K M2-N 已落地" not in s:
    io.open(P, "w", encoding="utf-8", newline="\n").write(s.rstrip() + "\n" + BLOCK)
    print("§13K 已追加")
else:
    print("§13K 已存在")

# ---- 规格卡 §6 ----
Q = r"D:\forMoonbit365\LumenUI\docs\规格卡-M2-N-progressbar-value.md"
t = io.open(Q, encoding="utf-8").read()
BLOCK2 = """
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
"""
if "## 6. 实测回填" not in t:
    io.open(Q, "w", encoding="utf-8", newline="\n").write(t.rstrip() + "\n" + BLOCK2)
    print("规格卡 §6 已回填")
else:
    print("规格卡 §6 已存在")
