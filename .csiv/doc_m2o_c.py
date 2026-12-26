# -*- coding: utf-8 -*-
"""M2-O 文档 C：规格卡 §6 回填 + README M2-O 段。"""
import io

ROOT = r"D:\forMoonbit365\LumenUI"

# ---------------- 规格卡 §6 ----------------
Q = ROOT + r"\docs\规格卡-M2-O-tone4.md"
t = io.open(Q, encoding="utf-8").read()
B = """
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
"""
if "### 6.1 落地清单" not in t:
    t = t.rstrip() + "\n" + B
    io.open(Q, "w", encoding="utf-8", newline="\n").write(t)
    print("规格卡 §6 已回填")
else:
    print("已存在")

# ---------------- README ----------------
P = ROOT + r"\probe\lumen-moon\README.md"
s = io.open(P, encoding="utf-8").read()
R = """
## M2-O `tone4` 真参与绘制（API 1.17.0）

`Badge` 与 `ProgressBar` 的 `tone` 字段从 M0 起就在 schema 里，闸门还管得很严
（`tone: Danger2` / `tone: danger` 都整行拒，报错列出可选值），但**五种写法盒表逐字节相同**、
`tone` 产物恒空串、两侧颜色写死（Badge `#ef4444`、ProgressBar 主色）。

这是「收了却没人执行」的第五例，也是最隐蔽的一例：产物字段就叫 `tone`，与 Button 的产物同名，
看盒表的人会以为它早就通了——而 `tone_of` 第一行是 `kind != "Button" → ""`。

要点：

- **产物 `tone` 是颜色角色，不是声明枚举**。角色集 = `variant4 ∪ tone4` =
  `primary/secondary/ghost/neutral/warning/danger`（6 个）。两套枚举值域不同
  （`variant4` 有 Secondary/Ghost 无 Neutral/Warning，`tone4` 反过来），
  **合并成一个词表正是这一层的意义**：绘制层拿到的是「警示色」，不是「用户写了 Warning」。
- **来源按组件分开**：`Button` 读 `variant`；`ProgressBar`/`Badge` 读 `tone`；其余组件空串。
- **越域不校验**：`Button { tone: … }` → `E1a`（组件无此字段），`Badge { variant: … }` → 同样 `E1a`。
  闸门已拒的写法，在 `tone_of` 里再判一次就是永不执行的空话（与 M2-H 删 `to_lower()` 同理）。
- **缺省等于改动前的像素**：`ProgressBar` 缺省 `primary`（原来是蓝）、`Badge` 缺省 `danger`
  （原来是 `#ef4444`）。两个缺省写进 schema 的 `default`，并由门禁 **23e** 断言
  「盒表缺省 == schema default」——否则 `default` 只是注释（`gen_schema.py` 不读它，
  `generatedSha256` 一字未变可以作证）。
- **ProgressBar 的槽恒灰**：灰的意思是「未填充」，不是「中性」。`tone: Neutral` 若把整条刷灰，
  进度就看不见了。只有填充段吃 tone。
- `tone` 不进状态串、不影响布局。

**这一族还没做**：`Slider` 拖动（`Slider.value` 也是「收了没人读」，与 M2-N 的 ProgressBar 同型）·
`Button.loading` · `Tabs.active` · `Dialog.on_close` · canvas 侧的**像素级**判据（现在只有
23i/23j 源码审计 + 23f 色表一致，都是弱判据）· `tone × en` 的派生色（禁用态现在统一灰化、不看 tone）·
全局主题 / palette 注入。

**本段数字**：`moon test` 165/165 · `cmd/api` 68/68 · `check_tests` 165/68 · `check_api` 23 段 RESULT OK ·
`check_paint` 25 项红 0（新增 8 项 tone 像素断言）· 11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 ·
变异 **10/10 CAUGHT** · `c=1.0`（25/25）· `H=0.3626 healthy`。

**顺带关掉的两个闸门缺口**（都不在计划里，是施工时撞出来的）：

- `tools/check_tests.py` 的 `DEFAULT_MIN_TESTS` 停在 **148**，而多轮记录声称 161——
  148 ≤ 165，门禁一直绿，等于**删 13 个用例也不会红**。已改 165。
- schema 的 `default` 原来**只是文档**：`gen_schema.py` 不生成它、运行时也没人读。
  现在由 23e 盯住（**E75**）。

判据纪律新增两条：**E75**（`default` 必须有门禁断言） · **E76**（颜色角色由绘制层独占，
声明枚举不得进绘制层）。
"""
if "## M2-O `tone4`" not in s:
    io.open(P, "w", encoding="utf-8", newline="\n").write(s.rstrip() + "\n" + R)
    print("README M2-O 段已加")
else:
    print("README 已存在")
