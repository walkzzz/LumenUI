# 规格卡 M2-D：首屏真输入（01_login 从假输入框迁到 TextField）

> 状态：实现中。对应缺陷 D17 的欠账（`01_login` 的「手机号/密码」是 `ListTile` + 未知动词假装的）。
> M2-C 已交付 `TextField` / `text_from` / `lumen_input`，本轮只做「把假货换掉」这一件事。

## 1. 目标（What / Why）

**What**：`01_login` 的 `phone` / `pwd` 两个 `ListTile` 换成 `TextField`，并让首屏能看见「输入进去了」
——`Row { Text "账号：" + Text(text_from: phone) }` 回显手机号。

**Why**：M2-C 交付了受控输入，但唯一的用例屏 `11_form` 是**为验证而造的**，真实语料里的输入框仍是假的。
一个能力只有落到「用户真会打开的第一屏」才算兑现；否则下一个人读语料会以为输入框就该由 `ListTile` 假扮。

## 2. 非目标（本轮明确不做）

- **密码掩码**（`TextField` 没有 `secure` 字段）：不加。加字段要走 CR，且掩码影响文本度量（等宽替代字符），
  在没有文本度量能力前做出来是假象。列为下一段候选。
- **焦点链路**（点框聚焦、光标、`Tab` 顺序）：焦点是第五维状态，独立一段（见 `设计概要.md` §13.1）。
- 校验（手机号必须 11 位、密码至少 8 位）：现在只有 `max_chars` 截断，没有正则/长度校验。
  `hint` 文案继续用来说明规则，不假装已经校验。
- 登录动作的语义（`do_login` 是未知动词，仍然 `handled=false`）：本轮把它换成可执行动词 `hide:hint`，
  只为了让「点得动」这件事在首屏也成立；真正的登录流程不在范围。

## 3. 现行事实与本次变更（delta）

| 项 | 变更前（M2-C 收口） | 本次 |
|---|---|---|
| `01_login` 行数 | 7 | **10** |
| `01_login` 盒数 | 7 | **10** |
| 语料总行数 | 98 | **101** |
| 11 屏总盒数 | 97 | **100** |
| 组件数 / 字段总数 | 21 / 324 | 不变（只用已有 `TextField`，不加字段） |
| API 版本 | 1.6.0 | **不变**（无新导出、无新字段、无新动词） |
| 状态串 | v4 | 不变 |

不变式（不得被破坏）：布局核仍纯函数；`TextField` 几何仍高 44、宽占满内容区；
`text_from` 指向不存在的 id 仍保留声明文本；`lumen_input` 的失败面三条不变。

## 4. 为什么 API 版本不升

`api-contract.json` 描述的是**宿主可依赖的接口**：8 个导出、盒字段、状态串语法、`inputShape`。
本轮只改语料（一份内嵌示例），宿主代码不需要任何改动就能跑——升版本号等于让宿主做一次无意义的重协商。
这一条要写清楚，因为「改了东西就该升版本」是最容易顺手做错的判断。

## 5. 新的 `01_login` 语料（10 行）

```
Column { id: "root", spacing: 16, padding: 24, width: Pct(100) }
Image  { id: "logo", parent_id: "root", src: "asset://logo.png", width: Px(64), height: Px(64), alignment: Center }
Text   { id: "title", parent_id: "root", text: "欢迎回来", size: 24, weight: 600, alignment: Center }
TextField { id: "phone", parent_id: "root", placeholder: "手机号（11 位）", max_chars: 11 }
TextField { id: "pwd", parent_id: "root", placeholder: "密码（至少 8 位）", max_chars: 32 }
Row    { id: "row_echo", parent_id: "root", spacing: 6 }
Text   { id: "echo_label", parent_id: "row_echo", text: "账号：", size: 12 }
Text   { id: "echo_phone", parent_id: "row_echo", text_from: "phone", size: 12 }
Button { id: "submit", parent_id: "root", label: "登录", variant: Primary, on_tap: "hide:hint", enter: FadeIn }
Text   { id: "hint", parent_id: "root", text: "未注册手机号将自动创建账号", size: 12, color: Named("on_surface_variant"), alignment: Center }
```

要点：
- 两个框都给 `max_chars`（11 / 32），所以「输入超限被截断」在首屏就能看见，不必去第 11 屏。
- 回显单独占一行：手机号一填，「账号：」后面立刻出现号码——这是**首屏唯一会因为输入而重排的地方**（ADR-008）。
- `submit` 的 `on_tap` 从 `do_login`（未知动词 → `handled=false`）换成 `hide:hint`：首屏点得动，且状态可回读。
  这是**能力演示**，不是登录实现，`hint` 文案与注释都写清楚。

## 6. 验收判据（写入 `docs/准出判据.md`）

- **E35** 首屏输入可见：`01_login` 里两个框初始都是占位符（`ph=true`），回显为空；`lumen_input` 输入手机号后，
  回显文本等于输入值、且**除回显行外其余盒几何逐字段不变**。
- **E36** 首屏的 `max_chars` 真的生效：11 位手机号截到 11（12 位输入 → 11 位），32 位密码截到 32。
- **E37** 首屏按钮可执行：点 `submit` → `handled=true`、`state=hidden=hint`、盒数 10→9，再点一次仍是 9（幂等）。

## 7. 测试清单（先红后绿）

| 编号 | 层 | 断言 |
|---|---|---|
| S10 | 白盒 | `01_login` 解析后 `phone`/`pwd` 的 kind 是 `TextField`，且两个 `ListTile` 不复存在 |
| S11 | 白盒 | `text_from: phone` 在无值时给出空串（不是占位符文本） |
| A08 | API | `lumen_input(01_login, "", "phone", "13800138000")` → `state=value=phone:13800138000`、回显 label 变成号码 |
| A09 | API | 12 位输入 → 11 位；40 位密码 → 32 位 |
| A10 | API | 点 `submit` → `handled=true`、`state=hidden=hint`、`boxes.length()==9` |
| 门禁 | `check_api.mjs` | 逐行 100/101、11 屏 100 盒；新增第 12 段 12a–12c 覆盖 E35–E37 |

## 8. 风险与回退

- **风险**：盒数/行数变化牵动 `check_api` 的硬编码（98/97）、`T09`（98）、`screens.js`、`contact_sheet.png`、
  `canvas_live.png`。回退方式：`git revert` 单个提交即可，因为本轮不涉及协议与导出，没有兼容性面。
- **风险**：`echo_phone` 空值空串会让「账号：」独占一行。这是**如实呈现空状态**，不是 bug（与 11_form 同款）。
- 回退判据：若 E35 的「其余盒不动」被破坏，说明 `text_from` 影响了整行高度，等于把输入做成了布局输入 → 立即回退。

## 9. 实测结果

实测时间 2026-12-26，全部在本机真跑，命令与原始输出照抄。

| 项 | 期望 | 实测 |
|---|---|---|
| 语料行数 | 101 | 101（`check_api` 逐行闸门 `100/101`） |
| 盒数 | 100 | 100（`TOTAL 屏=11 盒=100`；`layout_01_login.json boxes=10 ph=2`） |
| `moon test` | 96/96 | **96/96**（`Total tests: 96, passed: 96, failed: 0`） |
| `moon test -p cmd/api` | 41/41 | **41/41** |
| 首屏两框 | `TextField` + 占位符 | `PASS 首屏真输入框：phone/pwd 是 TextField（占位符 "手机号（11 位）"），回显为空` |
| 输入可见且不震布局 | 回显随值变长、其余 7 盒不动 | `PASS 首屏输入可见：回显 20→132px，其余 7 盒几何未变` |
| 截断 | 12→11、40→32 码点 | A09 通过（`cmd/api` 41/41 内含） |
| 按钮幂等 | 10→9，再点仍 9 | `PASS 首屏登录按钮：handled=true、10→9 盒、重复点仍是 9（幂等）` |
| 双后端一致 | 11 屏 native==js | `[PASS] 11_form: 10 盒 native == js`，`screens.js` 11 屏 |
| 页面装载 | pages=3 errors=0 | `TOTAL pages=3 errors=0` |
| 全景渲染 | 11 屏、越界 0、盒 100 | Canvas 统计行：`屏数 11 · 越界 0 · 盒合计 100 · API 1.6.0`，现算 11 屏 20.3ms |
| 真浏览器输入 | `?type=phone:13800138000#01_login` | 框内 `13800138000`（深色）、回显「账号：13800138000」、密码框仍灰占位符 |

**与计划的偏差（如实记账）**

1. `moon test` 不是 93 而是 **96**：`foreign_library` 包现在被默认收集（`check_tests.py` 明说「已被默认收集」），
   加上新包的 3 条就落到 96。基线因此写 96/41，不是 93/41。
2. `A10` 首轮真红过一次，但**红的原因是我判据写错**：`count_of(r, "\"id\":")` 把回包头部的 hit `id` 也数了进去
   （`10 != 9`）。改用只数盒表那一段的 `boxes_part(r)` 后绿。判据错不是实现错，记在缺陷账 D22 的副条。
3. `canvas_live.png` 第一次只截出一屏（28KB，图里只有 `01_login`）：`live.html` 是逐屏渐进绘制，
   `--virtual-time-budget=6000` 抢跑。加到 20000 后 172KB / 11 屏齐全。这条坑写进 README。

**未做（本轮明确不做，非遗漏）**

- 密码掩码（需要 CR 加 `secure` 字段 → 牵动 schema/契约/绘制三处，是独立一段）。
- 焦点链路（Tab 跳转、IME 组合态、软键盘）——归宿主，`lumen_input` 只收「输入之后的整串」。
- 真登录校验与跳转：首屏 `submit` 只做 `hide:hint`，是为了让按钮**可执行且可回读**，不是业务流程实现。

