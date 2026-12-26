# -*- coding: utf-8 -*-
"""设计概要：加 §13J（M2-M），并修 §10 表头的当前值与 H 行开头。"""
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


# 1) §10 表头：当前值列
rep("| `cΔ` | 变更集覆盖率（不是全仓覆盖） | **1.00（15/15 行）** |",
    "| `cΔ` | 变更集覆盖率（不是全仓覆盖） | **0.98（49/50 行）** |",
    "cΔ 当前值列")
rep("| `d` | 缺陷密度（缺陷/千行） | 4.91（M2-L，66 条） |",
    "| `d` | 缺陷密度（缺陷/千行） | 4.91（M2-M，69 条，沿用窗口） |",
    "d 当前值列")

# 2) H 行开头那句：p 已经变了，不许让读者以为还是 0.2222
rep("| `H` | 控制健康度 | **0.2737（healthy）** | 比 M2-J 的 0.3061 低，主因是 `p` 0.75→0.2222：",
    "| `H` | 控制健康度 | **0.2737（healthy）** | M2-L 的 0.2281 比 M2-J 的 0.3061 低，主因是 `p` 0.75→0.2222：",
    "H 行开头")

# 3) §13J 条目：插在「## 14. 附录」之前
BLOCK = """## 13J. M2-M 已落地：一个控件改另一个控件（API 1.15.0）

M2-L 让开关**点得动**了，但点动之后什么也不会发生：`on_change` 写在 schema 里、被语法闸门收了、被
`on_of` 读了，却**没有任何代码执行它**。而 `enabled: false` 也只能写在声明上——宿主改不了，于是
「勾选同意 → 提交可用」这条最普通的表单链路在结构上无法表达。本段把这两件事一起修掉：
`Box.en` 从「读声明」改成「由 state 的 `disabled` 段覆盖」，并在 toggle 之后执行 `on_change`。

实验事实（`.csiv/exp_m2m.mjs` / `exp_m2m2.mjs`，走 `lumen_dispatch` / `lumen_render`）：

- `[A]` 点带 `on_change: "disable:submit"` 的 Checkbox → `handled=true`、`state="checked=agree"`，
  而 `submit.en` 仍是 `true`：**`on_change` 等于没写**；
- `[B]` 手写 `enable:b2` → `handled=false`、`action="enable:b2"`：**动词不存在，静默失败**；
- `[C+D]` M2-J 的拦截仍在（点声明禁用的按钮 `blocked=true`），但把 `disabled=b` 递回去，
  没写 `enabled` 的按钮照样 `en=true` 且段被原样保留：**`disabled` 段完全无效**。

| 项 | 内容 |
| :--- | :--- |
| 落点 | `UiState` 第六段 `disabled : Array[String]`（排在 `checked` 之后）+ 第七段 `unknown`；`init_disabled(nodes)` 折声明；`mark_view(boxes, sel, checked, disabled)` 四参成为**视图位唯一收口**；`mark_enabled` 覆盖 `enabled_of` |
| schema | 给 `Checkbox`/`Switch` 补 `enabled`（`fieldsTotal 346→348`，走 `tools/gen_schema.py` 幂等重生成）。**不补就只能把 `enabled` 塞进别的字段糊，那是伪造**——实测不补时 `enabled: false` 被 E1a 整行拒，`disabled` 段根本立不起来 |
| 语义 | `en` 的真相在 state 的 `disabled` 集合；**缺段 = 全可用**（危险的默认，与 `checked` 缺段=全关相反）；集合语义与 `hidden` 同构；非 `Button`/`Checkbox`/`Switch` 恒 `true` |
| 为什么不能「缺段保持声明」 | 那样宿主永远无法把 `enabled:false` 的按钮**打开**——「勾选同意 → 提交可用」正是本段唯一的业务价值。代价写进契约（最强措辞）与 A31（两条只差 state 的对照，显式断言「不递回就拦不住」） |
| `on_change` 顺序 | **blocker → toggle → on_change → on_tap**。toggle 之后：标签就是 change，它该看到变化后的世界（S27h 用自指 `check:agree` 分辨顺序）；`on_tap` 之前：控件副作用先落地，业务动作看到的是已生效的世界 |
| 失败不回滚 | `on_change` 里的 id 写错时**不撤销翻转**：翻转是控件语义，`on_change` 是附加副作用。宿主写错一个 id 不该让用户点了没反应（那样更问不出问题）。S27f 钉住「state 仍如实反映翻转」 |
| 门禁 | 第 21 段 21a 控制变量（只改 `disabled` 段，差异键恰好 `en`）/ 21b `on_change` 真执行 / 21c 禁用优先 / 21d 副作用不漂移 / 21e 真语料零副作用 / 21f 版本与段序 |
| 变异 | 7 处全 `CAUGHT`：MUT-1/2 `mark_enabled` 恒 true/false、MUT-3 `init_disabled` 不折声明、MUT-4 `on_change` 不执行、MUT-5 用翻转前的状态、MUT-6 `disable` 不校验 kind、MUT-7 schema 撤掉 `enabled` |

**两条判据是从事故里长出来的**（E69/E70）：

- **E69 变异自愈必须落在启动时**。`finally` 只保护「正常返回/抛异常」；PowerShell 工具 10 分钟上限
  整体掐断进程时 `finally` 不跑，`event.mbt` 的 `init_disabled` 停在 `if false {`，而下一个进程看到的
  是一个**看起来正常**的工作区——实测报 `[SKIP] 锚点未找到`，差一点把「MUT-3 根本没验证」记成
  「这处变异跑不了」。现在 `mut_m2m.py` 启动先 `selfheal()`：变异体在、原串不在就定点反向替换。
  **不用 `git checkout`**：工作区有 370 行未提交改动，checkout 会一起丢掉。
- **E70 门禁取不到对象必须自己报红**。MUT-7 让 `enabled` 从 schema 消失 → E1a 整行拒 →
  `boxes.find(...)` 返回 `undefined` → `subB.x` 抛 `TypeError`，**门禁红行数 0**；而变异脚本按
  `rc != 0` 记账，差一步就把「门禁崩了」记成「判据抓到了」。判据有三态：绿 / 红 / **自身失效**，
  第三种必须落在红里并写明原因——「失效」意味着这条不变式此刻没有被验证，与「验证通过」等价危险。

**`p = 0.5` 是本项目至今最高，这个数要读对**：18 条新判据里 9 条首轮红，其中 4 条是**旧判据**被本段
口径变更连带作废（M2-J 那四条用空 state 测「声明禁用被拦住」），3 条是判据自己站错位置
（拿空 state 断言初态、按「按钮数−1」数 `en:true`），2 条是真判据错（把 toggle 写成连点两次不变、
规格卡原拟的「勾上 disable／取消 enable」在只有一条 `on_change` 动作串时不可实现）。
同时改了三件既有语义（`en` 的来源、空 state 的含义、schema 字段面），这种连带成本本来就该记进来。

"""
rep("## 14. 附录", BLOCK + "## 14. 附录", "§13J")

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
