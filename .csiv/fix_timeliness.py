# -*- coding: utf-8 -*-
"""校正时效：头部版本、§0 表、§9 门禁矩阵、新增 §10.1、重写 §11 度量行、§8 补 D76。"""
import io
import os

ROOT = r"D:\forMoonbit365\LumenUI"
PATH = os.path.join(ROOT, "设计概要.md")

with io.open(PATH, "r", encoding="utf-8", newline="") as f:
    raw = f.read()
crlf = "\r\n" in raw
t = raw.replace("\r\n", "\n")

if "### 10.1" in t:
    raise SystemExit("已校正过，拒绝重复执行")


def rep(old, new, label):
    global t
    if t.count(old) != 1:
        raise SystemExit("[%s] 命中 %d 次" % (label, t.count(old)))
    t = t.replace(old, new, 1)


# ---------- 1) 头部版本行 ----------
rep(
    "> 版本：v1.0 · 2026-12-26 · 覆盖范围：M0-A → M2-A（`d8f17dc` → `a3e0029`，共 15 次提交）",
    "> 版本：v1.1 · 2026-12-26 · 覆盖范围：M0-A → M2-Z（`d8f17dc` → `39df90a`，27 个里程碑 / 40+ 次提交）\n"
    "> 结构：§0–§11 是**横向**（分工 / 一句话设计 / 证伪起点 / 方法纪律 / 五层架构 / 八个 ADR / 协议演化 / 分阶段总表 / 缺陷账 / 判据矩阵 / 度量 / 诚实边界）；**§7A 与 §12–§13W 是纵向**（逐版本的设计过程，同一套骨架：起点审计 → 规格卡 → 先红 → 实现 → 变异 → 门禁 → 度量 → 台账 → 复盘 → 验收图）；§14 是附录（文件地图 / 复现 / 提交序列 / 契约演化全表）。",
    "header",
)

# ---------- 2) §0 文件分工表 ----------
rep(
    "| 每个任务做了什么、踩了什么 | `docs\\规格卡-M0-A … M2-V`（20 份，按时间顺序） |",
    "| 每个任务做了什么、踩了什么 | `docs\\规格卡-M0-A … M2-Z`（**35 份**，按时间顺序） |",
    "sec0-card",
)
rep(
    "| 什么算「做完」 | `docs\\准出判据.md`（P1–P10 / E1–E92） |",
    "| 什么算「做完」 | `docs\\准出判据.md`（P1–P10 / **E1–E97**） |",
    "sec0-crit",
)

# ---------- 3) §9 门禁矩阵 ----------
rep(
    "| `python tools\\gate.py` | **七道统一入口**（M2-H 新增，M2-J 加第 7 道）：`moon test` / `check_tests` / `check_api` / `build_viewer` / `check_pages` / `check_ledger` / `check_paint`（像素级两侧同表），任一道红即整体退 3 | 把 `check_tests.py` 基线改回 108 → 第 2 道红、整体 `rc=3` |",
    "| `python tools\\gate.py` | **八道统一入口**（M2-H 新增；M2-J 加第 7 道 `check_paint`；**M2-L 补第 0 道 `build_js`**——在此之前门禁读的是上一次构建的产物）：第 0 道 `build_js` / `moon test` / `check_tests` / `check_api` / `build_viewer` / `check_pages` / `check_ledger` / `check_paint`（像素级两侧同表），任一道红即整体退 3 | 把 `check_tests.py` 基线改回 108 → 第 2 道红、整体 `rc=3`；删掉第 0 道后改 `.mbt` 不重建 → 门禁全绿而源码已坏（D37 实测） |",
    "sec9-gate",
)
rep(
    "| `moon test`（126）+ `moon test -p cmd/api`（53） | 协议/布局/交互/导出契约 | — |",
    "| `moon test`（**281**）+ `moon test -p cmd/api`（**87**） | 协议/布局/交互/导出契约 | — |",
    "sec9-test",
)
rep(
    "| `node tools\\check_api.mjs` | 19 段：版本协商、11 屏逐字段一致（含 `vis`/`clip`/`ph`/`sec`/`tone`）",
    "| `node tools\\check_api.mjs` | **34 段 224 项**（M2-Z 收口数）：版本协商、11 屏逐字段一致（含 `vis`/`clip`/`ph`/`sec`/`tone`/`en`/`prog`/`frac`/`wt`/`ink`/`fit`/`mask`/`elev`/`tabs`/`tab`）",
    "sec9-api",
)

# ---------- 4) §10.1 追加（插在 §10 末尾的分隔线前） ----------
sec101 = """
### 10.1 到 M2-Z 的收口读数（与上表的关系）

上表每一行都是**当时那一轮**的观测，**不回填、不改写**（理由与 `p` 口径那条相同：改历史等于篡改原始观测）。这里补一条**当前值**，以及几个必须一起读的数。

| 指标 | M2-Z 收口值 | 与上表的关系 |
| :--- | ---: | :--- |
| `H` | **0.3469（healthy）** | 从 M2-Q 的 0.3626 **下降**了 0.0157——下降原因见下，**不是质量退步** |
| `p` | 1.0000（281/281） | 口径已是「通过率」；`moon test` 281 + `cmd/api` 87 |
| `cΔ` | 1.00（19/19 行） | 分母仍然薄（M2-Z 改动 500+ 行，落在 MoonBit 语句集里的 19 行） |
| `d` | 4.91（**carried**） | 仍不可重算（写侧不写 `at`）；台账已 **110 条** |
| `e` | 0.011（1/91） | **这 0.011 是错的**，见下 |
| `τ` | 0.2848 h（≈17 分钟） | 样本从 38 涨到 105 条，长尾进来了，所以比 M2-Q 的 0.0147 大一个量级 |
| 合并覆盖率 | **1305/1434 = 0.9100** | 首次破 0.91（`tools/merge_coverage.py`） |
| 台账 | 110 条 / **105 闭 / 5 开** | 5 条 open 全是共享技能或已拍板不动的，见 §11 |
| `loopValue` | 0.7619（105 关 / 80 沉淀） | |

**H 为什么降了 0.0157，而且这个降是假的：**

`H = 0.1667·p̂ + 0.2778·ĉ − 0.1667·d̂ − 0.2778·ê − 0.1111·τ̂`（`tfb`/`f` 缺，权重已归一）。

M2-Q 时 `e = 0`；M2-Z 时 `e = 0.011`，`ê = e/0.2 = 0.055`，贡献 **−0.0153**。
而那条唯一的 `post-release` 记录是 **M2-S「用删功能补覆盖率」（D56）**——它在 `VERIFY` 阶段被发现，
**项目从未上线，不存在「上线后才发现」**。也就是说：

> H 从 0.3626 掉到 0.3469，**全部来自一条被错标了 `found_phase` 的台账记录**。

按本文件一贯的处理方式（保留原始观测 + 标断，不抹平曲线），**没有回头改这条记录**，
而是把它记成 **D76**，并在下一轮统一回填 `found_phase` 后重算。回填后 `e` 应为 0，`H` 应回到 **≈0.3622**。

这件事本身值得单独看：**一个字段填错，能让控制健康度偏 0.0153——占总权重的 4.4%**。
`e` 的权重是 0.2778，是七项里最大的两项之一；而它的数据来源是一个字符串字段。

"""
rep("\n---\n\n## 11. 诚实边界", sec101 + "\n---\n\n## 11. 诚实边界", "sec10.1")

# ---------- 5) §11 度量行重写 ----------
old_m = None
for line in t.split("\n"):
    if line.startswith("| 度量 | `H=0.3061"):
        old_m = line
        break
if old_m is None:
    raise SystemExit("§11 度量行没找到")
new_m = (
    "| 度量 | **`H=0.3469 healthy`**，仍带 `weightRenormalized=true`（`tfb`/`f` 两项缺，权重按五项归一），**只与同口径历史比**；"
    "**这个值的 4.4% 权重被一条错标的 `found_phase` 污染**（`e=0.011` 全来自 D56 那条被标成 `post-release` 的记录，项目未上线），"
    "回填后应为 ≈0.3622，见 §10.1 与 D76；`τ=0.2848h` 是 agent 连续作业的墙钟间隔，**不是团队 MTTR、不与人天基线比**（样本 105 条）；"
    "`e=0.011` 的结构性成因是错标而不是「上线后发现」；`d=4.91` **仍不可重算**（台账 0 条 `at`，窗口不可定，只能 carried）；"
    "`loopValue=0.7619`（105 关 / 80 沉淀）——**修了就忘**仍是最该警惕的数，比 H 更值得看；"
    "台账 **110 条 / 105 闭 / 5 开**，5 条 open 分别是：`关闭问题.py` 不写 `closed_at` 致 τ 结构性不可测、`度量.py` H 不可测时拒 `--write`、"
    "`度量.py` 的 τ 字段名与反方向文案、`sync_publish --mode audit` 的 AUD-7 未过、21 条历史记录无 `found_phase`；"
    "**另 1 条已拍板不动**：`Button` 可挂子（D32）而闸门不拦。此前判断不动他人目录，未修技能本体——D29/D31 用项目侧门禁 + 回填 + `tools/mttr.py` 绕过"
)
t = t.replace(old_m, new_m, 1)

# ---------- 6) §8 补 D76 ----------
d75_tail = "| 基线补 `count: 32`；**加跨字段约束时，所有「单字段独立变体」的基线都要复查** |\n"
if t.count(d75_tail) != 1:
    raise SystemExit("D75 行尾锚点 %d 次" % t.count(d75_tail))
d76 = (
    "| D76 | 台账 `found_phase` **错标**：D56（M2-S 用删功能补覆盖率，`VERIFY` 阶段发现）被写成 `post-release`，"
    "让 `e` 从 0 变成 0.011，进而让 `H` 从 0.3626 掉到 0.3469——**一个字符串字段改动了 4.4% 的权重** | "
    "`记录问题.py` 只在显式设 `CSIV_FOUND_AT` 时写 `found_phase`，而合法值里同时存在 `pre-release`/`post-release`，"
    "填错既不报错也无校验；下游 `度量.py` 把 `post-release` 无条件当「逃逸」计入，没有「项目是否上线」这个前提检查 | "
    "**本轮不改已提交观测**（与 `p` 口径同处置：保留原始值 + 标断，见 §10.1），下一轮统一回填后重算；"
    "沉淀判据方向：**项目未上线时 `e` 必须恒为 0，`post-release` 出现即报红**——`e` 的分母里不该有「不可能发生的阶段」 |\n"
)
t = t.replace(d75_tail, d75_tail + d76, 1)

if crlf:
    t = t.replace("\n", "\r\n")
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(t)
print("ok lines=%d" % t.count("\n"))
