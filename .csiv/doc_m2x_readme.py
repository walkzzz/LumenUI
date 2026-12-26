# -*- coding: utf-8 -*-
"""README 追加 ### M2-X 段。"""
import io

P = r'D:\forMoonbit365\LumenUI\probe\lumen-moon\README.md'
s = io.open(P, encoding='utf-8').read()

SEC = """
### M2-X `Dialog.closable` 的叉 + 命中顺序 = 绘制顺序（API 1.26.0）

规格卡：`docs/规格卡-M2-X-close.md`；判据：`docs/准出判据.md` 的 **E94**。

**一句话**：`Dialog.closable` 以前和 `Dialog.mask` 同病（闸门全对、链路全无）。
本段不但把它接到像素上，还先修了一个**不是本段造成**的缺陷——命中顺序用 `depth` 近似，
导致「对话框明明在不透明地盖着，点上去却触发了它后面的卡片」。

#### 起点实测一：第十例（`exp_m2x.cjs`，1.25.0）

| 写法 | `rejected` | 盒表 |
|---|---|---|
| 不写 | 0 | 基准（6 盒 / 28 键） |
| `closable: true` | 0 | **与基准逐字节相同** |
| `closable: false` | 0 | 同上 |
| `closable: true` + `on_close` | 0 | 同上 |
| `on_close: close_me`（裸词）/ `"close_me"`（引号） | 0 / 0 | 同上（两种词法都收，都没人读） |
| `closable: 1` | 1 | `E1b` |
| `Text { closable: true }` | 1 | `E1a` |

canvas 源码审计：`closable` **0 次**、`fillText("×")` **0 次**（唯一的 `×` 是
`figcaption` 里的 `${W}×${H}` 乘号，一处巧合，很容易误判成「已经画了」）。

#### 起点实测二：命中顺序不是「本段的坑」，是既有缺陷

叉该落在标题行右端——那个位置正压在 `05_dialog` 的 `row1` 上。拿 11 屏 6px 网格
（33720 点）比较 `hit_test` 与「盒表顺序最后一个包含点的盒」：

| 屏 | 分歧点 | 占比 |
|---|---|---|
| 其余 10 屏 | 0 | 0 |
| `05_dialog` | **542** | **1.61%** |

2px 细化后 **5232 个点**，只有两种形状：`confirm ← row1` 3704、`confirm ← row2` 1528。

根因：`confirm` 是 `root` 的直接子（depth 1），却盖在 `bg` 的后代 `row1`/`row2`（depth 2）上面。
`depth` 只描述声明树层级，覆盖层一出现，它和「谁盖住谁」必然分裂。

**用户体验一句话**：对话框明明是块不透明的东西，点上去却触发了它后面的卡片。
而它当时全绿——像素对、用例绿、审计绿，**没有任何判据在代数序**。

#### 口径

- **E94**：`hit_test` 只许按盒表顺序取最后一个包含点的盒，不许比 `depth`。
- 推论一：合成盒必须排在它所覆盖的盒**之后**（`05_dialog` 的 `acts`/`ok` 也压标题行右端）。
- 推论二：合成盒 `parent` 必须指真祖先、`depth = 父.depth + 1`
  （`hit_path` 上界是 `chain.length() <= depth`，少一会在回溯时提前停）。
- 叉是**盒**（`id = <Dialog id>__close`、`kind = "Close"`、`24×24`、`label = "×"`、
  `size = 16`、`radius = -1`）：命中/冒泡/状态覆盖只认盒，画个点不到的叉正是要消灭的形态。
- 在 `emit` 容器分支末尾 `out.push`，**不进 `kids_of`/`sizeof`** → Dialog 四坐标一字节不变（E86 成立）。
- **不加第 29 个字段**：动作从 Dialog 节点的 `on_close` 读，`dispatch` 手里就有 `nodes`。
  `handler` 报叉自己的 id、`action` 报动作串——分开才问得清「叉被点了但没关」与「对话框自己接了点击」。
- id 冲突（用户已声明 `<id>__close`）不合成：同 id 两盒会让 `hit_path` 回溯打转。
- 限制成文：遮罩不参与命中；`Close` 不参与 `enabled`（恒可点）；同屏多 closable 各有一个叉。
- 语料 `05_dialog` 的 `on_close` 由 `close_confirm` 改 `hide:confirm`——
  原值不在 `apply_step` 动词表里，点下去只会 `handled=false`（**动作语法是冒号，且裸词不能含冒号**，
  想写动作必须加引号）。

#### 判据

| 位置 | 条目 |
|---|---|
| `m2x_wbtest.mbt`（lib，**新**） | A125 出且只出一个 / A126 不写与 false 都不出 / A127 落位且不改几何 / A128 排最后 / A129 id 冲突不合成 / A130 无标题也在框内 / A135 覆盖层赢 / A136 语料点 (30,20) 给 confirm / A138 无覆盖层屏逐点不变 / **A141 窄 Dialog 钳位** |
| `cmd/api/m2x_wbtest.mbt`（**新**） | A131 点叉取 `on_close` / A132 点叉把对话框关掉 / A133 有叉没 `on_close` / A134 两种词法等价（裸词带冒号必 `E0`）/ A139 穿边界 / A140 覆盖区命中给对话框 |
| `check_api` 第 32 段 | 32a 进盒 / 32b 两侧分支 / 32c 契约含 E94 与三条限制 / 32d 05_dialog 9 盒且几何不变 / 32e 点叉关掉 / **32f 2145 点采样分歧 0** / 32g 叉只在 05_dialog / 32h 叉排最后 / 32i 点遮罩空白不关 / 32j id 冲突让开 / **32k `hit_test` 源码无比 depth** / 32l 语义域（`radius=-1`、`fit`/`tone`/`ink` 空）/ **32m canvas 真画了叉** / **32n `vis=false` 不画** |
| `check_paint` | P52 叉区域有锚色 `MUTED_INK` 像素（46 个）/ P53 对照组无墨（0）/ P54 点叉后原位换人 / P55 不越出右边界 |

P52–P55 与 M2-W 的 P48–P51 同法：**同一份声明只翻一个布尔**（`closable`），其余一字不改。

#### 三次踩坑

**一、变异首轮 9/10，MUT-8 MISS——补判据，不是改数字**

| 变异 | 首轮 | 真因 |
|---|---|---|
| MUT-8 删掉 canvas 的 `fillText("×")` | **MISS** | 32b 只审「分支与常量在不在」（删的是调用行，两者都还在）；`check_paint` 只画 Pillow；用例只测盒字段 |

补两条：**32m** 把 `drawBox` 拎出来喂一个记账用假 ctx（Proxy 记录所有调用），断言
`fillText("×")` 被调用且当时 `fillStyle = '#6b7280'`、`font` 含 `32px`；
**32n** 喂 `vis: false`，断言 **0 次** ctx 调用。补完复跑 MUT-8 → CAUGHT，**10/10**。

这条 MISS 比十条 CAUGHT 值钱：它证明变异检验真在找漏洞，而不是在给自己盖章。

**二、加一个盒撞红 7 条无关断言（E91 第 19 处反例，一次清零）**

盒数 96→97，`check_api` 的 18e/19e/20f/21e/22d/23g/24g 同时红。
它们没有一条在问「盒子总数」，它们在问「语料有没有被污染」。
修法不是把 96 改成 97（下次还要改，且改完就成了自证），而是在第 4 段循环里累加
来自 `layout_*.json` 的 `nativeBoxes`（**独立来源**），7 处 `=== 96` → `=== nativeBoxes`。
语义条件一个字不动。**E91 反例清单 19 处 → 0。**

**三、撞红与纠错 5 处（MoonBit 与语法的坑）**

1. `Array.find` 在 MoonBit **不存在** → 手写循环。
2. `for extra in [[], [...]]` 数组字面量推断失败 → 先声明 `let none : Array[(String,String)] = []`。
3. A135 一开始红：Stack 里 Dialog 自动高度 78 垂直居中到 `y=161`，与 `row1`（16..64）不重叠
   → 给 `height: 400` 撑满。**构造覆盖层用例时要确认它真的盖住了目标，否则在测空气。**
4. 动作语法是冒号不是括号：写成 `hide(d)` 导致 `handled=false`。
5. A132 数错了层：`count_of` 把回包**顶层**的 `"id":"d__close"`（谁被点了）也数进去 → 只数 boxes 段。

另外 28f 抓到一次跨字段越界：合成盒的 `radius` 我写了 `0`，而 28f 的语义是
「非 Image 盒不许带 radius」——**单看 Close 自己是合法的，只有跨字段判据会露头**。

#### 度量

覆盖率 merged **1281/1411 = 0.9079**（M2-W 1268/1400）；变更覆盖率 **c=1.0（16/16）**
（首测 `15/16`，唯一未覆盖是窄 Dialog 钳位，按 E92 补 A141 而不是删代码）；
审计 **BLIND 14→13**（`Dialog.closable` 转 VISION）、VISION 51→52、
SKIP 10 不变（`Dialog.on_close` 是交互路字段，审计永远判 SKIP，它的消费由 32e/A131 守）；
`moon test` **258** + `cmd/api` **81**；`check_api` **202 项 / 32 段**；
`check_paint` **55 项**；11 屏 **97 盒**；`gate.py` 8 道全绿；变异 **10/10**；
**H=0.3434 healthy**；台账 **98 条 / 93 闭**（本段新增 4 条，全部当段关闭）。
"""

if '### M2-X ' in s:
    print('M2-X 段已存在，跳过')
else:
    if not s.endswith('\n'):
        s += '\n'
    s += SEC
    io.open(P, 'w', encoding='utf-8', newline='\n').write(s)
    print('M2-X 已追加，总行数：', s.count('\n') + 1)
