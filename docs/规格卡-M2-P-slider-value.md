# 规格卡 M2-P：`Slider.value` 真参与绘制（API 1.18.0）

## 1. 目标与非目标

**目标**：`Slider` 的 `value`/`min`/`max` 从「收了没人读」变成「盒里有位置、两侧按位置画」。
作用组件：`Slider` 一个。

**非目标**：拖动（要新动词 + 拖动中的连续 hit-test + 节流）· `Slider` 的 `step` 吸附 ·
`Slider.tone`（schema 里没有这个字段）· `Tabs.active` · `Button.loading`。

## 2. 起点事实（实验 `.csiv/exp_m2p.mjs`、`exp_m2p_state.mjs`）

| 事实 | 证据 |
| --- | --- |
| 盒的 20 个字段里没有任何 Slider 位置 | `[A] 有没有位置/比例字段: prog`（而 `prog` 对 Slider 恒 0） |
| `value:0` / `50` / `100` 的盒**逐字节相同** | `[B] value=0 == value=50 ? true` |
| `min`/`max` 写了也毫无影响 | `[C] min:0 max:1000 value:500 盒 == value:50 盒 ? true` |
| 两侧都画在正中间 | canvas `x + w / 2`；paint `x + w / 2` |
| 语料里 Slider **0 个** | `[H] "Slider" 盒: 0` |
| **`lumen_render` 是无状态入口**（只有一个参数） | `pub fn lumen_render(source : String)`；带状态的是 `lumen_dispatch` |
| `with_values` 只喂 `TextField` | `if n.kind == "TextField"` |

这是「收了却没人执行」的**第六例**，也是 M2-N 亲手留下的：M2-N 定「非 ProgressBar 恒 0，
含 Slider——它可交互，值归 state 不归声明」。理由本身没错，但它掩盖了一个事实：
**连初始值都没画**。用户写 `value: 80`，滑块仍然停在正中间。

## 3. 口径（拍板）

1. **`Box.frac : Int`，千分比 `[0,1000]`，追加在盒 JSON 末尾（`prog` 之后）。**
   公式：`frac = (v - min) * 1000 / (max - min)`，四舍五入（half-up），钳 `[0,1000]`；
   `max <= min` → 0（除零保护）；缺省 `min=0`、`max=100`、`value=0`。
   **实现取「两端先钳死、再对正数做 half-up」，而不是「算完再钳」**——两者结果相同，
   但先钳死之后除法只处理正数，既绕开负数除法的取整方向问题，又让「结果必在 (0,1000) 内」
   成为可读的不变量（不再多写一层钳位，不留死代码）。见 §6.6 偏差 1。
2. **`value` 取「注入后的节点字段」**，即 `with_values` 已经写进 `node.fields` 的那个值——
   首帧是声明值，`dispatch` 路径上是 state 里 `value` 段的值。**这不是新机制**：
   M2-C 就是这么给 TextField 做的（值在布局前注入，因为它参与测量）。本段只是把注入面
   从 `TextField` 扩到 `Slider`。
3. **`frac` 与 `prog` 是两个字段，不合并。** 归约规则不同（`total` vs `min/max`），
   注入面也不同（ProgressBar 不吃 state、Slider 吃）。合并会让「谁决定这个数」变模糊，
   而 E72 立的正是「`prog` 只来自声明」。
4. **`frac` 不进状态串、不影响布局。** 它是布局产物的一格，不是状态本身。
5. **本段不动 `init_state`**：Slider 的声明值**不折进 `value` 段**。理由是零契约破坏——
   `with_values(… , [])` 时空表回落声明值，首帧行为已经正确；把声明折进 state 会让每个
   带 Slider 的屏多一段、状态串 v6 的读者全要改。**折出留给拖动段**（那时才真需要「宿主知道起点」）。

## 4. 判据（准出）

- **E77**：同一份 `Slider` 声明只改 `value`，盒的差异键恰好 `{frac}`；且几何逐字节相同。
- **E78**：`frac` 与 `prog` **互不污染**——Slider 的 `prog` 恒 0、ProgressBar 的 `frac` 恒 0，
  两者由同一个 `value` 字段喂但归约规则不同，任何一方串味都要红。
- **E79**（本段实测新增）：跨语言像素宽度**必须用整数算术**，不得依赖任一侧的 `round()`。
  Python 的 `round()` 是银行家舍入、JS 的 `Math.round` 是 `.5` 进位，`20.5` 这类值上差 1 像素。
  见 §6.4 第二件事。

## 5. 未做（明确留在门外）

拖动（`drag` 动词、拖动期间的连续 dispatch、`step` 吸附）· `Slider` 的键盘步进 ·
`init_state` 里折出 Slider 初值（拖动段一起做）· 音轨/刻度等视觉增强。

## 6. 实测回填

### 6.1 十五种写法的实测 `frac`（`.csiv/exp_m2p_frac.mjs`）

```
   frac 声明
      0 不写（缺省 value=0=min）
      0 value: 0
    500 value: 50
   1000 value: 100
    500 min: 0, max: 1000, value: 500
      0 min: 0, max: 1000, value: 0
   1000 min: 0, max: 1000, value: 1000
      0 min: 100, max: 100, value: 50      ← 退化区间（max==min）
      0 min: 200, max: 50, value: 100      ← 退化区间（max<min）
      0 min: 20, max: 80, value: 20        ← 左端是 value==min，不是 value==0
   1000 min: 20, max: 80, value: 80
    500 min: 20, max: 80, value: 50
    333 min: 0, max: 3, value: 1          ← 333.33 → 333
    667 min: 0, max: 3, value: 2          ← 666.67 → 667
    429 min: 0, max: 7, value: 3          ← 428.57 → 429
```

其余四条同源事实：
- **几何不受影响**：`value:0` 与 `value:100` 的盒都是 `[x,y,w,h] = [16,16,328,32]`。
- **与 `prog` 互不污染**（E78）：同屏 `ProgressBar{value:40}` + `Slider{value:90}` →
  `p.prog=400 p.frac=0 s.prog=0 s.frac=900`。
- **state 推得动**（`with_values` 扩面的直接证据）：声明 `value:10` 首帧 `frac=100`；
  `dispatch(·, "value=s:70")` 后 `frac=700`。
- **真语料零污染**：11 屏 96 盒 `frac` 全 0（语料零 Slider），盒尾键序
  `["en","on","prog","frac"]`。

### 6.2 门禁与用例

| 层 | 内容 |
| --- | --- |
| 单测 | `m2p_wbtest.mbt` A40（三态）/A41（边界）/A42（非 Slider 恒 0 + 语料零污染）/A43（与 prog 隔离）。**先红 4 条且 4 条全真**，红行：`"" != "0"`、`"" != "500"`、`0 != 4`、`"" != "900"` |
| 跨边界 | `check_api` 第 24 段 24a–24j：控制变量（差异键 `{frac}`）· 三态与缺省 · min/max 真参与 · 退化区间 · **缺省对齐 schema `default`**（E75 第二载体）· 字段序与版本 · 与 prog 互不污染 · half-up 舍入 · state 推动 · canvas 读 `b.frac` |
| 像素 | `check_paint` 25 → 35 项：Slider 三态 8 项（含「value:0 中点必须是空槽」这条专打「写死中点」的继承缺陷）+ 奇数宽度跨语言舍入 2 项 |
| 基线 | `check_tests` 169 / `cmd/api` 72 |
| 全链路 | 11 屏 96 盒 0 拒绝；`pages=3 errors=0`；`gate.py` 8 道全绿 |

### 6.3 变异检验（`.csiv/mut_m2p.py`，11 条全 CAUGHT）

| # | 变异 | 抓住它的判据 |
| --- | --- | --- |
| 1 | `frac` 恒 0 | A40/A41（红 3） |
| 2 | 把 `value` 当千分比用（不看 min/max） | A41/24c（红 3） |
| 3 | 去掉 half-up 的「+半个分母」 | 24h（红 1） |
| 4 | `max` 缺省写成 1000 | A40/24e（红 2） |
| 5 | 分子不减 `min`（不做偏移） | A41/24c（红 1） |
| 6 | 退化区间不判（除零） | A41 panic（红 1） |
| 7 | 去掉 kind 判断（所有组件都算 frac） | 24g 同屏隔离（红 2） |
| 8 | Pillow 侧拇指写死中点 | `check_paint` Slider 8 项（红 1） |
| 9 | canvas 侧拇指写死中点 | 24j（红 1） |
| 10 | `with_values` 不扩 Slider | 24i（红 1） |
| 11 | Pillow 侧换回 `round()`（银行家舍入） | `check_paint` 奇数宽度 2 项（红 1） |

首跑 10 条得 **8 CAUGHT / 2 MISS**，两条 MISS **都是变异脚本自己的错**（见 6.4 第一件事），
修完 11/11。

### 6.4 四件事（都已登记并关闭）

1. **major / test：变异脚本自身两处缺陷。**
   MUT-5 的变异体把 `if v <= lo` 改成 `if v <= 0`，却没改 `(v - lo)` 的偏移——`v=20` 仍走
   `(20-20)`，行为与正确实现完全相同，于是「MISS」只能说明**没变异**；改成分子真的不减 `lo`
   才 CAUGHT。MUT-10 把 `with_values` 变异挂到 `moon` 通道，而钉 state 推动 `frac` 的判据在
   `check_api` 的 24i（A43 测的是隔离，不含 state 注入），绑错通道等于没做变异。
   **教训：变异体的定义是「一个语义上不同的实现」，不是「一处文本改动」；每条变异必须绑定
   唯一能看见它的那道门。**

2. **major / defect：Pillow 侧 `round()` 的银行家舍入与 canvas 的 `Math.round` 分叉。**
   `paint_layout.py` 原来写 `pw = round(w * prog / 1000)`。Python 的 `round` 是「五取偶」，
   JS 的 `Math.round` 是「.5 进位」：Pillow 侧 `w` 已乘 `SCALE=2`（逻辑 41 → 82 像素），
   `82*250/1000 = 20.5` → Python 给 20、JS 给 21，差 1 像素。
   语料与既有断言里宽度全是偶数、比例多是整除值，`20.5` 从未出现，所以 `check_paint` 25 项
   一直绿。**这是「两侧同源」这个总承诺上的真实裂缝**（E72 管住了「读哪个字段」，没管住
   「怎么舍入」）。处置：改整数 half-up `(w*prog+500)//1000`；造 `Column{width:41}` +
   `ProgressBar{value:25}`（prog=250 → 20.5）的分歧点用例，断言用户坐标 10.5（像素 53）是
   主色；MUT-11 把 `round()` 换回来立刻红。

3. **minor / gate：`check_api` 24j 被自己的注释骗成 FAIL（假阳）。**
   24j 断言 canvas 的 Slider 分支「含 `b.frac`、不含 `x + w / 2`」，而我在分支里写的注释正是
   「原来这里把拇指写死在 `x + w / 2`」——判据把注释当代码匹配。方向保守（多报红不漏），
   但浪费一次手动复核。处置：判前先剥 `//` 注释，并把首次 FAIL 原文留在注释里。

4. **minor / retro：`check_api` 把 API 版本硬写在断言里。**
   本段 bump 到 1.18.0 后 21f/22f 双红，红的只有版本那一项。这是每个里程碑都要手改 N 处的
   老债。处置：21f 改成读 `schema/api-contract.json` 的 `apiVersion` 再比（不再硬写），
   硬写守卫集中在最新一段 24f（同时比对写死的 `1.18.0` 与契约值）。

**另有一件复证（不新登，M2-O 已记）**：`gen_schema.py` 再跑一次 `changed: false`——
schema 的 `default` 依旧不进生成代码。本段给 Slider 的 `min/max/value` 补了 `default`
0/100/0，它们的约束力**仍然只来自新增门禁 24e**（E75 的第二个载体）。E75 的家族性缺口
（所有 `*_field(key, 缺省)` 的硬编码缺省 vs schema `default` 无自动一致性检查）只被收窄了两格
（`tone`、`Slider` 三条），没有收。

### 6.5 度量（`.csiv/obs_m2p.json` → `metrics.json` history 11）

| 指标 | 值 | 说明 |
| --- | --- | --- |
| p | 1.0 | 241/241（169 + 72） |
| c | 1.0 | 10/10 可测新增行；414 新增行里 404 行落在采不到的位置（门禁脚本、契约 JSON、测试文件本身） |
| d | 4.91 | 台账条目缺 `at` 时间戳，从 09:35 那次继承（carried） |
| e | 0.0 | 80 条里 67 条标了发现阶段 → 83.75%，post-release 0 |
| τ | 0.0147 h | 36 样本 |
| **H** | **0.3626** | `healthy`（与 M2-N、M2-O 同值；p/c/e 满格，d 是唯一扣分项） |

`loopValue` = 0.6575（73 闭 / 48 沉淀）。

### 6.6 与设计的四处偏差

1. **钳位改为「两端先钳死」**（§3 第 1 条已同步改）。设计写「算完再钳」，实现改成先判
   `v <= lo` / `v >= hi` 早返回：结果相同，但除法只处理正数，绕开负数取整方向问题，
   且「钳过之后必在 (0,1000)」成为不变量，不必再写第二层钳位（不留死代码）。
2. **缺省 `frac=0` 而不是 `500`。** 设计里没写缺省像素口径——按 M2-O 的规矩「缺省必须等于
   改动前像素」，Slider 本该缺省落在中点（原来写死 `x + w/2`）。**但那条规矩的前提是
   「改动前那个像素有意义」**；一个没写 `value` 的滑块没有位置可言，落在左端（`value==min`）
   才是它的语义。语料零 Slider（24g 实测 96 盒全 0），所以这个选择不动任何已有屏幕的像素。
3. **`with_values` 扩面是本段做的**，设计里把它写在「`frac` 取注入后的字段」这条口径里、
   没有单独列为改动。实际动作是 `input.mbt` 的判断从 `n.kind == "TextField"` 扩到
   `|| n.kind == "Slider"`（4 行）。不扩也能过 A40–A43，但 **24i 会红**——那条判据就是
   为「拖动段不用再改布局」立的。
4. **`check_paint` 从 25 项跳到 35 项**（设计只预计 8 项 Slider 像素）。多出来的 2 项是
   6.4 第二件事（跨语言舍入）逼出来的：要钉住 half-up，必须造一个「奇数宽度 + 恰好 .5」的
   分歧点盒，而那件事在设计的判据清单里根本不存在——它是变异/实测过程中才发现的。

