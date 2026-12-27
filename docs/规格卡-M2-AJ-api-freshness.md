# 规格卡 M2-AJ：`lumen_api.js` 副本新鲜度（关 D96）

## §1 起点审计：两张脸对着两份代码，都判绿

同一份 MoonBit 源码在本仓有两个 JS 面：

| 面 | 路径 | 谁读 |
|---|---|---|
| A 面（产物） | `probe/lumen-moon/_build/js/release/build/cmd/api/api.js` | `tools/check_api.mjs` |
| B 面（副本） | `assets/render/lumen_api.js`（A 的拷贝，gitignore） | `tools/check_paint.py`、`tools/canvas_kind.py`、`assets/render/*.html` |

「A → B」这一步散在三处各写一遍：`tools/gate.py` 的 `build_js_artifact()`、`.csiv/mut_mai.py` 的
`rebuild()`、设计概要 §14.2 的人工 `Copy-Item`。**没有任何判据证明两面是同一份。**

### 起点读数（2026-12-27，本机实测）

| 命令 | 读数 |
|---|---|
| `python tools/sync_api.py --check`（新脚本，构建前） | `RESULT OK fresh 561110cb305aa022 10082732B` |
| 同上，构建后 | `RESULT OK fresh 561110cb305aa022 10082732B`（两面当前一致） |
| 把副本追加 18 字节后 → `python tools/check_paint.py` | `TOTAL 107 项，红 0，skip 0`，**rc=0** |
| 同一状态下 `node tools/check_api.mjs` | `RESULT OK`，**rc=0** |
| 同一状态下 `python tools/sync_api.py --check` | `RESULT FAIL stale src=561110cb…10082732B dst=7869d525…10082750B`，rc=3 |

即：**坏状态在场时，两条主力判据链一起说绿**。D96 记的就是这件事；本段给它装判据。

### 危害排序：为什么它排在剩余 7 条 open 之前

D96 是唯一一条「让其他所有判据的结论作废」的缺陷：副本旧了，`check_paint` 的 107 项
全部在对着旧代码判绿，而它的输出看不出任何异常。其余 open 都是「某条判据不够强」，
只有它能让判据本身失效。

## §2 决断（五条，各带弃案）

### 决断 1：拷贝与判据只有一个主人 —— `tools/sync_api.py`

`--apply` 写、`--check` 只读（默认）、`--json` 给消费方。三种结论 `fresh(0) / stale(3) / no-build(4)`。

弃案 A：比对逻辑分别写进 `check_paint.py` 与 `check_api.mjs`。
弃因：同一约束两处实现（规则 13①），两份 sha256 逻辑迟早漂；且 MAJ-6 那种「比 mtime」的
写法一旦在一边出现，另一边不会告诉你。

弃案 B：让 `check_paint` 自己 `shutil.copy2` 后再判（「自愈式判据」）。
弃因：判据不许改被测状态。判据红了还能自己修好，红就永远不会被人看到。

### 决断 2：`P0` 是**前置**判据，不进 `checks` 列表（项数仍 107）

stale 时打印 `[FAIL] P0 …` 与 `TOTAL 107 项 未执行（P0 前置红）` 后直接退 3——副本旧了，
后面 107 项每条都在赌运气，跑了只会产出「看着像证据的东西」。

弃案：把它做成第 108 项。
弃因：① `check_skip.py` 的 S1 基线按 `TOTAL 107 项 / skip 18` 钉着，改项数会把「skip 协议
本身有没有生效」和「副本新不新」两件事混进同一个数字；② stale 时跑完 107 项，输出里会出现
106 个 PASS + 1 个 FAIL，读的人第一眼会以为「只错了一条」。

### 决断 3：`no-build` 记 SKIP，不记 FAIL、也不记 PASS

构建产物不在场时，`check_paint` 打 `[SKIP] P0 …（本轮没看，不是通过…）`，107 项照跑，
`TOTAL` 行尾追加 `；P0 未判定（无构建产物）`，rc 仍由 107 项决定。

弃案 A：判 FAIL（逼人先 build）。
弃因：干净检出（`_build` 天然不在）上单独跑 `check_paint` 会永远红，红灯一多就没人看了（定律 4）。
弃案 B：判 PASS。
弃因：把「没看」记成「通过」，正是 D89 之后整个 skip 协议要消灭的形态。

### 决断 4：`check_api` 的第 38 段只承认「我读的这份 == 她读的那份」

`38a` 消费 `sync_api --check --json` 的结论，不自己算 sha。它回答的是「两张脸的结论可比吗」，
不是「两面新不新」（那是 P0 的问题）。

弃案：让 `check_api` 先 `--apply` 再判（让 38a 永远绿）。
弃因：那样 38a 就不是判据，是一次静默修复；而 `check_api` 的读者会以为「两面一致」是被验证过的事实。

### 决断 5：`gate.py` 与 `mut_mai.py` 的拷贝改为调用 `sync_api --apply`

三处 `shutil.copy2` 收敛成一处。`build_js` 道名、顺序、超时预算都不动。

弃案：保留 `gate.py` 自己的 `shutil.copy2`（「反正效果一样」）。
弃因：效果一样，但「拷到哪、拷得对不对」就有了两个答案源；而 M2-AI 已经吃过一次
「变异脚本自己拷、拷错了没人知道」的亏（D96 的由来）。

## §3 契约与接口变化

**无。** `schema/api-contract.json` 保持 `apiVersion 1.32.0`，`dispatchRules` 49，错误码 8，
盒字段 32，语料 12 屏——本段全部改动在 `tools/` 与 `.csiv/`，不触碰 `cmd/api` 的对外面。
这是本段的硬不变式（§5 的 T7 钉它）。

## §4 实现清单（一处一说）

| 文件 | 改动 |
|---|---|
| `tools/sync_api.py` | **新增**。`probe()` 三态判定、`apply()` 唯一拷贝实现、`main()` 的 `--check/--apply/--json` |
| `tools/check_paint.py` | `main()` 开头插 P0 前置块；`TOTAL` 行尾追加 `{p0_note}` |
| `tools/check_api.mjs` | 顶部加 `execFileSync` 导入；`RESULT` 前加第 38 段（`38a`） |
| `tools/gate.py` | `build_js_artifact()` 的 `shutil.copy2` → `run("build_js", [sys.executable, "tools/sync_api.py", "--apply"], ROOT)` |
| `.csiv/mut_mai.py` | `rebuild()` 里的 `io.open(...).write(...)` → `run([sys.executable, "tools/sync_api.py", "--apply"])` |

## §5 判据（Test List，全部先红）

| # | 判据 | 观测 | 先红证据 |
|---|---|---|---|
| T1 | 副本陈旧必红（同长度改 1 字节） | `check_paint` → `[FAIL] P0`、rc=3；`check_api` → `FAIL 38a`、`RESULT FAIL` | 接线前同一状态下两条都绿（§1 读数表第 3、4 行） |
| T2 | 副本陈旧必红（尾部多 18 字节） | 同上 | 同上（这是起点实测的原形） |
| T3 | 副本不存在必红 | `[FAIL] P0`、rc=3 | 未接线时 `check_paint` 会直接抛 FileNotFoundError（不是判据） |
| T4 | 不可测记 SKIP、不当通过、不打乱项数 | `[SKIP] P0 …`；`TOTAL 107 项，红 0，skip 0；P0 未判定（无构建产物）` | 未接线时无此行，读者无从知道「本轮没看」 |
| T5 | 反向：内容相同、mtime 不同 → 仍 PASS | `[PASS] P0`、rc=0 | 比 mtime 的实现会误红（LIM 之外的 DAJ-5） |
| T6 | 内容不同、mtime 相同 → 仍 FAIL | `[FAIL] P0`、rc=3 | 比 mtime 的实现会误绿（DAJ-6） |
| T7 | 契约零变化 | `apiVersion 1.32.0`、`dispatchRules 49`、盒字段 32、语料 12 屏 | `node tools/check_api.mjs` 的 `TOTAL 屏=12 盒=102` 与 22b/33a 等既有断言 |

## §6 变异（`.csiv/mut_maj.py`）

**口径变更（有意的）**：M2-AG..AI 是「改生产代码 → 判据该红」；本段的被测对象是判据链自己，
「改判据」只会得到假高分。所以改成**注入坏/良状态**，要求判据各自给出正确结论（6 条），
另登记 **2 条可信基局限**（改坏 `sync_api` 的比较逻辑 → P0 漏抓）。

局限不是「修不掉」，而是「判据的仪器就是 `sync_api`」：仪器坏了，任何消费方都读不出真相。
这正是规则 12⑤ 要求写明的三行：结论依赖「`sync_api` 的 sha256 比较是对的」；这条假设是本段
新加的；它失效时**先坏的是 P0 与 38a**。防法不是再造一份判据（那会造出第二份实现），
而是让仪器小到可逐行复核（74 行、只用 `hashlib`）。

## §7 本轮明确不做（各带理由）

1. **不把 `assets/render/lumen_api.js` 纳入 git**：10 MB 构建物，纳入后每次提交都带二进制 diff。
   判据已经能发现「副本旧了」，入库解决的是另一个问题（「副本完全没有」）。
2. **不给 `canvas_kind.py` / 页面加同样的判据**：它们读的是同一份副本，P0 已经覆盖。
   再加就是在同一约束上装第二个判据（规则 13①）。
3. **不改 `check_api.mjs` 让它在 `_build` 缺失时优雅退出**：它现在会直接抛，属于既有行为；
   改它不是本段目标，且会让「check_api 跑了但没有真跑」变得可能。
4. **不修 `check_skip.py` 里 `TOTAL 107` 的字面量**：那是 `parse_total` 的单元用例字符串，
   与真实项数无关；本段项数没变（P0 是前置），改了反而制造无关 diff。

## §8 门禁预期

| 门 | 期望 |
|---|---|
| `moon test` | 305 不变（本段不动 `.mbt`） |
| `check_api` | 255 → **256**（+`38a`），段数 37 → 38 |
| `check_paint` | `TOTAL 107 项` 不变；多一行 `[PASS] P0` |
| `check_skip` | S1 的 `skip 18` 不变（P0 不进 checks） |
| `check_ledger` | 关闭 D96 后 `132/124/8` → 见 §9 |
| `gate.py` | 十道全绿；`build_js` 道的输出改为 `RESULT OK applied …` |

## §9 收口要求

1. D96 关闭，`--resolution` 写明「P0/38a 钉住 + mut_maj 6/6 + 两条 LIM 登记」。
2. 本段若新开问题，必须带「可测的删除触发器 + 过期日」（规则 13④）。
3. 设计过程台账 ≥3 条（本段 `--task-id M2AJ`），`--check` 退 0。
4. 度量、复盘、准出判据（新 E 条）、README（`### M2-AJ`）、设计概要（§13AG）各一节。
5. 验收图四格：P0 三态对照 / 起点假绿实证 / mut_maj 结果 / 门禁十道。
