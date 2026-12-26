# -*- coding: utf-8 -*-
"""把 M2-M 的三条增量判据（E68-E70）追加到 docs/准出判据.md 末尾。"""
import io

TARGET = r"D:\forMoonbit365\LumenUI\docs\准出判据.md"
BLOCK = r"""
## 附：M2-M 增量判据（2026-12-26 追加，不改上面任何一条的阈值）

| 编号 | 判据 | 怎么验 | 口径 |
| --- | --- | --- | --- |
| E68 | `Box.en` 的唯一真相是 state 的 `disabled` 集合，且**缺段等于全可用**；`on_change` 在 toggle 之后、`on_tap` 之前执行 | `node tools\check_api.mjs` 输出 `PASS 21a 控制变量：只改 disabled 段，两盒只有 en 不同（差异键=en）`、`PASS 21b on_change 真执行：勾一下 submit.en=true`、`PASS 21c 禁用优先：blocked=true 且 on_change 没跑`、`PASS 21d on_change 幂等`；`moon test` 的 S27/S27b–S27h、`cmd/api` 的 A29–A32 通过；`python .csiv\mut_m2m.py` 的 7 处全 `CAUGHT` | 与 E63 同构，但方向**相反**：`checked` 缺段 = 全关（安全的默认），`disabled` 缺段 = 全可用（**危险的默认**）。为什么不能「缺段就保持声明值」：那样宿主永远无法把 `enabled:false` 的按钮**打开**，而「勾选同意 → 提交可用」正是本段唯一的业务价值。代价必须显式写进契约与门禁（A31 用两条只差 state 的对照把「不递回就拦不住」钉下来），不许留成没人知道的坑。`on_change` 的顺序同理钉死：blocker → toggle → on_change → on_tap，失败不回滚翻转 |
| E69 | 变异检验的自愈责任落在**启动时**，不只落在 `finally` | `python .csiv\mut_m2m.py 7` 正常输出 `[CAUGHT]`；人为把一个变异体留在源码里再跑任一编号，首行必须是 `[SELFHEAL] 恢复残留变异：MUT-x` | `finally` 只保证「正常返回/抛异常」能恢复。进程被外部 kill（PowerShell 工具 10 分钟上限整体掐断）时 `finally` 不会跑，源码停在变异态，而下一个进程看到的是一个**看起来正常**的工作区——本段实测报 `[SKIP] 锚点未找到`，差一点把「MUT-3 根本没验证」记成「这处变异跑不了」。自愈必须用**定点反向替换**（变异体在、原串不在 → 写回原串），不许用 `git checkout`：工作区有 370 行未提交改动，checkout 会一起丢掉 |
| E70 | 门禁的判据在「取不到被测对象」时必须**自己报红**，不许把 `undefined` 抛给运行时 | 把 schema 的 `enabled` 去掉再跑：`node tools\check_api.mjs` 必须输出 `FAIL 18a 目标盒 sub 根本不存在：声明被整行拒（rejected=1），本段判据失效`，而不是 `TypeError: Cannot read properties of undefined`；正常态仍是 `RESULT OK` | 判据有三态：绿 / 红 / **自身失效**。第三种必须落在红里并写明失效原因，因为「失效」意味着这条不变式此刻没有被验证，与「验证通过」等价危险。本段实测：MUT-7 让 `enabled` 从 schema 消失 → E1a 整行拒 → `boxes.find(...)` 返回 `undefined` → `subB.x` 抛异常 → 门禁红行数 0；而我的变异脚本按 `rc != 0` 记账，差一步就把「门禁崩了」记成「判据抓到了」。修法：所有 `.find(...)` / `filter(...)[0]` 取不到就给 `null` 并进 `bad` |
"""

s = io.open(TARGET, encoding="utf-8").read()
if "E68" in s:
    print("已追加过，跳过")
else:
    io.open(TARGET, "w", encoding="utf-8", newline="\n").write(s.rstrip("\n") + "\n" + BLOCK)
    print("已追加 E68-E70")
