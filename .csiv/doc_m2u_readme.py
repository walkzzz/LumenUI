# -*- coding: utf-8 -*-
"""M2-U：README 追加 ### M2-U 段。"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\README.md"
ADD = r'''
### M2-U `Row`/`Column` 的 `align` 两轴都生效（API 1.23.0）

**起点实验**（`exp_m2u.mjs`，跑在 1.22.0 上）：`Row` 300×120 + 两个 60×40 子、`spacing: 0`
→ 整排 120、余 180。`CenterLeft` / `Center` / `CenterRight` 三者给出**完全相同的盒表**
（a=(0,40)、b=(60,40)）——只有交叉轴（竖直居中）落地，**主轴（水平）被整条丢弃**。
`Column` 300×300 同理：`Center` / `CenterRight` 只动 x，`a.y` 恒 0（该是 110/220）。
`Top`/`Bottom` 这种单词被闸门拒（值域是九宫格 9 个组合）。

**这比「完全不生效」难发现**：画面**确实变了**（竖直居中了），人以为字段在起作用。
`align` 是九宫格，九宫格天生两轴，只落一个轴等于**一半语义被静默丢弃**。

**口径**：不写新的枚举解析函数——`cross_x` / `cross_y` 本身就是「取某一轴的成分」，
主轴只是**换一个轴问同一个函数**（两轴共用一套词表，永不分裂）。
主轴偏移：`total = Σ子尺寸 + spacing*(n-1)`（n<=1 不含 spacing）、
`free = max(内容区 - total, 0)`（**先夹 0**，溢出时 offset 恒 0，绝不产生负偏移）、
`off = free * k / 2`（整数除法）。偏移基准是**内容区**（扣 padding 与 title 高），不是整个盒子。
交叉轴一个字符不动（正交）。版本 1.23.0、盒仍 **27 字段**（只改 x/y 取值不改形状）、
`dispatchRules` 37 → **38 条**。

**这是语义修正，必须动盒表**（不适用 E86）。逐盒 diff：只有 3 屏 7 个字段变——
`03_detail` price 16→102 / buy 138→224（贴右）、`05_dialog` cancel 44→64 / ok 176→196、
`08_profile` s1 24→30 / s2 118→124 / s3 226→232（居中）；
`02` hdr 与 `03` title_row（`CenterLeft` → 主轴 0）与 `07_error`（内容撑满、`free=0`）**逐字节不变**。

**本段数字**：`moon test` **223/223**（双后端）· `cmd/api` 72/72 · `check_tests` 223/72 ·
`check_api` **170 项 / 29 段** RESULT OK（新增 29a–29k 十一条）· `check_paint` 47 项红 0（本段不动绘制）·
11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 · 变异 **10/10 CAUGHT**（首跑 9/10）· `c=1.0`（14/14）·
`H=0.3626 healthy`。

**先红是真的**：A98/A99/A100/A104/A105 五条真断言红（`false is not true` / `0 != 90` / `20 != 110`）。
A101/A102/A103 是**不变量用例**（防过度修正），实现前就绿，注释里写明理由。

**三处判据写错**：① A105 原设计用「带 `title` 的 `Card`」不可达——`title` 在 `Card`/`Dialog`/`ListTile`、
`align` 在 `Row`/`Column`，两者无交集 → 改测 `padding`（110 vs 130 可分辨）；
② 29c 把 `Row` 的 x 与 `Column` 的 y 拼成「组合」→ 改为「`Row` 的 `(x,y)` 必须是 9 个不同点」；
③ 29g 反向判据连错两次（先比不写、再比 `Center`）→ 最后比 `TopLeft` 的 `(x,w,h)`
（主轴同为 0、交叉轴不同）。**反向判据要先问「这两个声明的哪个成分是相同的」。**

**MUT-9 首跑 MISS = E90 第二次命中，形态更糟**：变异只改了 `free` 的**条件**没改返回体，
`h > ch` 时返回值完全相同——**行为没变**。M2-T 那次是 PIL 兜住（外部原因），这次是**脚本自己写漏**。
处置：变异体同时改条件与返回体 + 补 `check_api` **29k**（`padding: 20` 时 `a.y` 必须 110，
按整盒算得 130）→ 10/10 CAUGHT。**E90 必须是脚本动作，不是口号。**

判据纪律新增一条：**E91**（判据不许钉「全局版本号」与「全局计数」，只钉「我引入的东西还在」
+ 版本 `>=`）。28j 原文 `apiVersion === '1.22.0' && dispatchRules.length === 37`，
本段一升级就误红，而 M2-T 的规则一条没删——**这种判据是绿着死的**。

'''
s = io.open(P, encoding="utf-8").read()
if "### M2-U" in s:
    print("已存在，跳过")
else:
    out = s.rstrip("\n") + "\n" + ADD
    io.open(P, "w", encoding="utf-8", newline="\n").write(out)
    print("已追加 M2-U，行数", len(out.splitlines()))
