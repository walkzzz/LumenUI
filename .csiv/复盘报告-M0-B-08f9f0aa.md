# 事后复盘报告 · M0-B

- 时间: 2026-12-25T15:00:26Z  档位: M  未关问题: 2（已关闭 9，台账共 11）
- 严重度: 阻塞 0 / 重大 1 / 次要 1 / 建议 0
- 是否阻断自我迭代: 是（存在未关闭的阻塞/重大问题）

| # | 严重度 | 阶段 | 归属 | 摘要 |
|---|--------|------|------|------|
| 1 | major | METRICS | skill | 关闭问题.py 关闭时不写 closed_at，MTTR τ 结构性不可测 |
| 2 | minor | SKILL | skill | sync_publish --mode audit 的 AUD-7 未过：理论覆盖 47/48，GATEEFFECT 未钉住，另有 EFF-001..005 悬空用例 |

## 明细

### ISS-issuesjsonl-122326a0 [major] METRICS

关闭问题.py 关闭时不写 closed_at，MTTR τ 结构性不可测

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-b5f153d4 [minor] SKILL

sync_publish --mode audit 的 AUD-7 未过：理论覆盖 47/48，GATEEFFECT 未钉住，另有 EFF-001..005 悬空用例

```

```
- 来源: issues.jsonl  建议: （无）

## 已关闭（不计入上面统计，列出来供核对）

| # | 严重度 | 阶段 | 摘要 | 处置 |
|---|--------|------|------|------|
| 1 | major | METRICS | 项目未纳入 git，cΔ 无变更集可算，H 结构上不可达 | 已修：D:/forMoonbit365/LumenUI 执行 git init 并做基线提交 d8f17dc（85 文件、工作区干净）；cDelta 采集链（覆盖率报告 + git diff -U0）自下一个变更提交起可产出数值，M0-B  |
| 2 | major | PROTOCOL | 旧口径把 ..DEFAULT_COLUMN 判 E0，导致 02_product_list 整屏无根、画不出 | 已修：parse.mbt 新增 strip_spreads（CR-001/N4），展开按 schema 默认值补齐；由 T07（改写后）与 L14 钉住，02 屏从 0 盒变 9 盒 |
| 3 | minor | SCHEMA | schema 源用 JSON 而非立项书写明的 YAML，无法写注释 | 已处置：规格卡-M0-A §三 ADR-001 记录选型依据（JSON 零依赖）与复评条件；不是缺陷而是决策 |
| 4 | minor | TEST | FK 未派生 Eq/Debug，assert_eq 编译失败导致首轮红灯不是行为红灯 | 已修：给 FK 加 #derive(Eq, Debug)；由 T02（断言 id.k == KStr）钉住，编译期缺派生即红 |
| 5 | minor | LEX | MoonBit String[i] 返回 UInt16 而非 Char，词法层全部改写为码点比较 | 已修：词法层全部改码点比较（is_space/is_word/is_digit 按 32/97/48 判定），由 T05/T06/T15/T16 等解析用例集体钉住；README 与阶段0附录A.7 记录踩坑 |
| 6 | minor | LAYOUT | Row 内 Text 默认撑满可用宽，08_profile 画布溢出到 1008x1303 | 已修：Row 内 Text 改取内在宽度（字数×字号，夹 [20,可用宽]），emit 收显式尺寸；由 L13、L15 钉住（08_profile 1008→360 宽） |
| 7 | minor | TOOLING | cobertura 里是 basename，git diff 是仓库相对路径，cΔ 直接算成不可测 | 已处置：在 .csiv/cov.sh 里给 basename 补 probe/lumen-moon/ 前缀后再算 cΔ，产出 c=0.7402；口径写进规格卡 M0-B §六 |
| 8 | minor | LANG | MoonBit 没有 Array<T> 写法，必须 Array[T]，否则 [3002] | 已修：layout.mbt 全量改 Array[T]；编译错误 [3002] 由 moon test 全绿钉住（37/37） |
| 9 | minor | TOOLING | moon test -enable-coverage 被拒，必须双横线 --enable-coverage | 已处置：改用 --enable-coverage 双横线，生成 .csiv/coverage.xml 并据此算 cΔ；命令写进 cov.sh 可复现 |

### 已关闭明细

#### ISS-issuesjsonl-5adbc597 [major] METRICS（closed）

项目未纳入 git，cΔ 无变更集可算，H 结构上不可达

- 处置: 已修：D:/forMoonbit365/LumenUI 执行 git init 并做基线提交 d8f17dc（85 文件、工作区干净）；cDelta 采集链（覆盖率报告 + git diff -U0）自下一个变更提交起可产出数值，M0-B 的准出判据 E3 强制 --derive-c 必须给数，给不出即 FAIL

#### ISS-issuesjsonl-dc8b3ac2 [major] PROTOCOL（closed）

旧口径把 ..DEFAULT_COLUMN 判 E0，导致 02_product_list 整屏无根、画不出

- 处置: 已修：parse.mbt 新增 strip_spreads（CR-001/N4），展开按 schema 默认值补齐；由 T07（改写后）与 L14 钉住，02 屏从 0 盒变 9 盒

#### ISS-issuesjsonl-bb3610cb [minor] SCHEMA（closed）

schema 源用 JSON 而非立项书写明的 YAML，无法写注释

- 处置: 已处置：规格卡-M0-A §三 ADR-001 记录选型依据（JSON 零依赖）与复评条件；不是缺陷而是决策

#### ISS-issuesjsonl-980eecf4 [minor] TEST（closed）

FK 未派生 Eq/Debug，assert_eq 编译失败导致首轮红灯不是行为红灯

- 处置: 已修：给 FK 加 #derive(Eq, Debug)；由 T02（断言 id.k == KStr）钉住，编译期缺派生即红

#### ISS-issuesjsonl-3bc4d505 [minor] LEX（closed）

MoonBit String[i] 返回 UInt16 而非 Char，词法层全部改写为码点比较

- 处置: 已修：词法层全部改码点比较（is_space/is_word/is_digit 按 32/97/48 判定），由 T05/T06/T15/T16 等解析用例集体钉住；README 与阶段0附录A.7 记录踩坑

#### ISS-issuesjsonl-584f8cd9 [minor] LAYOUT（closed）

Row 内 Text 默认撑满可用宽，08_profile 画布溢出到 1008x1303

- 处置: 已修：Row 内 Text 改取内在宽度（字数×字号，夹 [20,可用宽]），emit 收显式尺寸；由 L13、L15 钉住（08_profile 1008→360 宽）

#### ISS-issuesjsonl-692c84bf [minor] TOOLING（closed）

cobertura 里是 basename，git diff 是仓库相对路径，cΔ 直接算成不可测

- 处置: 已处置：在 .csiv/cov.sh 里给 basename 补 probe/lumen-moon/ 前缀后再算 cΔ，产出 c=0.7402；口径写进规格卡 M0-B §六

#### ISS-issuesjsonl-3f564314 [minor] LANG（closed）

MoonBit 没有 Array<T> 写法，必须 Array[T]，否则 [3002]

- 处置: 已修：layout.mbt 全量改 Array[T]；编译错误 [3002] 由 moon test 全绿钉住（37/37）

#### ISS-issuesjsonl-66384786 [minor] TOOLING（closed）

moon test -enable-coverage 被拒，必须双横线 --enable-coverage

- 处置: 已处置：改用 --enable-coverage 双横线，生成 .csiv/coverage.xml 并据此算 cΔ；命令写进 cov.sh 可复现
