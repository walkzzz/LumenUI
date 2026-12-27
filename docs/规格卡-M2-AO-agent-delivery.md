# 规格卡 M2-AO：把 Lumen 交付成一个 agent 能用的智能体面（MCP + Skills + RAG + Rules + 知识库）

> 契约：**1.34.0 不变**（本段不碰库、不升版；新增的是「交付面」而不是「能力面」）。
> 门禁：新增第 11 道 `check_agent`（10 项）。变异：`mut_mao.py` 六例。

## §1 起点审计：项目已经有多少「可交付的知识」，而 agent 一个都拿不到

| 资产 | 规模 | agent 能不能用 |
| :--- | :--- | :--- |
| `schema/api-contract.json` | 12 个顶层键 / 11 导出 / 49 条 dispatch 规则 / 34 个盒字段 | 能用，但它是**给判据读的**，键值全是长句叙述，agent 读它不知道「我该做什么」 |
| `docs/规格卡-*.md` | **49 份** | 每份都写着「为什么这样决断」，但没有索引，agent 只能全文塞进上下文 |
| `docs/准出判据.md` | E1–**E113** | 同上：它是「验收口径」，不是「怎么写才过」 |
| `probe/lumen-moon/README.md` | 2800+ 行 | 逐段实测记录，信息密度极高、可检索性极差 |
| `设计概要.md` | 4800+ 行 | 同 |
| `lumen_api.js` + MoonBit 编译器 | 11 个纯函数 | **这是最有价值的一块**：agent 只要能调它，就能自己验证自己写的东西对不对——但目前只有门禁在调 |

结论：项目的**能力**已经足够，缺的是**交付形态**。四件事一件都没有：
没有 MCP（agent 无法调用编译器）、没有 Skill（agent 不知道有这些能力）、
没有 RAG（4800 行知识无法按需取用）、没有 Rules（哪条是硬约束、哪条是建议，只有人分得清）。

## §2 决断（六条）

| # | 决断 | 弃案与理由 |
| :--- | :--- | :--- |
| D1 | **一个** MCP server：`agent/mcp/server.mjs`，stdio JSON-RPC 2.0，零依赖 node，**五个工具** | 每个能力一个 server：宿主配置变五份，而它们共享同一个 `api.js` 与同一份契约版本；stdlib HTTP：MCP 的通用形态就是 stdio，HTTP 要另配鉴权与端口 |
| D2 | 五个工具**只转调 MoonBit 编译产物**，一行解析逻辑都不重写 | 在 node 里重写 Markdown/Mermaid 解析：立刻出现两份实现，判据从此只能判「哪份对」，这正是 E103/E109 反复踩的坑 |
| D3 | RAG 用 **BM25 + 中文二元组**，索引是**生成物**（`tools/gen_agent.py`） | 向量检索：要模型与网络，判据会退化成「模型好不好」，不可判、不可复算；纯关键词：中文召回极差（规格卡标题多是「`Tabs` 的段点得动」这种混合串） |
| D4 | Rules 是**生成物**，每条必须带 `source`（契约键 或 `E<n>`），手写只许写「不变量」且同样要带 source | 手写一份 rules.md：与契约立刻分叉，且无法判「它是不是过期了」 |
| D5 | 知识库分两层：**策展层**（3 篇手写，讲「为什么」）+ **派生层**（49 份规格卡与 113 条判据自动切块，讲「做了什么」） | 全派生：agent 拿到的是「某段实测读数」，不知道该干什么；全手写：4800 行不可能手抄，且必然过期 |
| D6 | 判据独立成第 11 道门禁 `check_agent`，不并进已有十道 | 并进 `check_api`：MCP 要真起进程、要 stdio 来回，与「一次 vm 加载」的判据形态不同，混在一起会让 `check_api` 变慢且不可单独定位 |

## §3 MCP 面（`agent/mcp/server.mjs`）

协议：`initialize` / `tools/list` / `tools/call` / `ping`；通知（`notifications/*`）不回包。
`protocolVersion` 回显客户端给的版本，缺省 `2025-06-18`；`serverInfo = {name:"lumen", version:<apiVersion>}`。

| 工具 | 入参 | 出参（`content[0].text` 是 JSON） | 转调 |
| :--- | :--- | :--- | :--- |
| `lumen_compile` | `{source}` | `{apiVersion, boxes, diags}` | `lumen_render` |
| `lumen_compile_markdown` | `{source}` | 同上（`boxes` 的 `kind` 全为 `Rich`） | `lumen_markdown` |
| `lumen_compile_mermaid` | `{source}` | 同上 | `lumen_mermaid` |
| `lumen_compile_chart` | `{spec}`（字符串或对象） | 同上（`kind` 全为 `Chart`） | `lumen_chart` |
| `lumen_lookup` | `{query, k?}` | `{hits:[{id,title,path,score,text}]}` | `agent/kb/index.jsonl` 上的 BM25 |

**一条口径（A7 判它）**：源文本非法是**数据面的失败**，不是**协议面的失败**。
`diags` 里有 `E5`、`boxes` 为空，但**不设 `isError`**——`isError` 只留给「环境坏了」
（`api.js` 缺失、契约版本不符、KB 索引不存在）。理由：宿主对 `isError` 的处理是「工具挂了，重试或换路」，
而「你写的 mermaid 第一行不是 graph」是**可以改的输入**，把它报成工具故障，agent 会去重试而不是去改。

## §4 Rules 面（`agent/rules/lumen.rules.json`，生成物）

结构：`{version, apiVersion, boxFields[34], exports[11], errorCodes[], rules[{id, level, statement, source}]}`。
`level` 只两档：`must`（违反即拒：错误码/结构/整份拒）、`should`（违反不禁，但判据会红：像素口径/层级）。
生成规则：`source` 必须是契约里真实存在的键，或 `E<n>`（`1 ≤ n ≤ 113`）且 `准出判据.md` 里有该标题。
**无 source 的规则不许存在**——它不是规则，是意见。

## §5 知识库（`agent/kb/`）

| 层 | 文件 | 谁写 |
| :--- | :--- | :--- |
| 策展 | `essentials.md`（Lumen 是什么、五层、盒表怎么读）、`authoring.md`（四种输入怎么写、十个常见错）、`verification.md`（三层判据、E 编号怎么用、LIM 是什么） | 人（本段） |
| 派生 | `index.jsonl`（块：`{id,title,path,kind,text}`，`kind ∈ spec/judge/essential`） | `tools/gen_agent.py --rebuild` |

切块口径：规格卡按 `## §n` 二级标题切；准出判据按 `### E<n>` 切；策展篇按 `## ` 切。
块 id 稳定（`spec:<文件名>#<§n>` / `judge:E<n>` / `essential:<文件名>#<n>`），重建不许改 id——
检索结果要能被人顺着 id 回去核对原文。

## §6 判据（`tools/check_agent.py`，10 项）

| 项 | 判什么 | 防的假绿 |
| :--- | :--- | :--- |
| A1 | `initialize` 回 `protocolVersion` + `serverInfo.version == 契约 apiVersion` + `capabilities.tools` | server 起得来但没握手信息（宿主连不上还以为通了） |
| A2 | `tools/list` 恰好 5 个；每个有 `name/description/inputSchema`；`type == "object"`；**`required` 恰好等于该工具的真入参**（source×3 / spec / query）且元素在 `properties` 里 | 工具列出来了但参数不可用；`required: []` 让宿主不知道必填什么（MAO-1 实测从旧判据漏过去，见 B4） |
| A3 | `lumen_compile` 对语料第 1 屏：盒数 == 直调 `lumen_layout` 的盒数，且**逐盒 id 序列相同** | MCP 侧另写了一遍（数量对上、顺序不同也会被这一条抓） |
| A4 | `lumen_compile_markdown`：22 盒，`boxes[0].role == "md_page"` | 画布盒没落第一个（M2-AN 的真实 bug） |
| A5 | `lumen_compile_mermaid`：33 盒，`mm_node_rect` 恰 3 个 | 形状分支没走 |
| A6 | `lumen_compile_chart`：8 `bar` + 8 `labelX`；**不判总盒数**（总盒随 grid 数变，钉死等于钉死常数） | 图表工具走了别的样本；或判据自己咬了一个与语义无关的常数（E91） |
| A7 | 非法源**两条入口都验**：mermaid（`flowchart TD`）→ `boxes` 空 + `E5`；图表（x/y 长度不等）→ `boxes` 空 + `E4`；两者**`isError` 都未设** | 把「输入错」报成「工具坏」；或只验一个入口就假定另一条自动守规矩（B5） |
| A8 | `rules`：`boxFields` == 契约 34 序列、`exports` == 11、`errorCodes` 非空、每条 `source` 可解析、`must` 条数 ≥ 6 | 规则集与契约分叉 / 写了一堆没出处的意见 |
| A9 | KB 覆盖：49 份规格卡各 ≥1 块、39 条 `### E` 各 ≥1 块、策展 ≥6 块；检索：10 个固定 query **首位 ∈ 期望集**且**top3 里还有一个非 `term` 的期望块**（≥8/10） | 索引建了但检不出；或把答案抄进术语表让首位全绿——那判的是抄写，不是检索（B6） |
| A10 | Skill：`SKILL.md` 里反引号路径全部存在；工具名 ⊆ `tools/list`；`E<n>` 在**判据标题 ∪ 错误码集**里（区间写法 `E1–E113` 先剔除再扫） | 文档指向不存在的文件（下一个人照着做会撞墙）；或把错误码当判据编号误报断链（B7） |

### §6.1 实现偏差与观测增补（实现期实测，逐条可复现）

| 编号 | 规格卡原话 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | 未写 `lumen_layout` 的返回形状 | `lumen_layout` 返回**盒数组本身**（`JSON.parse` 后是 `Array`），`lumen_render` 才是 `{boxes, diags}`；oracle 第一版按 `{boxes}` 取，`r.boxes` 直接 `undefined` | oracle 两种形状都接（`Array.isArray(r) ? r : r.boxes`），注释写清「谁返回什么」 |
| B2 | §3 只说「五个工具」，未写各自入参名 | `lumen_compile_chart` 的必填入参是 **`spec`**，其余四个是 `source`；判据第一版统一传 `source`，A6 报 `-32602 缺参数：spec` | 判据侧 `src_tool(..., arg="spec")`；A2 钉死「`required` 恰好等于各工具真入参」 |
| B3 | §5 写「判据块 id = `judge:E<n>`」 | 生成器第一版按序号切，产出 `judge#32` 一类的 id | 生成器改为 `id_from_title=r"^(E[0-9]+[a-z]?)"`；重建后 39 条全部 `judge:E<n>`，`gen_agent --check` 仍 `RESULT OK` |
| B4 | A2 原文只要求「`required` 是数组且元素在 `properties` 里」 | 变异 MAO-1 把 `required` 删成 `[]`，A2 **仍全绿**——子集关系对空集恒成立 | A2 加硬为「恰好等于真入参」；改后 MAO-1 `exit=3 red=A2` |
| B5 | A7 只写「非法源：`boxes` 空 + `E5` + 未设 `isError`」 | ① 只验 mermaid，markdown / 图表两条入口无人看着；② 变异 MAO-3 第一版改的是 markdown 的 `run`，而 A7 走 mermaid——**变异打空**，报 MISS 但判据无错 | A7 扩成两条入口（mermaid→E5 / chart→E4）；MAO-3 锚点改到 mermaid 的 `run`；改后 `exit=3 red=A7` |
| B6 | D3「BM25 + 中文二元组」，A9「首位命中 ∈ 期望集（≥8/10）」 | 首跑 **2/10**。真因两类：① 问法与原文用词不一致（问「三态」，原文写「不可测必须与失败分开报」）；② BM25 长度偏置让短块（§9 收口）压过主题块（§3 MCP 面） | ① 引入**受控术语表** `agent/kb/terms.json`（23 条：术语→别名→定义→相关块），生成 `term:<slug>` 块；② 标题命中加 `0.6×idf`（BM25F field boost）；③ 首位是 term 块时按 `refs` **一跳展开**。改后 10/10。**防伪**：A9b 追加「top3 必须有一个非 term 的期望块」，否则「把答案抄进词表」就能全绿 |
| B7 | A10「提到的 `E<n>` 都真实存在」 | Skill 写「E1–E113」这种**区间**，`E1` 被当成单点引用误报断链；且 `E4`/`E5` 是**错误码**不是判据编号 | 先剔除区间写法再扫；`E` 编号校验集改为「判据标题 ∪ 错误码集」 |

**变量口径增补**（D3 的实现细化，不改决断）：术语表是**手写源**（`terms.json`），术语块是**生成物**；
术语块的 `refs` 在生成期校验「指向的块真实存在」，指不到直接 `SystemExit`，不许产出半成品。

## §7 变异（`mut_mao.py`）

| 用例 | 改法 | 期望 |
| :--- | :--- | :--- |
| MAO-1 | 工具 schema 删掉 `required` | A2 红 |
| MAO-2 | `lumen_compile_markdown` 只回前 15 盒（`boxes.slice(0,15)`） | A4 红 |
| MAO-3 | `lumen_compile_mermaid` 遇 `E5` 抛异常（把数据面失败说成工具故障） | A7 红 |
| MAO-4 | `rules.boxFields` 少一个字段 | A8 红 |
| MAO-5 | KB 索引去掉 `judge` 类 | A9 红 |
| MAO-6 | **合法**：`lumen_lookup` 的 `k` 上限 20 → 25 | 全绿（判据不咬与语义无关的常数） |

## §8 本段不做

- 不做 HTTP/SSE 传输（stdio 是 MCP 的通用形态；HTTP 要在宿主侧另配鉴权与端口）；
- 不做向量检索与 rerank（D3）；
- 不做写入类工具（MCP 只读：编译与检索，不改仓库文件）；
- 不做多语言 Skill（中文一份，与项目文档同语）；
- 不把 `design`/`docs` 全量塞进索引（只切 `## §`、`### E`、`## ` 三级标题，避免「一段一块」把上下文打满）。

## §9 收口

1. `check_agent` 10 项，接入 `gate.py` 第 11 道；
2. 契约零变化（仍 1.34.0 / 34 / 49），**按 §14.4 第 2 条「只加判据不升版」——但本次例外**：
   MCP 的 `serverInfo.version` 引用契约版本，工具清单本身是新的对外接口，故在 README 记为「交付面 v1」，
   不升 `apiVersion`（`apiVersion` 是**库**的版本，不是交付面的版本）；
3. 台账：本段预计 0 新开（若实现期出现偏差则按 E105 逐条留痕）。
