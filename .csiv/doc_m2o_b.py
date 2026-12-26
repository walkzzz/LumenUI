# -*- coding: utf-8 -*-
"""M2-O 文档 B：现状快照纠漂 + §13L + 准出判据 E75/E76。"""
import io

ROOT = r"D:\forMoonbit365\LumenUI"

# ---------- 1. §10 的「现状快照」原来是 1.14.0 / 346 字段 / 21 条 rules / E1–E67 ----------
P = ROOT + r"\设计概要.md"
s = io.open(P, encoding="utf-8").read()
pairs = [
    ("字段契约唯一事实源（**21 组件 / 346 字段**",
     "字段契约唯一事实源（**21 组件 / 348 字段**", "字段数"),
    ("`schema\\api-contract.json` | 接口契约：`apiVersion 1.14.0`",
     "`schema\\api-contract.json` | 接口契约：`apiVersion 1.17.0`", "契约版本"),
    ("**21 条** `dispatchRules`", "**32 条** `dispatchRules`", "rules 数"),
    ("| `docs\\` | 12 份规格卡 + 准出判据（E1–E67） |",
     "| `docs\\` | 13 份规格卡 + 准出判据（E1–E76） |", "docs 数"),
    ("证据图（含 `selgroup_accept.png`、`enabled_accept.png`、`checked_accept.png`）",
     "证据图（含 `selgroup_accept.png`、`enabled_accept.png`、`checked_accept.png`、`tone_accept.png`、`progress_state_accept.png`、`onchange_state_accept.png`）", "证据图"),
]
for old, new, tag in pairs:
    assert old in s, f"锚点未命中：{tag}"
    s = s.replace(old, new, 1)
    print("ok", tag)

# 快照下面补一句「这行是最后一次对齐的时刻」
old_note = "| `.csiv\\` | 台账 `issues.jsonl`"
assert old_note in s
s = s.replace(old_note,
              "| `.csiv\\` | 台账 `issues.jsonl`", 1)

# §13L
BLOCK = """
### 13L M2-O 已落地：`tone4` 从「闸门严查、谁也没读」到「真上色」，顺带关掉三个判据缺口

起点实验（`.csiv/exp_m2o.mjs`）三事实：

| 事实 | 证据 |
| --- | --- |
| `ProgressBar` 五种 `tone` 写法盒表**逐字节相同** | `[B] 五种写法去重后盒表数 = 1` |
| `Badge` 同上 | 同上 |
| `tone` 产物恒空串 | `tone 产物="(空串)"` ×10 |
| 闸门却严格校验这两个字段 | `tone: Danger2` / `tone: danger` 均 `rejected=1`，报错还列出可选值 |

**这是「收了却没人执行」的第五例，而且是最隐蔽的一例**：产物字段就叫 `tone`，
和 Button 的产物同名，任何人看盒表都会以为 tone 早就通了——而 `tone_of` 第一行是
`kind != "Button" → ""`。前四例（动作声明、`enabled`、`on_change`、`value`）都要么缺状态段、
要么缺绘制路径；这一例**只缺中间那一跳**：字段有、闸门管、颜色常量也在，
就是没人把声明读出来。

四个决定：

1. **产物 `tone` 是颜色角色，不是声明枚举**（守 ADR-008）。角色集 = `variant4 ∪ tone4`
   = `primary/secondary/ghost/neutral/warning/danger`。两套声明枚举值域不同
   （`variant4` 有 Secondary/Ghost 没有 Neutral/Warning，`tone4` 反过来），
   **合并成一个词表就是这一层的意义**：绘制层拿到的是「这是警示色」，不是「用户写了 Warning」。
2. **越域由闸门挡，所以不写越域校验**。`Button { tone: … }` → `E1a: Button 无字段 tone`；
   `Badge { variant: … }` → 同样 `E1a`。闸门已拒的写法，在 `tone_of` 里再判断一次就是永不执行的空话
   （与 M2-H 删掉 `to_lower()` 同一条理由）。
3. **缺省必须等于改动前的像素**：ProgressBar 缺省 `primary`（原来填充恒蓝）、Badge 缺省 `danger`
   （原来底色恒 `#ef4444`）。否则「引入 tone」会顺手改掉每一屏的颜色，而这改动没有任何人要求。
4. **ProgressBar 的槽恒灰**。灰的意思是「未填充」，不是「中性」——`tone: Neutral` 若把整条刷灰，
   进度就看不见了。这是本段最容易做错的一处，MUT-9 专钉它。

**顺带关掉三个判据缺口**（这才是本段最值钱的部分，都不在规格卡的计划里，是施工时撞出来的）：

- **`DEFAULT_MIN_TESTS` 实际停在 148，而多轮记录都写「基线 161」**。148 ≤ 165，所以门禁一直绿——
  等于**删掉 13 个用例也不会红**。这是最坏的一类：闸门看起来在，实际有 13 个用例的余量。
  该类缺口的共同点是「改的时候替换没命中，但总结照写成功」，所以判据纪律补一条：
  **声称更新基线，必须附改完后的实测输出行**。
- **schema 的 `default` 原来只是文档**。给 `Badge.tone`/`ProgressBar.tone` 写了 `default` 后跑
  `gen_schema.py`：`generatedSha256` **一字未变**——`default` 既不进生成代码、也没有运行时消费者。
  真正决定缺省的是 `tone_of` 里那几个 `else`。处置：新增门禁 **23e**，读 schema 的 `default`
  与盒表实测缺省逐组件比对，对不上就红。**这是目前唯一让 `default` 具备约束力的东西。**
  延伸缺口（未做）：所有 `*_field(key, 缺省)` 的硬编码缺省与 schema `default` 之间都没有自动一致性检查，23e 只覆盖 tone 一处。
- **A38 的错误码凭记忆选**：断言 `E1b`，实际是 `E1a`（`E1a` = 组件没这个字段，`E1b` = 字段有但值非法）。
  错误码也是判据的一部分：写错码的断言，在实现正确时也会红、在实现错误时也可能绿。

**canvas 侧的缺口这次是提前登记的**：`tone` 仍没有像素级判据，只有 23i/23j 源码审计（弱判据，
改个变量名就能骗过）与 23f（两侧色表逐值比对）。与 M2-N 的 canvas 缺口同源，一起留给「两侧渲染一致性」。
"""
if "### 13L M2-O 已落地" not in s:
    s = s.rstrip() + "\n" + BLOCK
    print("§13L 已加")

io.open(P, "w", encoding="utf-8", newline="\n").write(s)

# ---------- 2. 准出判据 E75 / E76 ----------
Q = ROOT + r"\docs\准出判据.md"
t = io.open(Q, encoding="utf-8").read()
E = """
### E75 schema 的 `default` 必须有门禁断言，否则它只是注释

**是什么**：`schema/lumen-schema.json` 里每个字段的 `default`，必须有门禁把它与**运行时实测缺省**
逐项比对（本项目：门禁 23e 比 `ProgressBar.tone→primary`、`Badge.tone→danger`），对不上即红。

**为什么**：M2-O 实测发现 `default` 既不进 `gen_schema.py` 的产物（加 `default` 后
`generatedSha256` 一字未变），也没有任何运行时消费者——真正决定缺省的是 MoonBit 里
`*_field(key, 缺省)` 的硬编码。**写在 schema 里不等于有约束力**：两边各改各的不会红，
任何门禁都不会发现。`default` 唯一能成为契约的办法，是有一条判据盯着它。

**怎么算违反**：往 schema 加/改 `default`，但没有对应的门禁断言；或门禁断言的是
「盒表缺省 == 另一个常量」而不是「== schema 的 default」。

**已知未覆盖**：`size`/`radius`/`spacing` 等大量字段的硬编码缺省与 schema `default` 之间
仍无自动一致性检查（23e 只覆盖 `tone`）。这是一条家族性缺口，不是单点。

### E76 颜色角色由绘制层独占，声明枚举不得进入绘制层

**是什么**：盒里的 `tone` 是**颜色角色**（`primary/secondary/ghost/neutral/warning/danger`），
不是声明枚举（`variant4`/`tone4`）。两侧绘制脚本（`lumen_canvas.js`、`paint_layout.py`）
里不得出现声明枚举的大写拼写（`'Secondary'`/`'Ghost'`/`'Neutral'`/`'Warning'`），
也不得出现 `variant` 这类声明字段名。门禁 23h 用源码审计执行这一条（弱判据）。

**为什么**：ADR-008 那条边界（声明归声明、绘制归绘制）一旦破，绘制层就开始理解组件语义，
下一个组件加进来时映射关系会散到两侧各写一遍，同源就退化成巧合。角色词表是这条边界的**接口**。

**怎么算违反**：绘制分支里出现声明枚举字面量、或按 `variant` 分支；或新增组件时绕过
`tone_of` 直接在绘制层读声明字段。

**注意它与「越域不校验」不矛盾**：越域（`Button { tone: … }`）由语法闸门 `E1a` 整行拒，
所以 `tone_of` 收不到跨域值，不必再写一遍校验——这与 E76 管的是两件事：
E76 管「绘制层认什么词」，闸门管「声明能不能进来」。
"""
if "### E76 " not in t:
    t = t.rstrip() + "\n" + E
    print("E75/E76 已加")
else:
    print("E75/E76 已存在")
io.open(Q, "w", encoding="utf-8", newline="\n").write(t)
