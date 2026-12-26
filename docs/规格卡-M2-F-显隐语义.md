# 规格卡 M2-F：`show` 的可见性语义（显隐依赖）

> 风险档位：**M**（只改事件执行器与契约语义，不新增字段/导出；但行为可观察，宿主必须知道）
> 前置：M2-E（API 1.7.0，11 屏 100 盒 101 行，`moon test` 100 / `cmd/api` 43）
> 状态：SPECIFY → 待 TDD

## 1. 实验先于规格（本轮真跑出来的事实）

用 `lumen_render` / `lumen_dispatch` 在 `assets/render/lumen_api.js` 上做了三轮实验（`.csiv/exp_show7.mjs`）：

| 操作序列 | 实测 |
|---|---|
| `hide:card` → `show:card` | 盒表完整恢复（`root,card,title,body,…`）、state 回空串、幂等 —— **健康** |
| `toggle:card` 两次 | 盒表与状态都回到初始 —— **健康** |
| `hide:card` 之后 `show:body`（body 的父 card 仍藏） | **`handled=true`，但盒表与 state 一字未变** —— 用户点了「显正文」，什么也没发生，接口却说「处理了」 |
| `show:nowhere`（不存在的 id） | **`handled=true`**，state 原样 —— 目标根本不存在也算「处理成功」 |

前三条是假的：前两版实验里我把子节点的 `parent_id` 写漏了，于是它们成了顶层兄弟、全叠在 `y=0`，
「命中的是 title」而不是按钮。**实验语料本身错了**，得到的是假缺陷。第三版把 `parent_id` 补齐、
并且每次点击都用「当前 state 渲染出的盒」取坐标之后，才拿到上表这组真事实。

## 2. 目标（What / Why）

`handled` 是宿主唯一能拿到的「这一下有没有用」的信号。它现在会为两种「什么也没发生」撒谎：
目标不存在、目标被祖先隐藏。M1-D 立的规矩是「点空或无人接 → handled=false」，
但「有人接、id 有效、视觉无变化」没被归进任何一类，于是成了第三种状态：**静默成功**。

验收（可判定）：
1. `show` 的目标 id 不在 AST 里 → `handled=false`、state 逐字节不变（整串失败，原子性照旧）。
2. `show` 的目标自身没被藏、但**某个祖先**在 `hidden` 里 → 不再是静默成功：把该祖先也从 `hidden` 里去掉，
   使目标**真的可见**（盒表里出现目标与整棵子树），`handled=true`。
3. `show` 的目标未被藏且祖先都可见 → `handled=true`、state 不变（幂等，不写空段）。
4. `hide` 不变（已幂等）；`toggle` 不变（往返已验证）。
5. 上述变化不新增字段、不新增导出，但**行为可观察** → `apiVersion` 1.7.0 → **1.8.0**。

## 3. 非目标

1. 不做「visible_when 条件表达式」（那是数据驱动可见性，另一段）。
2. 不改 `vis` 字段：`vis` 仍然是「滚出视口」的意思，隐藏的盒依然直接从盒表摘掉（现行不变式不动）。
3. 不做「show 只清自己、不管祖先」的 HTML 语义 —— 理由见 §4。
4. 不做逐条祖先诊断码（`diags` 是解析期产物，dispatch 回包没有它）。

## 4. 为什么 `show` 要连带祖先（而不是照抄浏览器）

浏览器的 `el.style.display=''` 不会显示祖先，于是子元素仍然不可见——**这正是「点了没反应」的来源**。
本项目服务的是「AI 生成 UI + 宿主只画」，用户敲的是一个动作串 `show:hint`，其意图是「我要看见它」。
让 `show` 失败（handled=false）也说得通，但它把「怎么才能看见」的推理推给了语料作者，
而语料作者往往就是模型——模型恰恰最不擅长这种跨层级推断。

选「连带祖先」的三个理由：
1. **意图一致**：`show` 之后回头读 `hidden` 段，确实不再含任何挡住它的祖先——状态是自洽的，可回读验证。
2. **不需要新协议面**：不动字段、不动导出，只把语义写清；宿主的代码路径完全一样。
3. **可回退**：连带清祖先最多多显示几块，不会隐藏任何东西（比反向错误便宜得多）。

代价（写明）：一次 `show:body` 可能让一整个面板出现，而不是只出现一行字。这与 `hide` 的「连带整棵子树」
正好互为逆操作——**对称**，这是它比 HTML 语义更适合本项目的核心理由。

## 5. 测试清单（先红后绿）

| 编号 | 层 | 断言 | 预期红灯 |
|---|---|---|---|
| S14 | 白盒（库包） | `apply_action` 直接调用：`show:nowhere`（AST 里没有）→ `handled=false` 且 state 不变；`show:body` 且 `hidden=card` → 返回的 hidden 里没有 `card` | 两条都失败（现状都返回 true / 不动祖先） |
| S15 | 白盒（库包） | 连带只清**挡路的**祖先：`hidden=card,other` + `show:body` → 结果含 `other`，不含 `card`、不含 `body` | 失败（`other` 现状也会被清或不动） |
| A13 | API | `hide:card` 后 `show:body` → `handled=true`、盒表恢复 `card/title/body`、`state` 为空串 | handled=true 但盒表不变 |
| A14 | API | `show:nowhere` → `handled=false`、state 原样；且同一动作串里 `hide:x;show:nowhere` 整串不执行（原子性） | handled=true |
| 门禁 | `check_api.mjs` 第 14 段 | 14a 不存在目标；14b 祖先连带；14c 幂等与往返；14d 版本 1.8.0 一致 | — |

## 6. 风险与回退

- **风险**：`show` 连带祖先会让某些语料「多显示」（例如原本只想露一行）。回退：`git revert` 单提交，
  契约里的 `dispatchRules` 会一起回退，宿主看到的行为变化有版本号兜底。
- **风险**：`show` 目标不存在时改为 `handled=false` 会让「防御性写法」（`hide:a;show:a` 中 a 可能不存在）
  整串失败。判据：**这是对的行为**——M1-D 的原子性就是「宁可整体不执行，也不要执行一半」。
- 回退判据：若 S15 出现「`other` 被清掉」，说明实现把「祖先链」写成了「所有 hidden」，立即回退。

## 7. 诚实边界

- 连带祖先**不是**「显式设计过的可见性模型」，它只是把「点了没反应」这一种坏结果关掉。
  真正的可见性模型（`visible_when`、多状态互斥组、动画过渡）没有做。
- `show` 不会恢复 `selected` / `scroll` / `value`：三者各有自己的段，`show` 只碰 `hidden`。
- 本轮**不测**「show 之后命中链是否重建」——盒表重建已由 A13 的盒 id 序列覆盖。

## 8. 实测结果

**红灯（先写用例，先红）**
- S14 首跑：`m2f_wbtest.mbt:29 FAILED: true is not false`（`show:nowhere` 返回 handled=true）。
- S15 首跑：`"hidden=card,other" != "hidden=other"`（祖先没被清）。
- A13 首跑：`handled` 断言红——但红的原因不是语义，是我用 `center_of`（无状态布局）取坐标，
  再拿 `hidden=card` 的状态去 dispatch，版面已变点偏了。改 `m2f_center(src, hidden, id)` 后转红为真红。

**实现**
- `event.mbt` 新增 `has_node`（目标是否存在）、`blocking_ancestors`（沿 parent 上溯收集在 hidden 里的祖先，带步数兜底防环）。
- `show` 分支：不存在 → `(false, st)`；存在 → 从 hidden 里同时去掉 target 与挡路祖先。
- **`dispatch` 改传完整 AST 给 `apply_action`**：原来传的是 `filter_hidden` 之后的可见树，
  被藏的节点正好全被摘掉，`show` 在它上面问不出任何问题。改完 A12/A17/A19 三条既有用例一度红（见下）。
- `apply_action` 的原子性没动：任何一步 false → 整串回滚，`state` 逐字节不变。

**绿灯**
- `moon test` **104/104**（原 100 + S14/S15 + A13/A14）。
- `moon test -p walkzzz/lumen-moon/cmd/api` **45/45**（原 43 + A13/A14）。
- `check_api.mjs` **14 段** RESULT OK（新增 14a–14d）；11 屏 **100 盒**、逐行 **100/101** 未变。
- `check_pages` pages=3 errors=0；`build_viewer` 11 屏 native==js；`check_tests` 基线 104/45。
- `canvas_live.png` 重拍：11 屏、盒合计 100、页脚 **API 1.8.0**。

**变异检验（判据咬得住吗）**
把 `blocking_ancestors` 里的 `if in_list(hidden, pid)` 临时改成 `if false && …`，重构建后：
`FAIL show 仍是静默成功：…`、`FAIL show 连坐或漏显：…`、`RESULT FAIL errors=2`。还原后 RESULT OK。

**契约**
- `apiVersion` 1.7.0 → **1.8.0**（可观察行为变化，见 §4）。
- `dispatchRules` 19 → **21** 条：新增「show 让目标真的可见」「判定在完整 AST 上做，不在可见树上做」。

**顺带发现（不在本段范围，已登台账 D24）**
重拍 `canvas_live.png` 时看见 `09_tabs` 初始态**三块面板同时可见**：空状态没有任何 panel 在 hidden 里，
而语料只靠每个标签的 `on_tap` 去收敛。根因是 Lumen 没有「初始状态声明」，初始可见性只能默认全显。
这是 M2-A 引入语料时就有的事，直到这次真的看图才发现。
