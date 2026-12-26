# 规格卡 M2-O：`tone4` 接入（`ProgressBar.tone` / `Badge.tone` 真参与绘制，API 1.17.0）

## 1. 目标与非目标

**目标**：让 schema 里已经声明、闸门已经严格校验的 `tone` 字段（`tone4`：`Primary|Neutral|Warning|Danger`）
真正进盒表、真正改像素。作用组件：`ProgressBar`、`Badge`。

**非目标**：`Slider`（无 tone 字段）· `Button.loading` · `Tabs.active` · 主题系统（不做全局 palette）·
`tone` 影响布局或状态。

## 2. 起点事实（实验 `.csiv/exp_m2o.mjs`）

| 事实 | 证据 |
| --- | --- |
| `ProgressBar` 五种 tone 写法盒表**逐字节相同** | `[B] 五种写法去重后盒表数 = 1` |
| `Badge` 同上 | 同上 |
| `tone` 产物恒 `""` | `tone 产物="(空串)"` ×10 |
| 闸门严格放行这两个字段 | `tone: Danger2` / `tone: danger` 均 `rejected=1`，报错列出「Primary, Neutral, Warning, Danger」 |
| 两侧都写死 | canvas：Badge `#ef4444`、ProgressBar `PRIMARY`；paint 同 |
| 语料：Badge 0 个、ProgressBar 3 个 | 11 屏基线里 Badge 不出现；ProgressBar 三个都无 tone |

**这是「收了却没人执行」的第五例，且最隐蔽**：产物字段 `tone` 与 Button 的产物同名，
任何人看盒表都会以为 tone 已经通了——但 `tone_of` 第一行就是 `kind != "Button" → ""`。

## 3. 口径（拍板）

1. **产物 `tone` 是「颜色角色」，不是声明枚举**（守 ADR-008）。
   角色集 = `variant4 ∪ tone4 = {primary, secondary, ghost, neutral, warning, danger}`（6 个，小写）。
2. **来源按组件分开**：`Button` 读 `variant`（variant4）→ `primary|secondary|ghost|danger`；
   `ProgressBar`/`Badge` 读 `tone`（tone4）→ `primary|neutral|warning|danger`；其余恒 `""`。
3. **不做跨域校验**：`Button` 上写 `tone` 会被闸门拒（Button 无此字段），
   `Badge` 上写 `variant` 同理。所以 `tone_of` 收不到越域值——与 M2-H「不做大小写归一化」同一条理由。
4. **缺省值显式化**：`ProgressBar` 缺省 `Primary`（现状填充就是蓝，像素零变化）；
   `Badge` 缺省 `Danger`（现状 `#ef4444` 红，零变化）。两个缺省同时写进
   `schema/lumen-schema.json` 的 `default`，并由门禁**断言盒表缺省与 schema 缺省一致**——
   否则 schema 的 `default` 只是文档，不是契约。
5. **`ProgressBar` 的槽恒灰**（`MUTED`），只有填充段按 tone 上色。
   `tone: Neutral` 若把整条刷灰，进度就看不见了——槽色是「未填充」的语义，不是「中性」。
6. **`tone` 不进状态串、不影响布局**（与 M2-N 的 `prog` 同理：声明常量，不是运行态）。

## 4. 未做（明确留在门外）

`Button.loading` · `Tabs.active` · `Dialog.on_close` · `Slider` 拖动 ·
`tone` 的 hover/disabled 派生色（`tone × en` 组合）· 全局主题 / palette 注入。

## 5. 判据（准出）

- **E75**：盒表 `tone` 只能取 6 个角色词之一（空串只在无 tone 语义的组件上出现）；
  且「缺省盒表值 == schema `default`」由门禁断言，任一侧改单边即红。
- **E76**：颜色角色的含义由绘制层独占。组件声明枚举（`variant4`/`tone4`）**不得**出现在
  `lumen_canvas.js` / `paint_layout.py` 的任何分支里——出现即红（源码审计）。

## 6. 实测回填

（施工后填）

### 6.1 落地清单

| # | 文件 | 改动 | 结果 |
| --- | --- | --- | --- |
| 1 | `probe/lumen-moon/layout.mbt` | `tone_of` 拆三支（Button→`variant`、ProgressBar/Badge→`tone`、其余空）；`Box.tone` 注释改成角色集 | `moon check` 0 error |
| 2 | `assets/render/lumen_canvas.js` | 新增 `TONE` 色表；`Badge` 底色与 `ProgressBar` 填充改读 `b.tone`；槽仍恒 `MUTED` | 23i/23j |
| 3 | `tools/paint_layout.py` | 同上（Pillow 侧），`TONE` 表与 canvas 逐值相同 | 23f + check_paint |
| 4 | `schema/api-contract.json` | 1.17.0 · `note` · `renderShape.boxes` 重写 tone 段 · `dispatchRules` 30→32 | 23f/22f |
| 5 | `schema/lumen-schema.json` | `Badge.tone.default = "Danger"`、`ProgressBar.tone.default = "Primary"` | 23e |
| 6 | `schema/manifest.json` | `sourceSha256` 重算（`generatedSha256` 未变——见 6.4） | gen_schema |
| 7 | `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION = "1.17.0"` | 22f |
| 8 | `probe/lumen-moon/cmd/api/m2o_wbtest.mbt` | A36 / A37 / A38 / A39 | 全绿 |
| 9 | `tools/check_api.mjs` | 第 23 段 23a–23j（10 条） | 23 段 RESULT OK |
| 10 | `tools/check_paint.py` | 新增 8 项 tone 像素断言（17 → 25） | 红 0 |
| 11 | `tools/check_tests.py` | 基线 165 / 68 | 一致 |

### 6.2 用例与门禁

- `moon test` **165/165**（161 → 165：A36–A39）
- `cmd/api` **68/68**（64 → 68）
- `check_tests` `PASS 默认包集 165/165` / `PASS cmd/api 68/68`
- `check_api` **23 段 RESULT OK**（22 → 23）
- `check_paint` **25 项红 0**（17 → 25）
- 11 屏 **96 盒 0 拒绝**，`tone` 全在角色集内（有值的 13 个全在 Button/ProgressBar/Badge 上）
- `gate.py` **8 道全绿**

### 6.3 变异（`python .csiv/mut_m2o.py <1..10>`）

| 变异 | 结果 | 谁抓的（红行） |
| --- | --- | --- |
| MUT-1 ProgressBar 不读 tone | CAUGHT | 23a `[[],"primary","primary"]` |
| MUT-2 Badge 缺省漂成 primary | CAUGHT | 23c `["primary","primary","neutral","warning"]` |
| MUT-3 Badge 读成 `variant` | CAUGHT | 23c `["danger","danger","danger","danger"]` |
| MUT-4 ProgressBar 漏映射 warning | CAUGHT | 23b `[... "primary" ...]` |
| MUT-5 canvas 色表 danger 换红 | CAUGHT | 23f 两侧不一致（220,38,38 vs 239,68,68） |
| MUT-6 Pillow 色表 warning 换黑 | CAUGHT | 23f 两侧不一致 |
| MUT-7 Pillow Badge 写死红 | CAUGHT | check_paint「Badge tone:Primary 是主色」 |
| MUT-8 Pillow ProgressBar 填充写死主色 | CAUGHT | check_paint「ProgressBar tone:Danger 填充是红」 |
| MUT-9 槽也吃 tone | CAUGHT | check_paint「ProgressBar 0% 全灰」 |
| MUT-10 canvas ProgressBar 填充写死主色 | CAUGHT | 23i/23j `ProgressBar=false` |

**10/10 CAUGHT，每条都有明确红行。** MUT-9 的意图是钉「Neutral 时槽不该变灰」，
实际先被「0% 全灰」抓到（缺省 primary 被刷到槽上），同一根因的更强判据在旁边，两条都成立。

### 6.4 三件记账 + 两处顺手关掉的缺口

1. **minor VERIFY**：A38 断言把错误码写成 `E1b`，实际是 `E1a`（组件无该字段）。错误码也是判据的一部分。
   → 改 `E1a`；纪律补「断言错误码前先实跑一次看真实 diags」。
2. **major RETRO**：schema 的 `default` **不进生成代码、无运行时消费者**——加完 default 跑 `gen_schema.py`，
   `generatedSha256` 一字未变。→ 新增门禁 **23e** 逐组件比对，`default` 才有约束力（**E75**）。
3. **major GATE**：`tools/check_tests.py` 的 `DEFAULT_MIN_TESTS` 实际停在 **148**，而 M2-N 的总结、
   提交信息、规格卡都写「基线 161」——148 ≤ 165，门禁一直绿，**等于留了 13 个用例的余量**。
   → 改 165 / 68，改完附实测输出行。

### 6.5 度量

`p=1.0`（233/233）· `c=1.0`（25/25）· `d=4.91`（76 条，沿用）· `e=0.0`（69/76 = 82.9%）·
`τ=0.0154`（34 样本）→ **`H=0.3626 healthy`**（与 M2-N 同值：四项未动，τ 变化在权重与量级上都可忽略），
`loopValue 0.6377`（69 闭 / 44 沉淀）。

### 6.6 与规格的四处偏差

1. **§3.3 说「越域会被拒」是对的，但码记错了**：`Button { tone: … }` 给的是 `E1a`
   （组件无此字段），不是 `E1b`（值非法）。两类码的分工已写进台账与 E76 附注。
2. **§3.4 原以为「写进 schema 的 default」就等于「缺省有单一来源」**——实测不是：`default`
   在生成器与运行时都没有消费者。补 23e 之后才成立，且只覆盖 `tone` 一处（E75 已标注家族性缺口）。
3. **§5 的 canvas 判据只做到源码审计**：canvas 侧没有像素级断言（23i/23j 是弱判据，
   加 23f 色表一致兜底）。要做需在 headless Chrome 里读 canvas 像素回传，与 M2-N 同一个缺口，
   一起留给「两侧渲染一致性」。
4. **`Slider` 仍无 tone**：它 schema 里本来就没有 `tone` 字段，本段不涉及；但 `Slider` 的 `value`
   同样「收了没人读」（与 M2-N 的 ProgressBar 同型），要等拖动段一起做。
