# -*- coding: utf-8 -*-
import io

p = r"D:\forMoonbit365\LumenUI\设计概要.md"
s = io.open(p, encoding="utf-8").read()

pairs = [
    ("| `d` | 缺陷密度（缺陷/千行） | 5.77 |", "| `d` | 缺陷密度（缺陷/千行） | 5.53 |"),
    ("M2-C 5.77（36 条台账 / 6253 行源码；本轮 +5 条真缺陷，窗外不可比）",
     "M2-C 5.77（36 条 / 6253 行）→ M2-D 5.53（40 条 / 7234 行；本轮 +4 条，窗口 0 天不可比，只作趋势）"),
    ("| `p` | 一次通过率 | 0.9663 | M2-C：89 个用例首跑 86 过 3 红，三红全是断言口径错（见 §13）。实现前的红不算 |",
     "| `p` | 一次通过率 | 0.9854 | M2-D：137 例（96 lib + 41 api）首跑 135 过 2 红，两红都是判据口径错"
     "（T09 随语料行数硬编码、A10 数 `\"id\":` 把回包头 hit id 数进去）。M2-C 为 0.9663。实现前的红不算 |"),
    ("本轮数值只存在于 `.csiv/m_m2c.json`",
     "本轮数值只存在于 `.csiv/m_m2c.json`（M2-D 同：`.csiv/m_m2d.json`）"),
    ("- **`cΔ` 按变更集算**才看得见空洞（M1-D 第一轮 0.60，补 `show` 与「藏父连藏子」两条才到 1.00）。",
     "- **`cΔ` 按变更集算**才看得见空洞（M1-D 第一轮 0.60，补 `show` 与「藏父连藏子」两条才到 1.00）。\n"
     "- **`cΔ` 也可能结构性不可测**：M2-D 唯一的生产变更是 `corpus.mbt` 里的字符串字面量，变更行不在语句集 → `c=null`。"
     "这不是覆盖率低，是这个里程碑没有可判定语句；为了让 H 好看去动代码，等于拿指标造缺陷。"),
]
for a, b in pairs:
    assert a in s, a[:50]
    s = s.replace(a, b, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("metrics table updated")

# §13 追加 M2-D 小节
extra = """
---

## 13A. M2-D 已落地：首屏真输入（API 仍是 1.6.0）

M2-C 把「填得进」做出来了，但只有一个为验证而造的第 11 屏在用。这一段把能力搬到用户真会打开的第一屏。

| 项 | 内容 |
| :--- | :--- |
| 语料 delta | `01_login` 7 行 → 10 行：`phone`/`pwd` 从 `ListTile` 改 `TextField`（`max_chars` 11 / 32）；新增 `Row row_echo` + `Text echo_label "账号："` + `Text echo_phone { text_from: phone }`；`submit` 的 `on_tap` 从 `do_login`（未知动词）换 `hide:hint` |
| 为什么 API 不升版 | 没有新导出、新字段、新动词、新状态段——只改语料。改语料就升版本号，等于逼宿主做一次无意义的重协商（版本协商的价值在「接口变了」，不在「内容变了」） |
| 门禁 | `check_api.mjs` 第 12 段 12a–12c：首屏两框是 `TextField` 且回显空 → 输入后回显 20→132px 且其余 7 盒几何逐键相等 → 点登录 10→9 盒且重复点仍 9 |
| 用例 | `S10`/`S11`（库包）+ `A08`/`A09`/`A10`（API 包）：`moon test` 96/96、`cmd/api` 41/41 |
| 判据 | `docs/准出判据.md` E35–E37 |

**这一段暴露的元问题**：能力上线 ≠ 能力可用。上一段所有门禁都在验「输入在 `11_form` 上成立」，
没有一条问「用户真打开的那一屏能不能输入」。补的不是实现，是门禁的**观察点**。

**下一处的候选**（仍未做，按「用户会先撞上」排序）：密码掩码（要 CR 加 `secure` 字段，牵动 schema/契约/绘制三处）、
`01_login` 之后的屏还全是静态数据（`02_product_list` 的 5 个条目写死在语料里）、
`hide:hint` 之后没有任何「再显示回来」的路径（缺 `show` 的反向动作与可见性依赖图）。
"""
s2 = io.open(p, encoding="utf-8").read()
if "## 13A. M2-D 已落地" not in s2:
    s2 = s2.replace("\n## 14. 附录", extra + "\n## 14. 附录", 1)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s2)
    print("13A appended")
else:
    print("13A already there")
