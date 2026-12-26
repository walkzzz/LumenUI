# 规格卡 M2-R：`ListTile` 的两行与尾随（API 1.20.0）

> 本卡按 CSIV（controlled-sdd-tdd-cybernetics-engineering）工序写：§1 目标与非目标 → §2 起点事实 →
> §3 口径（拍板，不留待定）→ §4 判据 → §5 变异 → §6 实测回填。
> 事实来自 `.csiv/exp_m2r_audit.mjs`（全组件字段可观测性审计）与 `probe/lumen-lab/assets/screens_lumen/*.lumen`。

## §1 目标与非目标

**目标**

1. `ListTile` 的 `subtitle` 与 `trailing` 真参与渲染：副行在标题下一行，尾随文本右对齐。
2. 盒表新增两个字段 `sub`、`tr`（`label` 之后），契约 `boxes` 模板 21 → 23 字段。
3. 有 `subtitle` 的 `ListTile` 高度 48 → 64；没有的**像素与几何都不变**。
4. 11 屏语料不动一个字符，改完后 01/02/04/05/08 屏的副行与尾随自己出现。

**非目标（本段明确不做，登记为债）**

- `Text.color` / `Text.weight` / `Text.max_lines`：审计里同样是 BLIND，但它们要新增 2 个盒字段 +
  一张 named 色表，与「ListTile 两行」不是一个主题。
- `Image.fit` / `Image.radius` / `Card.radius` / `Card.elevation` / `Divider.color` / `Divider.inset` /
  `Icon.color` / `Avatar.shape` / `Badge.max` / `Dialog.closable` / `Dialog.mask` / `Toast.duration` /
  `Toast.position` / `Button.loading` / `Tabs.active` / `Tabs.count` / `ScrollView.*` / `Row.align`：
  审计 BLIND 共 24 条，本段只清 `ListTile.subtitle` / `ListTile.trailing` 两条。
- `ListTile` 的 leading 图标、点击态、密度、长文本截断（本段只做「画出来」，不做「挤不下怎么办」）。

## §2 起点事实（实测，非推断）

### 2.1 审计结论（`.csiv/audit_m2r.json`，API 1.19.0）

判法：绘制是盒表的纯函数 `f(box)`（canvas 侧只有 `drawKind`/`drawSel` 读盒字段），所以
**盒表逐字节相同 ⇒ 该字段既不动布局、也不动绘制 ⇒ 声明期收了、全链没人读**。
每字段取**两个都不等于对方**的显式值 V1/V2（先比 V1 vs V2，相同再比 V1 vs base——第一版只跟
「不写」比，`Button.variant` 取 `Primary`、`Divider.thickness` 取 `1`、`Slider.step` 取 `1`
全被判成假 BLIND，已修）。

| 态 | 条数 |
| --- | --- |
| VISION（两个显式值就不同） | 41 |
| **BLIND（三者逐字节相同）** | **24** |
| SKIP（`KBind` 8 条 + 交互路 2 条：`Slider.step`、`TextField.max_chars`） | 10 |

24 条 BLIND：

```
Row.align            ScrollView.direction  ScrollView.scrollbar  ScrollView.bounce
Text.weight          Text.color            Button.loading        Image.fit
Image.radius         Divider.color         Divider.inset         ListTile.subtitle
ListTile.trailing    Dialog.closable       Dialog.mask           Card.radius
Card.elevation       Badge.max             Avatar.shape          Icon.color
Tabs.active          Tabs.count            Toast.duration        Toast.position
```

### 2.2 语料里的实际损失（15 处，全部被丢弃）

| 屏 | 声明 | 丢的是什么 |
| --- | --- | --- |
| 01_login | `phone` / `pwd` 的 `subtitle` | 「请输入 11 位手机号」「至少 8 位」 |
| 02_product_list | `p1`/`p2`/`p3` 的 `subtitle`，`p1`/`p2` 的 `trailing` | 价格「¥ 189」「¥ 69」「¥ 25」、库存「库存 12」「库存 3」 |
| 04_settings | 四个 `ListTile` 的 `trailing` | 「>」导航符、「v1.6.0」版本号 |
| 05_dialog | `row2` 的 `trailing` | 「¥ 189」 |
| 08_profile | `edit` 的 `trailing` | 「>」 |

`ListTile` 现状绘制（`lumen_canvas.js:83`）：白底 + 底部 1px 线 + `label` 一行，没有任何分支读
`subtitle`/`trailing`；Pillow 替身同理。

## §3 口径（拍板）

1. **盒字段名 `sub` / `tr`，不带语义前缀**：`label` 已是「主行文本」，`sub` 是它的第二行，
   `tr` 是尾随槽。不用 `subtitle`/`trailing` 全名——盒字段是绘制语汇，不是声明语汇（同 ADR-008：
   声明归声明、绘制归绘制）。
2. **键序**：`label` → `sub` → `tr` → `src`。理由：三者都是「这个盒要显示的字」，相邻便于人读；
   且 `label` 之后插两个键不影响任何既有前缀匹配。
3. **高度只由布局核决定**：`sub` 非空 → `h = 64`，否则 `h = 48`（现状）。绘制层不许自己加高——
   否则滚动视口、命中测试与像素三者会各说各话（E85）。
4. **不写 ≡ 写空串**：`sub: ""` 与不写 `sub` 逐字节同盒，`h` 都是 48。空串就是「没有第二行」。
5. **trailing 不改几何**：只进盒、只影响绘制。右对齐位置用**整数估算宽** `len * 12`（12 号字），
   钳在 `x + 8` 之上（不越出左内边距）。两侧必须用同一个公式，不许各自用字体度量（同 E79）。
6. **副行/尾随不进状态串**：它们只来自声明，`state` 段表不加字段（同 `tone`/`prog` 口径）。
7. **版本 `1.20.0`**：盒字段增、契约模板变，属可观察的接口变更。

## §4 判据（新增 E84 / E85）

- **E84 新增可视字段必须三处齐全**：盒字段（`check_api` 断言键存在且值原样）、Pillow 像素
  （`check_paint` 断言语义色与位置）、canvas 绘制源码（`check_api` 断言 `lumen_canvas.js` 里读同名
  盒字段）。缺任一处即红。理由：本项目绘制有两侧，判据只覆盖一侧时另一侧可以静默退化成「不画」。
- **E85 占位必须由布局核决定**：`sub` 非空时 `h = 64`，且命中测试在 `y + h - 6` 仍命中该 tile。
  判法必须用命中而不是只断言 `h`——只断言 `h` 的话，绘制层自己加压也能过。

## §5 变异（实现后执行，逐条绑定唯一能看见它的门）

| 编号 | 变异 | 应由哪道门抓到 |
| --- | --- | --- |
| MUT-1 | `sizeof` 里 `ListTile` 恒 48 | A59 / 26a |
| MUT-2 | `emit` 不填 `sub` | A60 / 26b |
| MUT-3 | `emit` 不填 `tr` | A60 / 26b |
| MUT-4 | encode 盒 JSON 漏 `sub` 键 | A63 / 26e |
| MUT-5 | `sub: ""` 也算有副行（`h = 64`） | A61 / 26d |
| MUT-6 | Pillow 侧副行改用墨色 | 像素断言 |
| MUT-7 | canvas 侧不读 `b.tr` | 26i（源码断言） |
| MUT-8 | trailing 左对齐（丢掉右锚） | 像素断言 |

## §6 实测回填

### 6.1 先红（用例先红，不是实现后补测）

`probe/lumen-moon/m2r_wbtest.mbt` 分两批，第一批只用既有字段（拿不到新字段也能编译），
第二批引用 `sub`/`tr`（一次编译就能证明字段确实进了盒）。

| 批 | 用例 | 首跑 | 说明 |
| --- | --- | --- | --- |
| 1 | A59 有 `subtitle` 的 `ListTile` 高 64 | **红** | 真断言红：`48 != 64` |
| 1 | A61 `subtitle: ""` 等同不写 | 绿 | 不变量用例（实现前就该成立） |
| 1 | A62 `trailing` 不改几何 | 绿 | 不变量用例 |
| 1 | A64 副行不撑宽 | 绿 | 不变量用例 |
| 1 | A66 长副行不撑高 | **红**（先报 Error） | 见 6.4 |
| 2 | A60 `sub`/`tr` 原样进盒 | 红 | 字段不存在，编译失败 |
| 2 | A63 盒 JSON 键序 `label→sub→tr→src` | 红 | 同上 |
| 2 | A67 非 `ListTile` 恒空串 | 红 | 同上 |

实现后 **186/186 双后端（wasm-gc + js）全绿**。

### 6.2 机械改动（逐条断言「恰好 N 处」防静默漏改）

`.csiv/m2r_step1.py`：

| 位置 | 改动 | 断言 |
| --- | --- | --- |
| `layout.mbt` `Box` | `label` 后插 `sub` / `tr` | 恰好 1 处 |
| `layout.mbt` `emit` | `ph:` 之前填 `sub` / `tr` | 各恰好 1 处 |
| `layout.mbt` `sizeof` | `ListTile` 分支 `48` → 条件 64/48 | 恰好 1 处 |
| `layout.mbt` 盒字面量 | 3 处复制补字段 | 恰好 3 处 |
| `scroll.mbt` 盒字面量 | 2 处复制补字段（4 空格缩进） | 恰好 2 处 |
| `layout.mbt` `layout_json` | `"label"` 后插 `"sub"` / `"tr"` | 恰好 1 处 |

`.csiv/m2r_step2.py`：`API_VERSION = "1.20.0"`；`m2k_wbtest.mbt`/`m2l_wbtest.mbt` 里硬写的
`"1.19.0"` 各 1 处改 `"1.20.0"`；`api-contract.json` 升版本、`boxes` 模板加 `sub,tr`、
`dispatchRules` 34 → 35 条。

两侧绘制（人工改，因为要重排逻辑而不是替换字符串）：`lumen_canvas.js` 新增 `MUTED_INK`
常量、`case 'ListTile'` 改两行版；`paint_layout.py` 同样新增常量并重写分支。顺带修掉一处
**一直存在但没人看**的不一致：`ListTile` 文字左边距 canvas 用 `8*S`、Pillow 用 `2*SCALE`，
相差 6 像素——此前没有任何断言看 `ListTile` 文字位置，所以没人发现。

### 6.3 门禁

| 门 | 结果 |
| --- | --- |
| `moon test`（wasm-gc） | 186/186 |
| `moon test`（js） | 186/186 |
| `cmd/api` | 72/72 |
| `check_tests` | 下限 178 → **186**，实际 186/72 |
| `check_api` | 129 → **139 项 / 26 段**，`RESULT OK`（新增 26a–26j） |
| `check_paint` | 37 → **40 项**，红 0 |
| `check_pages` | `pages=3 errors=0` |
| `check_ledger` | `RESULT OK` |
| 11 屏语料 | 96 盒 / 越界 0 / 拒绝 0 |
| `gate.py` | **8 道全绿** |

新增的 26a–26j 十条各管一件事：26a 控制变量（加副行差异键**恰好** `["h","sub"]`）、
26b 值原样进盒、26c 64/48/48、26d 不写 ≡ 空串（逐字节同盒）、26e 键序、
26f 契约同步（模板含 `sub,tr` + 版本与 runtime 一致 + 有对应规则）、26g 非 `ListTile` 恒空串、
26h 尾随不改几何、26i 两侧绘制都读 `b.sub`/`b.tr`（源码剥注释）、26j 命中测试用的是新高度。

### 6.4 偏差与踩坑（都记成可复用的一条）

**① 先红里的「假红」：测试代码自己的排版错误。**
A64/A66 首跑报 `m2r_box 找不到 t`，不是断言红而是 `Error`。排查三步：
`lumen_check` 直调证明三条声明都 `rejected:0` → 加临时用例打印 `nodes/diags`（`nodes=2`、无诊断）
→ 再做长度阶梯（3/6/9/12/15/20/25/32/40 字全出盒，`t=328x48`），证明与长度无关。
真因是测试里多行折行处漏了字符串闭合引号，生成的声明非法。修法：长文本提为局部 `let` 再拼。
**教训**：`Error` 与「断言红」必须分开看；`Error` 先怀疑自己写的字符串，不先怀疑实现。

**② 审计脚本自身两处假阴性（已写进 §2.1）。**
只跟「不写该字段」比 → 变体值等于缺省值时必判 BLIND；base 结构让字段无从显现
（Row 两子等高、Column 子占满宽、ScrollView 不固定高）→ 字段无处生效也被判 BLIND。
另修两处读值错误：render 回包**没有 `ok` 字段**（成功判据是 `rejected===0 && deferred===0`）、
`lumen_check` 收字符串不收数组。

**③ 变异首跑 7/8，MUT-6 MISS（详见台账 `ISS-issuesjsonl-772d8180`）。**
「副行是次级灰」这条断言首版写 `ink_band(lt_two, 30, 44, MUTED_INK) >= 30`，`tol=40`。
把副行 fill 换成墨色后仍然全绿，两层原因：
- **带区** 30..44 混进了尾随「尾」字的笔画（该带 67 个灰像素，够凑满 30）；
- **容差** `tol=40` 时墨色字的抗锯齿边缘会过渡经过次级灰区间。

改为带区 **36..50** + **`tol=6`**（只数字形主体的精确填充色）后 MUT-6 CAUGHT。全量复跑 **8/8 CAUGHT**。

**④ Pillow 侧尾随被画到画布外（详见台账 `ISS-issuesjsonl-76f49b75`）。**
`paint_layout.py` 里盒矩形分量**已是像素坐标**，我又乘了一次 `w * SCALE`，`tx` 跑到 x≈1280
而画布宽 1280 —— 一个像素都没画出来。是补第三条断言（尾随右 60px 内要有灰）之后才红的：
**先红的是断言，不是缺陷；缺陷早就在，只是没人看那个位置**。
canvas 侧 `x/w` 是逻辑坐标，同一公式在那边是对的 —— 同名变量两侧量纲不同，照抄公式就会一半对一半错。

### 6.5 度量与台账

| 项 | 值 |
| --- | --- |
| p | 1.0（258/258：`moon test` 186 + `cmd/api` 72） |
| cΔ | 1.0（7/7 可测新增行；2863 新增行里 2856 行落在采不到的位置） |
| τ | 0.0134 小时（`tools/mttr.py`，样本 40 条） |
| e | 0.0（可判 67/84 = 79.8%，只作参考值不进 H） |
| H | **0.3626 → healthy**（tfb/f 缺 → 权重重归一化） |
| 台账 | 新增 2 条 major（均已关闭）、台账 84 条 / 闭 77 |

### 6.6 语料实证（改动的可见收益）

重建 native 后 `regen_layouts.ps1` 落盘，盒表现状：

| 屏 | 变化 |
| --- | --- |
| 02_product_list | `p1 (64,'¥ 189','库存 12')`、`p2 (64,'¥ 69','库存 3')`、`p3 (64,'¥ 25','')` |
| 04_settings | 四项 `48`，`tr` 依次 `>`/`>`/`>`/`v1.6.0` |
| 05_dialog | `row1 48`（无副行无尾随）、`row2 (48,'','¥ 189')` |
| 08_profile | `edit (48,'','>')` |
| 10_feed | `f1..f6` 均 `48`，`tr` 都是 `>` |

盒数仍 96、越界 0。即：**语料一个字符没动，副行与尾随自己出现了**（§1 目标 4 达成）。
