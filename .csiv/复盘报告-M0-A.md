# 事后复盘报告 · M0-A

- 时间: 2026-12-25T14:53:37Z  档位: M  未关问题: 1（已关闭 4，台账共 5）
- 严重度: 阻塞 0 / 重大 0 / 次要 1 / 建议 0
- 是否阻断自我迭代: 否

| # | 严重度 | 阶段 | 归属 | 摘要 |
|---|--------|------|------|------|
| 1 | minor | SKILL | skill | sync_publish --mode audit 的 AUD-7 未过：理论覆盖 47/48，GATEEFFECT 未钉住，另有 EFF-001..005 悬空用例 |

## 明细

### ISS-issuesjsonl-b5f153d4 [minor] SKILL

sync_publish --mode audit 的 AUD-7 未过：理论覆盖 47/48，GATEEFFECT 未钉住，另有 EFF-001..005 悬空用例

```

```
- 来源: issues.jsonl  建议: （无）

## 已关闭（不计入上面统计，列出来供核对）

| # | 严重度 | 阶段 | 摘要 | 处置 |
|---|--------|------|------|------|
| 1 | major | METRICS | 项目未纳入 git，cΔ 无变更集可算，H 结构上不可达 | 已修：D:/forMoonbit365/LumenUI 执行 git init 并做基线提交 d8f17dc（85 文件、工作区干净）；cDelta 采集链（覆盖率报告 + git diff -U0）自下一个变更提交起可产出数值，M0-B  |
| 2 | minor | SCHEMA | schema 源用 JSON 而非立项书写明的 YAML，无法写注释 | 已处置：规格卡-M0-A §三 ADR-001 记录选型依据（JSON 零依赖）与复评条件；不是缺陷而是决策 |
| 3 | minor | TEST | FK 未派生 Eq/Debug，assert_eq 编译失败导致首轮红灯不是行为红灯 | 已修：给 FK 加 #derive(Eq, Debug)；由 T02（断言 id.k == KStr）钉住，编译期缺派生即红 |
| 4 | minor | LEX | MoonBit String[i] 返回 UInt16 而非 Char，词法层全部改写为码点比较 | 已修：词法层全部改码点比较（is_space/is_word/is_digit 按 32/97/48 判定），由 T05/T06/T15/T16 等解析用例集体钉住；README 与阶段0附录A.7 记录踩坑 |

### 已关闭明细

#### ISS-issuesjsonl-5adbc597 [major] METRICS（closed）

项目未纳入 git，cΔ 无变更集可算，H 结构上不可达

- 处置: 已修：D:/forMoonbit365/LumenUI 执行 git init 并做基线提交 d8f17dc（85 文件、工作区干净）；cDelta 采集链（覆盖率报告 + git diff -U0）自下一个变更提交起可产出数值，M0-B 的准出判据 E3 强制 --derive-c 必须给数，给不出即 FAIL

#### ISS-issuesjsonl-bb3610cb [minor] SCHEMA（closed）

schema 源用 JSON 而非立项书写明的 YAML，无法写注释

- 处置: 已处置：规格卡-M0-A §三 ADR-001 记录选型依据（JSON 零依赖）与复评条件；不是缺陷而是决策

#### ISS-issuesjsonl-980eecf4 [minor] TEST（closed）

FK 未派生 Eq/Debug，assert_eq 编译失败导致首轮红灯不是行为红灯

- 处置: 已修：给 FK 加 #derive(Eq, Debug)；由 T02（断言 id.k == KStr）钉住，编译期缺派生即红

#### ISS-issuesjsonl-3bc4d505 [minor] LEX（closed）

MoonBit String[i] 返回 UInt16 而非 Char，词法层全部改写为码点比较

- 处置: 已修：词法层全部改码点比较（is_space/is_word/is_digit 按 32/97/48 判定），由 T05/T06/T15/T16 等解析用例集体钉住；README 与阶段0附录A.7 记录踩坑
