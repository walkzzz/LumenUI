# -*- coding: utf-8 -*-
"""M2-X 规格卡回填：§4.4/§5 按实测更正，§6 写实现回填。"""
import io

P = r'D:\forMoonbit365\LumenUI\docs\规格卡-M2-X-close.md'
s = io.open(P, encoding='utf-8').read()

# §4.4 标题按实际条数更正
s = s.replace(
    '### 4.4 门禁（`check_api` 第 32 段 32a–32l / `check_paint` P52–P55）',
    '### 4.4 门禁（`check_api` 第 32 段 32a–32n / `check_paint` P52–P55）')
s = s.replace(
    '- P55 `×` 不越出 Dialog 右边界（右侧 4px 内无墨）',
    """- P55 `×` 不越出 Dialog 右边界（右侧 4px 内无墨）

实现时**多出两条**，都是被变异逼出来的，记在这里而不是偷偷加：

- 32h `Close` 排在父 Dialog 的**全部后代**之后（E94 推论一；实测 index 8 > 父 4 > 末子 5）
- 32i 点遮罩空白什么也不发生（遮罩不参与命中，`handled=false`）
- 32j 用户已声明 `<id>__close` 时不合成（只剩用户那个 `Text`）
- 32k `hit_test` 源码里没有 `depth` 比较（E94 的另一半；32f 只能证明「今天这 11 屏对了」）
- 32l 叉的语义域：`radius=-1`、`fit`/`tone`/`ink` 空（第一次跑 `check_api` 时 28f 抓到的正是 `radius:0`）
- 32m **canvas 真画了叉**：`drawBox` 喂假 ctx，断言 `fillText("×")` + `fillStyle=MUTED_INK` + `font 32px`
- 32n `vis=false` 的叉不许产生任何 ctx 调用""")

# §5 表按实测更正
s = s.replace('| `dispatchRules` | 40 | 41 |', '| `dispatchRules` | 40 | **42** |')
s = s.replace('| `lumen test` 用例 | 242 | 约 253 |',
              '| `lumen test` 用例 | 242 | **258**（默认包集）+ 81（`cmd/api`） |')
s = s.replace('| 审计 BLIND | 14 | 12（`Dialog.closable` + `Dialog.on_close` 一起转 VISION） |',
              '| 审计 BLIND | 14 | **13**（`Dialog.closable` 转 VISION；`Dialog.on_close` 仍登记为交互路 SKIP，由 32e/A131 行为判据守） |')

SEC6 = """## §6 实现回填（完成后写）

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
5. **A132 数错了层**：`count_of(out, "\\"id\\":\\"d__close\\"")` 把回包**顶层**的 `id`（谁被点了）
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
"""

if '### 6.1 改动文件' in s:
    print('§6 已回填，跳过')
else:
    marker = '## §6 实现回填（完成后写）'
    i = s.index(marker)
    s = s[:i] + SEC6
    io.open(P, 'w', encoding='utf-8', newline='\n').write(s)
    print('§6 已回填，总行数：', s.count('\n') + 1)
"""
"""
