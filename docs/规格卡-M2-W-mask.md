# 规格卡 M2-W：`Dialog.mask` 从「闸门认」到「真画一层」（API 1.25.0）

> 状态：规格已定，实现与回填见 §6。
> 方法论：CSIV `controlled-sdd-tdd-cybernetics-engineering`。

## §1 目标与非目标

**目标**：把一个**闸门已经完备、链路一个字都没有**的字段接到像素上。

`Dialog.mask` 现状（`exp_m2w.cjs` / `exp_m2w2.cjs`，API 1.24.0 实测）：

| 层 | `mask: true` 的表现 |
| --- | --- |
| schema | 已定义 `KBool`，非 `Dialog` 写它 → `E1a:Text 无字段 mask` |
| 校验 | `mask: 1` → `E1b:mask 需要 true/false` |
| 盒表 | **27 个字段，没有 `mask`**；`mask:true` 与 `mask:false` 的盒表 `JSON.stringify` 逐字节相同 |
| 绘制（canvas） | `lumen_canvas.js` 里 `mask` 出现 **0** 次 |
| 绘制（Pillow） | `paint_layout.py` 里同样没有 |

也就是说：**用户写了 `mask: true`，闸门放行，盒里没有，屏上没有任何变化，也不报错**。
这是「闸门认、链路不认」的第九例，也是唯一一例「闸门侧完全不用改」的——
价值全在链路。

**非目标**：

- 不做 `Dialog.closable`（右上角 `×`）——同一个 kind 的另一个字段，但它是「局部装饰」，
  与遮罩的「整屏重绘顺序」是两个问题，留给下一段；
- 不做遮罩点击关闭（`on_close` 的执行）——那是事件层，与「画不画」无关；
- 不做多层遮罩叠加（见 §3.4 明文限制）；
- 不改 `enter` / `ZoomIn` 入场动画（schema 认、无动画系统，不在本段）。

## §2 起点事实（实测）

1. `exp_m2w.cjs`（1.24.0）：`Dialog` 的五种写法 `不写 / mask: true / mask: false /
   closable: true / closable: false`，`rejected` **全 0**，`boxes` 全 3，
   Dialog 盒的字段键数**全 27**，`JSON.stringify(d)` 里既无 `mask` 也无 `closable`。
2. `mask:true` 的盒表 `===` `mask:false` 的盒表（字符串相等）；`不写` 也 `===`
   `mask:false`。**盒表是唯一真相，它相同 → 屏上必然相同**。
3. 语料 `05_dialog`（8 盒）：`Stack root → Column bg + ListTile row1 + ListTile row2 +
   Dialog confirm + Row acts + Button cancel + Button ok`。
   **`confirm` 之后到屏尾的全部是它的后代**——这是先序发盒的必然结果，不是巧合。
4. 语料里 `Dialog` 只有一行（`corpus.mbt:56`），写了 `mask: true`。
   **所以本段一旦接通，`05_dialog` 的验收图会真的变**（背景变暗），
   这是一条「改动可见」的自证，不需要另造语料。
5. 闸门边界已实测完备：`Text`/`Button`/`Card` 写 `mask` → `E1a 无字段`；
   `mask: 1` / `mask: yes` → `E1b 需要 true/false`。本段**不动 check.mbt 一行**。

## §3 口径（拍板）

### 3.1 字段：`mask`，接在 `frac` 之后（第 28 字段）

```
mask : Bool      // 只有 Dialog 有值，其余 kind 恒 false
```

**为什么 `false` 就够了、不需要哨兵**：E89 要求「哨兵必须落在合法域之外」，
那是针对 `radius:-1`（0 是合法圆角）、`wt:0`（400 是合法字重）这类**值域含缺省语义**的字段。
`mask` 的语义是「要不要盖一层」——`false` 本身就是正确答案，
「没写」与「写 false」在语义上**必须**等价（否则页面要写 `mask: false` 才能拿到没有遮罩的对话框，
而缺省就带遮罩是反直觉的）。所以这里 `false` 既是哨兵也是合法值，二者不冲突。

### 3.2 遮罩参数：两侧同值，且只有一个来源

```
色  (17, 24, 39)        // = canvas INK '#111827'
不透明度 0.45
```

- canvas：`ctx.fillStyle = 'rgba(17,24,39,0.45)'` + `fillRect(0,0,W*S,H*S)`
- Pillow：`Image.blend(img, Image.new('RGB', size, (17,24,39)), 0.45)`

**0.45 的选取不是审美**：背景 `#f8fafc`(248,250,252) 被 blend 后
→ `0.55*248 + 0.45*17 = 144.1`，**与 248 相差 104**，
远大于 `check_paint` 的 `NEAR_TOL = 26`，所以像素判据可以**精确比较**而不是 near 比较
（E86 之后对灰度相邻色的教训：MUTED 与 WHITE 只差 26，near 判会假绿）。

### 3.3 绘制顺序：按 parent 链可达性分两趟，**不许依赖盒表顺序**

```
第一趟：画「不在任何遮罩子树里、且自身不是遮罩」的盒
       ↓
铺遮罩：每个 mask=true 的 Dialog 各盖一次整屏（同屏只有一个时就是一次）
       ↓
第二趟：画「遮罩 Dialog 自身 + 它的全部后代」
```

`underMask(b)` 沿 `b.parent` 往上走到根（`IDX` 索引查，盒表先序所以父必在前）。

**为什么不能只靠「在 `case 'Dialog'` 里先铺一层」**：那依赖「Dialog 之后没有非后代盒」
这个盒序事实。盒序是布局核的实现细节，**契约里没有这条**。一旦有人把 Dialog 放在
父节点的非末位子，遮罩就会漏盖后面的兄弟，而且**测试不会红**（`05_dialog` 恰好是末位）。
这正是 **E93**（本段新立）要拦的：*整屏级绘制效果必须由盒字段 + parent 链决定，
不许把「盒表先序」当成隐式契约*。

### 3.4 限制（明文写进契约）

- **同一屏只支持一个遮罩 Dialog**。多个 `mask: true` 时按「各盖一次」处理但**不叠 alpha**
  （否则 0.45 叠成 0.70，同样的源码在两个后端因浮点顺序出现不同像素）。
  多层遮罩要真做，得先定义叠加规则与合成顺序，本段不做。
- 遮罩**不参与命中测试**：点遮罩区等于点它下面的东西（本段无「点外部关闭」，
  见 §1 非目标）。命中层一行不改。

### 3.5 `mask` 不改几何

`x/y/w/h` 与不写 `mask` 时**逐盒相同**。理由同 E86：遮罩是绘制层的事，
布局核只把声明搬到盒里。**布局核不读 `mask` 做任何计算**。

## §4 判据

| 编号 | 判据 | 检验点 |
| --- | --- | --- |
| E93 | 整屏级绘制效果必须由盒字段 + parent 链可达性决定，不许把「盒表先序」当隐式契约 | 变异 MUT「改用盒序相邻判断」必须红 |
| A114 | `Dialog mask:true` → 盒 `mask == true` | wbtest |
| A115 | 不写 / `mask:false` → 盒 `mask == false` | wbtest |
| A116 | `mask:true` 与不写，Dialog 盒的 `x/y/w/h` 全等 | wbtest |
| A117 | 非 Dialog 的 `mask` 已被闸门拒（E1a），本段不改闸门 | wbtest（回归钉） |
| A118 | 全屏盒表里，非 Dialog 的 `mask` 恒 false | wbtest（扫语料 11 屏） |
| 31a–31f | check_api 第 31 段：`mask` 出现在盒模板 28 字段；`mask:true` 真的进盒；`mask:false` 不进；非 Dialog 被拒；`mask:1` 被拒；`05_dialog` 的 confirm 盒 `mask===true` | check_api |
| P48–P50 | check_paint 新增：`05_dialog` 在「Dialog 外、遮罩内」的点，mask 版比非 mask 版暗 ≥ 60；Dialog 内部底色不受影响（仍是白）；不写 mask 的屏与旧图逐像素相同 | check_paint |

## §5 为什么这一段值得做

1. 它是**第一个整屏级绘制效果**。此前所有字段都是「一个盒画自己」，
   `mask` 要求「一个盒改变别的盒的呈现」——绘制层的顺序问题第一次进入契约。
2. 它是 **Pillow 侧第一条遮罩像素判据**，补的是「canvas 侧从 M2-H 起没有像素判据」的长期债的一半：
   遮罩下背景变暗是**能用像素精确判定**的（差 104，非 near）。
3. 闸门零改动 → 变更面完全在链路 → 是检验「闸门完备 ≠ 功能可用」这条元判据的干净样本。

## §6 实现与回填（实施后填）

### 6.1 改动面（6 个文件 + 5 个门禁文件）

| 文件 | 改动 |
| --- | --- |
| `probe/lumen-moon/layout.mbt` | `Box.mask : Bool`（第 28 字段）+ `fn mask_of(node)`（kind 守卫 + `bool_field` 兜底）+ `emit` 一处 + `layout_json` 一处 + 3 处盒复制点 |
| `probe/lumen-moon/scroll.mbt` | 2 处盒复制点加 `mask: b.mask` |
| `probe/lumen-moon/m2w_wbtest.mbt` | **新** A114–A119（6 条） |
| `probe/lumen-moon/cmd/api/m2w_wbtest.mbt` | **新** A120–A124 + helper `m2w_field_count` |
| `assets/render/lumen_canvas.js` | `MASK_FILL` 常量 + `maskSplit`（两趟分组）+ `figure` 分趟 + 导出 `maskSplit` |
| `tools/paint_layout.py` | `MASK_INK`/`MASK_ALPHA` + `mask_split` + `paint_box`（抽函数）+ `render` 分趟 |
| `schema/api-contract.json` | `apiVersion 1.25.0`、盒模板 28 字段、`dispatchRules` 40 条（第 40 条） |
| `tools/check_api.mjs` | `ctrFields`/`shapeOk`/`fieldBefore` 三个契约驱动助手；22f/24f/29i/30h 四处分改为读契约；第 31 段 31a–31j |
| `tools/check_paint.py` | `mask_paint` 取盒+作画 + P48–P51 四条像素判据（47→51 项） |
| `tools/check_tests.py` | 下限 231→**240** |

盒字段数 **27 → 28**，`dispatchRules` **39 → 40**，版本 **1.24.0 → 1.25.0**（`API_VERSION` 与契约同改，仍是唯一一个可写来源）。

### 6.2 先红（实际记录）

- **编译期**：`moon test` 报 `[4091]` ×6（`Box` 没有 `mask` 字段）。
- **语义红**：`exp_m2w.cjs`（1.24.0 产物）实测五种写法 `rejected` 全 0、Dialog 盒 27 键、
  `mask:true` 与 `mask:false` 的盒表 `JSON.stringify` **逐字节相同** —— 这就是 A114 会红的原因，
  也是「盒表是唯一真相 ⇒ 屏上必然相同」的证明。

### 6.3 加字段撞出来的 5 条老用例（全部是写法问题）

| 用例 | 原写法 | 改法 |
| --- | --- | --- |
| `m2k A23` | `contains("\"tone\":\"\",\"en\":true,\"on\":true,\"prog\":0,\"frac\":0}")` | `box_field(out,"cb","on") == "true"` |
| `m2k A24` | 同上（`on:false`） | `box_field(out,"c","on")` / `box_field(out,"s","on")` |
| `m2l A25` | 同上两向 | `box_field(out,"cb","on")` |
| `m2p A42` | `count_of(g,"\"frac\":0}") == 4` | `m2w_field_count(g,"frac","0") == 4` |
| `m2p A43` | `count_of(b,"\"frac\":900}") == 1` | `m2w_field_count(b,"frac","900") == 1` |

`m2w_field_count` 认「值后面必须是 `,` 或 `}`」，比尾部拼接更严：
`"frac":9000` 不会被 `"frac":900` 命中。

`check_api` 的四处分（22f / 24f / 29i / 30h）同型：硬写 `n === 27`、正则要求 `frac` 收尾。
改成契约驱动：

```js
const ctrFields = 契约里 array<{...}> 的名字序列;
shapeOk(doc)      = 每个盒的 Object.keys 与 ctrFields 逐项相等（含顺序）
fieldBefore(a, b) = ctrFields 里 a 的下标 < b 的下标
```

**从此加字段只改契约一处，四处判据自动跟随**（E82 的思路从「版本号」推广到「字段表」）。

### 6.4 判据与门禁

| 层 | 条目 | 结果 |
| --- | --- | --- |
| `m2w_wbtest.mbt`（lib） | A114 mask true 进盒 / A115 缺省与 false / A116 不改几何 / A117 非 Dialog 拒 E1a / A118 语料非 Dialog 恒 false / A119 语料 confirm 带遮罩 | 6/6 绿 |
| `cmd/api/m2w_wbtest.mbt` | A120 穿过边界 / A121 dispatch 不改遮罩 / A122 闸门边界不动 / **A123 kind 守卫（绕过闸门）** / **A124 非法值折回** | 5/5 绿 |
| `check_api` 第 31 段 | 31a–31j（含 31g 源码审计、**31i 分趟行为断言**、31j 无遮罩返回 null） | 10/10 绿，全段 **188 项 RESULT OK** |
| `check_paint` | P48 遮罩盖住背景 / P49 没溢进 Dialog / P50 对照组底色 / **P51 depth=2 后代浮在遮罩上** | **51 项红 0** |
| `moon test` | 242/242（默认包集）+ 75/75（`cmd/api`） | 全绿 |
| `gate.py` | 8 道 | **全绿** |

### 6.5 变异（`mut_m2w.py`，10 条）

首轮 **7 CAUGHT / 3 MISS**：

| 变异 | 首轮 | 处置 |
| --- | --- | --- |
| MUT-2 `mask_of` 删 kind 守卫 | MISS | 补 A123/A124：直接构造 `Node` 绕过 `check_file` |
| MUT-5 `under()` 只判直接父 | MISS | 导出 `maskSplit`，31i 用 depth=2 后代断分组 |
| MUT-10 `maskSplit` 只看自己 | MISS | 同上 |

修后 **10/10 CAUGHT**。另记一次自我纠错：MUT-5 的第一版变异体把
`p = a.parent` 换成 `ids.has(a.parent)`——那实际上是「走两步」，语义没变（E90：
变异必须先证明行为真的变了），改成整段替换为 `ids.has(b.parent || "")` 才红。

**判据区分力的独立证明**（`exp_m2w_mask_reverse.py`，不写仓库）：

| | 外点（Dialog 外） | 内点（Dialog 内） | P48 | P49 |
| --- | --- | --- | --- | --- |
| 不遮罩（基准） | (248,250,252) | (255,255,255) | — | — |
| 正确实现 | (144,148,156) | (255,255,255) | 绿 | 绿 |
| 反例A 就地只盖自己 | (248,250,252) | (255,255,255) | **红** | 绿 |
| 反例B 遮罩铺在最后 | (17,24,39) | (17,24,39) | 绿 | **红** |

### 6.6 度量与审计

- 覆盖率 merged **1268/1400 = 0.9057**（M2-V：1262/1395 = 0.9047）。
- 变更覆盖率 **c = 1.0（5/5 可测新增行）**；44 新增行里 39 行落在采不到的位置
  （结构体字面量、用例文件、注释）。
- 审计复测（`.csiv/audit_m2w.json`，1.25.0，75 行）：
  **BLIND 15 → 14**（`Dialog.mask` 转 VISION）、**VISION 50 → 51**、SKIP 10 不变。
  **覆盖率上升而 BLIND 不增** —— E92 的机器判据成立。
- 度量（`.csiv/metrics.json`，history 第 20 条）：
  p=1.0 / c=1.0 / d=4.91（carried）/ e=0.0135（carried，可判 75/94 = 79.8% < 80%，只作参考）/
  τ=0.2848（样本 47）/ **H=0.3434 healthy** / loopValue 0.7191（89 闭 / 64 有沉淀物）。
- 台账 **94 条 / 89 闭**；本段登记 3 条（全 minor）并全部关闭。

### 6.7 仍存的长债（如实）

- **canvas 侧仍没有像素判据**。本段给 Pillow 侧加了 4 条，canvas 侧靠
  31g（源码审计）+ 31i（`maskSplit` 行为）+ `live.html` 人眼。
  这是从 M2-H 起就有的债，`mask` 是第一个「本来可以补」的机会，
  但 canvas 侧要拿像素必须上无头浏览器截图比对，成本比 Pillow 高一个量级，本段没做。
- **同屏多遮罩只铺一层**（不叠 alpha）。规则未定义，写进契约限制。
- **遮罩不参与命中测试**：点遮罩区等于点它下面的东西（本段无「点外部关闭」）。
- `Dialog.closable` 与 `Divider.inset` / `ScrollView.direction|scrollbar|bounce` 仍是
  「闸门认、链路不认」，审计 BLIND 还剩 14 条。

