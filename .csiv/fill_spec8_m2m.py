# -*- coding: utf-8 -*-
"""回填 M2-M 规格卡 §8 实测结果。"""
import io

P = r"D:\forMoonbit365\LumenUI\docs\规格卡-M2-M-onchange-enabled.md"
s = io.open(P, encoding="utf-8").read()
OLD = "## 8. 实测结果\n\n（实现完成后回填。）"
assert OLD in s

NEW = """## 8. 实测结果

### 8.1 落地清单

| # | 文件 | 改动 | 结果 |
| --- | --- | --- | --- |
| 1 | `schema/lumen-schema.json` | `Checkbox`/`Switch` 补 `enabled`（KBool） | `fieldsTotal 346 → 348`，`gen_schema.py` 幂等重生成 |
| 2 | `probe/lumen-moon/event.mbt` | `UiState` 加 `disabled`（第六段，排 `checked` 后）；`parse_state` local+分支+七字段返回；`encode_state` 段；`init_disabled`；`init_state` 七字段；`apply_step` 的 `disable`/`enable` 动词；`dispatch` 的 `on_change` 执行 | 编译通过，`UiState` 字面量补 20 处 |
| 3 | `probe/lumen-moon/layout.mbt` | `enabled_of` 从「只 Button」扩到 Button/Checkbox/Switch；`mark_enabled`；`mark_view` 三参→四参 | `mark_view` 九处调用点接线 |
| 4 | `probe/lumen-moon/m2m_wbtest.mbt` | S27 / S27b / S27c / S27d / S27e / S27f / S27g / S27h | 全绿 |
| 5 | `probe/lumen-moon/cmd/api/m2m_wbtest.mbt` | A29 / A30 / A31 / A32 | 全绿 |
| 6 | `tools/check_api.mjs` | 第 21 段 21a–21f；并修 18a/21b/21c/21d 的空指针（E70） | `21 段 RESULT OK` |
| 7 | `schema/api-contract.json` | 1.14.0 → 1.15.0：`note`、`renderShape.state`（v6 段序）、`dispatchShape.state`/`handled`、`dispatchRules` 25 → 29 条 | 与 `API_VERSION` 一致（21f 钉） |
| 8 | `tools/check_tests.py` | 基线 140 → 152、`cmd/api` 57 → 61 | 与实测一致 |
| 9 | `probe/lumen-moon/cmd/api/api.mbt` | `API_VERSION = "1.15.0"`；三处 `mark_view` 加 `st0.disabled` | — |

### 8.2 用例与门禁

- `moon test` **152/152**（140 → 152，新增 8 条 S27 族）；`cmd/api` **61/61**（57 → 61，A29–A32）
- `check_api` **21 段 RESULT OK**（20 → 21）；`check_paint` 12 项红 0（本段无绘制改动）
- 11 屏 **96 盒、0 拒绝**，且 **0 个 `en=false`、0 个 `disabled` 段**（21e）
- `gate.py` **8 道全绿**

### 8.3 变异（`python .csiv\mut_m2m.py <1..7>`）

| 变异 | 结果 | 谁抓的（红行） |
| --- | --- | --- |
| MUT-1 `mark_enabled` 恒 true | CAUGHT | `check_api` 18a `[true,"sub",true,false,"sub","hidden=tip",true]` |
| MUT-2 `mark_enabled` 恒 false | CAUGHT | `check_api` 18b（`handled=false, blocked=true` 的完整回包切片） |
| MUT-3 `init_disabled` 不折声明 | CAUGHT | `check_api` 18a |
| MUT-4 `on_change` 不执行 | CAUGHT | `check_api` 21b `["disabled=submit","checked=agree;disabled=submit",false,true]` |
| MUT-5 `on_change` 用翻转前的状态 | CAUGHT | `check_api` 21b `["disabled=submit","",true,true]` |
| MUT-6 `disable` 不校验 kind | CAUGHT | `moon test` S27c `:104 FAILED: true != false` |
| MUT-7 schema 撤掉 `enabled` | CAUGHT | 修 E70 后 `check_api` 明确红 `FAIL 18a 目标盒 sub 根本不存在（rejected=1）`；修之前是 `TypeError`（红行数 0） |

**7/7 CAUGHT，每条都有明确红行。**

### 8.4 三件记账事（已登记并关闭）

1. **major GATE**：变异脚本被外部 kill 后源码停在变异态，启动无自检。→ `mut_m2m.py` 加 `selfheal()`；判据 **E69**。
2. **major GATE**：`check_api` 18 段在语料被整行拒时解引用 `undefined` 崩溃、红行数 0。→ 18a/21b/21c/21d 全部加空保护并显式 `bad`；判据 **E70**。
3. **minor VERIFY**：21d 把 toggle 语义写成「连点两次不变」；A29/A30 的 `en:true` 计数误判字段定义域（`en` 对每个盒都存在）。→ 判据改为「副作用不漂移」与计数 3；口径补进 **E55 附注**。

### 8.5 度量

`p=0.5`（9/18，本项目最高，口径见 `设计概要.md` §10）· `c=0.98`（49/50，由新沉淀的 `tools/cov_delta.py` 算）· `d=4.91`（69 条，沿用窗口）· `e=0.0`（62/69 可判）· `τ=0.0178`（29 样本）→ **`H=0.2737 healthy`**，`loopValue 0.5968`（62 闭 / 37 沉淀）。

### 8.6 与规格的偏差（诚实记录）

1. **§5.3 原 21d 的判据不可实现**：原写「勾上→`disable`、取消→`enable` 若页面写了两条」，
   但 schema 里 `on_change` 只有**一条**动作串，页面无法按方向写两条。改为「副作用不漂移」。
   若将来要支持方向相关动作，需要改 schema（两个字段），那是另一段的事。
2. **`disabled` 的生效范围**：规格 §3 原写「只 Button」，实现时扩到 Button/Checkbox/Switch——
   因为「勾选同意 → 提交可用」要求开关本身也能被禁用（S27g 的判据需要），
   且 schema 已给两者补了 `enabled`。
3. **`init_disabled` 的判据**（`!bool_field(..., true)`）与 `Box.en` 老口径一致：
   写 `false` 才禁用，不写/写 `true` 都可用。这条在 M2-M 之前只对 Button 生效。
"""
io.open(P, "w", encoding="utf-8", newline="\n").write(s.replace(OLD, NEW, 1))
print("§8 已回填")
