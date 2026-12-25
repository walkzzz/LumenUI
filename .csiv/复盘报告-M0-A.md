# 事后复盘报告 · M0-A

- 时间: 2026-12-25T14:50:22Z  档位: M  未关问题: 4（已关闭 0，台账共 4）
- 严重度: 阻塞 0 / 重大 1 / 次要 3 / 建议 0
- 是否阻断自我迭代: 是（存在未关闭的阻塞/重大问题）

| # | 严重度 | 阶段 | 归属 | 摘要 |
|---|--------|------|------|------|
| 1 | major | METRICS | project | 项目未纳入 git，cΔ 无变更集可算，H 结构上不可达 |
| 2 | minor | SCHEMA | project | schema 源用 JSON 而非立项书写明的 YAML，无法写注释 |
| 3 | minor | TEST | project | FK 未派生 Eq/Debug，assert_eq 编译失败导致首轮红灯不是行为红灯 |
| 4 | minor | LEX | project | MoonBit String[i] 返回 UInt16 而非 Char，词法层全部改写为码点比较 |

## 明细

### ISS-issuesjsonl-5adbc597 [major] METRICS

项目未纳入 git，cΔ 无变更集可算，H 结构上不可达

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-bb3610cb [minor] SCHEMA

schema 源用 JSON 而非立项书写明的 YAML，无法写注释

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-980eecf4 [minor] TEST

FK 未派生 Eq/Debug，assert_eq 编译失败导致首轮红灯不是行为红灯

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-3bc4d505 [minor] LEX

MoonBit String[i] 返回 UInt16 而非 Char，词法层全部改写为码点比较

```

```
- 来源: issues.jsonl  建议: （无）
