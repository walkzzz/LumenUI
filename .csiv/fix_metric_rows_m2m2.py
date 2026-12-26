# -*- coding: utf-8 -*-
"""补上 p / e / H 三条备注（锚点按文件实际文本，注意行尾是「 空格+竖线」）。"""
import io

P = r"D:\forMoonbit365\LumenUI\设计概要.md"
s = io.open(P, encoding="utf-8").read()


def rep(old, new, label):
    global s
    if old not in s:
        print("MISS", label)
        return
    s = s.replace(old, new, 1)
    print("OK  ", label)


rep(
    "四条都不是实现错，是判据/用例自己站错位置 |",
    "四条都不是实现错，是判据/用例自己站错位置。**M2-M：9/18 = 0.5，本项目至今最高**——按四类：①口径变更连带 4 条（S23b/S24/S24c/A21：`Box.en` 从读声明改成由 state 覆盖，M2-J 那四条用空 state 测「声明禁用被拦住」的用例全失效）；②判据站错位置 3 条（S27g 拿空 state 断言初态、A29/A30 把 `en:true` 的计数按「按钮数−1」写，实测 3 因为 `en` 对每个盒都存在）；③判据错 2 条（21d 把 toggle 写成「连点两次不变」；规格卡原拟的「勾上 disable／取消 enable」在只有一条 `on_change` 动作串的数据模型上不可实现）；④版本断言 1 条（A23 钉死 1.14.0）。**这 0.5 是诚实值**：本段同时改了三件既有语义（`en` 的来源、空 state 的含义、schema 字段面），旧判据的连带失效本来就该记进来 |",
    "p 备注",
)

rep(
    "8 条 `found_at` 是时间戳但没 `found_phase`，判 `misplaced`、不进分母（时间不是阶段） |",
    "13 条 `found_at` 是时间戳但没 `found_phase`，判 `misplaced`、不进分母（时间不是阶段）——**这是结构性的**：共享技能 `记录问题.py` 只在显式设 `CSIV_FOUND_AT` 时才写 `found_phase`，项目侧一律不设（设了等于替自己宣布「这是上线前发现的」，把一个从不报警的指标喂成 0） |",
    "e 备注",
)

rep(
    "`c` 补采后 0.9825（M2-K 的 1.0 只建立在 5 行上），`p` 不变 |",
    "`c` 补采后 0.9825（M2-K 的 1.0 只建立在 5 行上），`p` 不变。**M2-M 0.2737**：比 M2-L 的 0.2281 上升，主因是 `c` 0.98 与 `e` 0 都满权、`τ` 略降到 0.0178，而 `p` 从 0.2222 升到 0.5 的**负面**影响被前两项抵掉了——这正是「别把 H 当单一分数」的理由：一个指标变差时，H 仍可能因为另外两项更稳而上升，必须回看五项明细才能判断本段到底哪里松了 |",
    "H 备注",
)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
