# 事后复盘报告 · M2B

- 时间: 2026-12-26T02:17:07Z  档位: M  未关问题: 4（已关闭 27，台账共 31）
- 严重度: 阻塞 0 / 重大 2 / 次要 2 / 建议 0
- 是否阻断自我迭代: 是（存在未关闭的阻塞/重大问题）

| # | 严重度 | 阶段 | 归属 | 摘要 |
|---|--------|------|------|------|
| 1 | major | METRICS | skill | 关闭问题.py 关闭时不写 closed_at，MTTR τ 结构性不可测 |
| 2 | major | METRICS | skill | 度量.py 在 H 不可测（status=insufficient-data）时拒绝 --write：metrics.json 的 history 恒为空，趋势与 H 无法回溯 |
| 3 | minor | SKILL | skill | sync_publish --mode audit 的 AUD-7 未过：理论覆盖 47/48，GATEEFFECT 未钉住，另有 EFF-001..005 悬空用例 |
| 4 | minor | METRICS | project | 台账 21 条历史记录无 found_phase，逃逸率 e 只能给 ePartial 不许驱动 H（本轮新增 2 条已带 pre-release） |

## 明细

### ISS-issuesjsonl-122326a0 [major] METRICS

关闭问题.py 关闭时不写 closed_at，MTTR τ 结构性不可测

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-ae392105 [major] METRICS

度量.py 在 H 不可测（status=insufficient-data）时拒绝 --write：metrics.json 的 history 恒为空，趋势与 H 无法回溯

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-b5f153d4 [minor] SKILL

sync_publish --mode audit 的 AUD-7 未过：理论覆盖 47/48，GATEEFFECT 未钉住，另有 EFF-001..005 悬空用例

```

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-5c29fff0 [minor] METRICS

台账 21 条历史记录无 found_phase，逃逸率 e 只能给 ePartial 不许驱动 H（本轮新增 2 条已带 pre-release）

```

```
- 来源: issues.jsonl  建议: （无）

## 已关闭（不计入上面统计，列出来供核对）

| # | 严重度 | 阶段 | 摘要 | 处置 |
|---|--------|------|------|------|
| 1 | major | METRICS | 项目未纳入 git，cΔ 无变更集可算，H 结构上不可达 | 已修：D:/forMoonbit365/LumenUI 执行 git init 并做基线提交 d8f17dc（85 文件、工作区干净）；cDelta 采集链（覆盖率报告 + git diff -U0）自下一个变更提交起可产出数值，M0-B  |
| 2 | major | PROTOCOL | 旧口径把 ..DEFAULT_COLUMN 判 E0，导致 02_product_list 整屏无根、画不出 | 已修：parse.mbt 新增 strip_spreads（CR-001/N4），展开按 schema 默认值补齐；由 T07（改写后）与 L14 钉住，02 屏从 0 盒变 9 盒 |
| 3 | major | LAYOUT | Row 的自动高度算成了子宽累加，03_detail 被撑到 360x968 | 已修：sizeof 的 Row 分支改为 max(child h)+2pad+title_h；由 L18（Row 自动高度取最高子节点）钉住，03_detail 968→466 |
| 4 | major | M1-A | moon test 默认不收集 foreign_library 包的测试，cmd/api 的 A01-A04 静默漏跑 | 新增门禁 tools/check_tests.py：默认包集 0 失败且用例数≥48 基线、cmd/api 必须能被 -p 跑起且≥4、含测试的包全部登记；正反双向验证（临时摘掉 api_wbtest.mbt 时 rc=2，恢复后 rc=0 |
| 5 | major | M+B | 宿主用 lumen_layout+lumen_check 两次跨界取数，且接口无版本号：产物与页面版本错配时只会安静画出错几何，无检出力 | 已修：cmd/api 增 lumen_version()+lumen_render()（一次回包带 version/mounted/rejected/deferred/boxes/diags），live.js/play.js 全部改单次调用 |
| 6 | major | M+C | hit_path 用「矩形包含」推祖先：重叠兄弟被当成祖先，05_dialog 给出 root/bg/confirm/row2/acts/ok 假链 | 已修：Box 增声明 parent（layout_json 同步输出），hit_path 沿 parent 回溯再反转；A06 断言 (60,70) 命中 ok 且 path 自洽；check_api 第 7 段「每屏最深盒中心均命中同深度 |
| 7 | major | M+D | on_tap 原只挂在 Button/ListTile 上，容器一律 E1a 拒绝：冒泡这条路在真实 schema 下走不通 | 已修并沉淀：schema 的 on_tap 进入 common（CR-003），check_api 第 8 段用「容器 on_tap 可执行」的 A10 用例钉住冒泡（handler=acts），逐行闸门 62/63 与 8 屏 62 盒均 |
| 8 | major | M2-A | 两段式采集覆盖率会读陈旧计数，静默产出残缺 coverage.xml（event.mbt 整类缺失，cΔ 假低 0.67） | 已修：.csiv/cov_m2a.sh 每段前 rm -f _build/moonbit_coverage_*.txt，两段各出 xml，tools/merge_coverage.py 按行取或并规范化路径；同一份代码 cΔ 由 0.666 |
| 9 | major | M2-B | ScrollView 在 schema 里没有 padding 字段，语料写 padding:0 被 E1a 拒导致整屏挂不上 | 已修：CR-005 给 ScrollView 补 padding 字段（KInt 0-96，默认 0），fieldsTotal 306→307，schema_gen 重生成；门禁 node tools/check_api.mjs 10 屏  |
| 10 | major | M2-B | hit_test 没按 clip 求交，滚出视口的半行压住下面的兄弟盒；lumen_hittest 还漏过一次 apply_scroll | 已修：hit_test 对带 clip 的盒先与裁剪祖先求交再判包含；lumen_hittest 补 apply_scroll；用例 B07 钉住（tap 60,122 -> go，旧实现为 c），门禁 tools/check_api.mj |
| 11 | minor | SCHEMA | schema 源用 JSON 而非立项书写明的 YAML，无法写注释 | 已处置：规格卡-M0-A §三 ADR-001 记录选型依据（JSON 零依赖）与复评条件；不是缺陷而是决策 |
| 12 | minor | TEST | FK 未派生 Eq/Debug，assert_eq 编译失败导致首轮红灯不是行为红灯 | 已修：给 FK 加 #derive(Eq, Debug)；由 T02（断言 id.k == KStr）钉住，编译期缺派生即红 |
| 13 | minor | LEX | MoonBit String[i] 返回 UInt16 而非 Char，词法层全部改写为码点比较 | 已修：词法层全部改码点比较（is_space/is_word/is_digit 按 32/97/48 判定），由 T05/T06/T15/T16 等解析用例集体钉住；README 与阶段0附录A.7 记录踩坑 |
| 14 | minor | LAYOUT | Row 内 Text 默认撑满可用宽，08_profile 画布溢出到 1008x1303 | 已修：Row 内 Text 改取内在宽度（字数×字号，夹 [20,可用宽]），emit 收显式尺寸；由 L13、L15 钉住（08_profile 1008→360 宽） |
| 15 | minor | TOOLING | cobertura 里是 basename，git diff 是仓库相对路径，cΔ 直接算成不可测 | 已处置：在 .csiv/cov.sh 里给 basename 补 probe/lumen-moon/ 前缀后再算 cΔ，产出 c=0.7402；口径写进规格卡 M0-B §六 |
| 16 | minor | LANG | MoonBit 没有 Array<T> 写法，必须 Array[T]，否则 [3002] | 已修：layout.mbt 全量改 Array[T]；编译错误 [3002] 由 moon test 全绿钉住（37/37） |
| 17 | minor | TOOLING | moon test -enable-coverage 被拒，必须双横线 --enable-coverage | 已处置：改用 --enable-coverage 双横线，生成 .csiv/coverage.xml 并据此算 cΔ；命令写进 cov.sh 可复现 |
| 18 | minor | LAYOUT | Dialog 子内容从内容区顶部开始，按钮压住标题文字 | 已修：新增 title_h_of，Dialog 有标题时内容区下移 30；由 L19 钉住，05_dialog 标题不再被按钮压住 |
| 19 | minor | TOOLS | 内置浏览器标签页 viewport=0x0，screenshot 报 BUA page viewport unavailable | 已处置：取证改用 Chrome --headless=new --screenshot，命令写入 M0-C 段与 README，可复现 |
| 20 | minor | M0-D | 抽出 lumen_canvas.js 后 viewer.html 漏引该脚本，离线页白屏 | viewer.html 补引 lumen_canvas.js 并置于 viewer.js 之前，canvas_8screens.png 复核 8 屏/62 盒/越界 0 |
| 21 | minor | M0-D | 页面内运行靠劫持 console.log 取结果，非稳定接口 | M1-A 已给布局核装上导出符号：cmd/api 以 foreign_library + options(link js iife) 导出 lumen_layout/lumen_check/lumen_corpus，页面改调 window. |
| 22 | minor | M0-D | Dialog 覆盖层尺寸未定：宽撑满全屏、高与画布差 14px | CR-002/B13：Dialog 宽=min(父宽,max_width 缺省 320)，在 Stack 内水平+竖直居中；L20 用例钉住（含窄父级反向）；05 屏由 360x122@(0,0) 改为 320x122@(20,7)，moo |
| 23 | minor | M1-A | js 导出默认 esm 格式在 file:// 下被 CORS 拦，页面无法双击打开 | cmd/api 改用 format=iife（globalThis 导出），live/play 两页复核可 file:// 直开；check_pages.py 增加 lumen_api.js 加载顺序校验 |
| 24 | minor | M+B | PowerShell 里 node ... / Select-Object -First N 会提前掐断上游进程，$LASTEXITCODE 读到 0，反向验证看起来像没失败 | 已沉淀：docs/规格卡-M1-B-单次调用与版本.md 第三节写明反向验证必须先 / Out-String 再取 $LASTEXITCODE（并附首次误读 rc=0 的实测）；本轮全部反向验证已按此口径取得真实 rc=2 |
| 25 | minor | M+C | 单趟解析只省 0.7% 时间（2.42→2.40 ms/8 屏），不值当性能卖点 | 已沉淀为规则：docs/规格卡-M1-C 第二节给出 2.40 vs 2.42 ms 对照并写明「不许当性能优化卖点，价值是几何与诊断同源」，避免下次有人拿它做提速结论 |
| 26 | minor | M+D | A11 首版用例让按钮 toggle 自己：点一次按钮消失，第二次无处可点，往返用例前提就错了 | 已修并沉淀：A11 改为 toggle:panel 的开关往返用例，断言 state 由 hidden=panel 回到空串且 panel 盒回到盒子表；规格卡 M1-D 第三节记录该前提错误 |
| 27 | minor | M2-A | 语料 09_tabs 首版把面板平铺成兄弟，隐藏标题文本后列表行仍留在屏幕上 | 已修：09_tabs 每个面板包一层 Column，藏容器即藏子树（盒数 15→8）；判据 E22 + 用例 A17/A19 |

### 已关闭明细

#### ISS-issuesjsonl-5adbc597 [major] METRICS（closed）

项目未纳入 git，cΔ 无变更集可算，H 结构上不可达

- 处置: 已修：D:/forMoonbit365/LumenUI 执行 git init 并做基线提交 d8f17dc（85 文件、工作区干净）；cDelta 采集链（覆盖率报告 + git diff -U0）自下一个变更提交起可产出数值，M0-B 的准出判据 E3 强制 --derive-c 必须给数，给不出即 FAIL

#### ISS-issuesjsonl-dc8b3ac2 [major] PROTOCOL（closed）

旧口径把 ..DEFAULT_COLUMN 判 E0，导致 02_product_list 整屏无根、画不出

- 处置: 已修：parse.mbt 新增 strip_spreads（CR-001/N4），展开按 schema 默认值补齐；由 T07（改写后）与 L14 钉住，02 屏从 0 盒变 9 盒

#### ISS-issuesjsonl-3917f6bd [major] LAYOUT（closed）

Row 的自动高度算成了子宽累加，03_detail 被撑到 360x968

- 处置: 已修：sizeof 的 Row 分支改为 max(child h)+2pad+title_h；由 L18（Row 自动高度取最高子节点）钉住，03_detail 968→466

#### ISS-issuesjsonl-5f43658f [major] M1-A（closed）

moon test 默认不收集 foreign_library 包的测试，cmd/api 的 A01-A04 静默漏跑

- 处置: 新增门禁 tools/check_tests.py：默认包集 0 失败且用例数≥48 基线、cmd/api 必须能被 -p 跑起且≥4、含测试的包全部登记；正反双向验证（临时摘掉 api_wbtest.mbt 时 rc=2，恢复后 rc=0）。覆盖率流程固化为「moon test --enable-coverage + moon test -p cmd/api --enable-coverage」，见 .csiv/cov_m1a3.sh

#### ISS-issuesjsonl-d62e6269 [major] M+B（closed）

宿主用 lumen_layout+lumen_check 两次跨界取数，且接口无版本号：产物与页面版本错配时只会安静画出错几何，无检出力

- 处置: 已修：cmd/api 增 lumen_version()+lumen_render()（一次回包带 version/mounted/rejected/deferred/boxes/diags），live.js/play.js 全部改单次调用；schema/api-contract.json 绑定版本，tools/check_api.mjs 版本失配即 rc=2（实测契约改 9.9.9 → RESULT FAIL errors=1 rc=2）；用例 A05 钉住「一次调用==layout+check」与坏源码 0 盒+E1c；B1–B6 判据见 docs/规格卡-M1-B-单次调用与版本.md

#### ISS-issuesjsonl-2238bb04 [major] M+C（closed）

hit_path 用「矩形包含」推祖先：重叠兄弟被当成祖先，05_dialog 给出 root/bg/confirm/row2/acts/ok 假链

- 处置: 已修：Box 增声明 parent（layout_json 同步输出），hit_path 沿 parent 回溯再反转；A06 断言 (60,70) 命中 ok 且 path 自洽；check_api 第 7 段「每屏最深盒中心均命中同深度且 path 自洽」把 8 屏全量钉住，改前实测 RESULT FAIL errors=1

#### ISS-issuesjsonl-e7b2ad68 [major] M+D（closed）

on_tap 原只挂在 Button/ListTile 上，容器一律 E1a 拒绝：冒泡这条路在真实 schema 下走不通

- 处置: 已修并沉淀：schema 的 on_tap 进入 common（CR-003），check_api 第 8 段用「容器 on_tap 可执行」的 A10 用例钉住冒泡（handler=acts），逐行闸门 62/63 与 8 屏 62 盒均未回归

#### ISS-issuesjsonl-54812219 [major] M2-A（closed）

两段式采集覆盖率会读陈旧计数，静默产出残缺 coverage.xml（event.mbt 整类缺失，cΔ 假低 0.67）

- 处置: 已修：.csiv/cov_m2a.sh 每段前 rm -f _build/moonbit_coverage_*.txt，两段各出 xml，tools/merge_coverage.py 按行取或并规范化路径；同一份代码 cΔ 由 0.6667 回到 1.00；判据 E23

#### ISS-issuesjsonl-b1561401 [major] M2-B（closed）

ScrollView 在 schema 里没有 padding 字段，语料写 padding:0 被 E1a 拒导致整屏挂不上

- 处置: 已修：CR-005 给 ScrollView 补 padding 字段（KInt 0-96，默认 0），fieldsTotal 306→307，schema_gen 重生成；门禁 node tools/check_api.mjs 10 屏 87 盒 RESULT OK 钉住，用例 B01-B06 六条同时转绿

#### ISS-issuesjsonl-47ebcea0 [major] M2-B（closed）

hit_test 没按 clip 求交，滚出视口的半行压住下面的兄弟盒；lumen_hittest 还漏过一次 apply_scroll

- 处置: 已修：hit_test 对带 clip 的盒先与裁剪祖先求交再判包含；lumen_hittest 补 apply_scroll；用例 B07 钉住（tap 60,122 -> go，旧实现为 c），门禁 tools/check_api.mjs 10h PASS 半行不压兄弟，判据 E29 记录反向验证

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

#### ISS-issuesjsonl-d0c5240b [minor] LAYOUT（closed）

Dialog 子内容从内容区顶部开始，按钮压住标题文字

- 处置: 已修：新增 title_h_of，Dialog 有标题时内容区下移 30；由 L19 钉住，05_dialog 标题不再被按钮压住

#### ISS-issuesjsonl-8ac14729 [minor] TOOLS（closed）

内置浏览器标签页 viewport=0x0，screenshot 报 BUA page viewport unavailable

- 处置: 已处置：取证改用 Chrome --headless=new --screenshot，命令写入 M0-C 段与 README，可复现

#### ISS-issuesjsonl-91c7d198 [minor] M0-D（closed）

抽出 lumen_canvas.js 后 viewer.html 漏引该脚本，离线页白屏

- 处置: viewer.html 补引 lumen_canvas.js 并置于 viewer.js 之前，canvas_8screens.png 复核 8 屏/62 盒/越界 0

#### ISS-issuesjsonl-39e440dd [minor] M0-D（closed）

页面内运行靠劫持 console.log 取结果，非稳定接口

- 处置: M1-A 已给布局核装上导出符号：cmd/api 以 foreign_library + options(link js iife) 导出 lumen_layout/lumen_check/lumen_corpus，页面改调 window.lumen_layout(source)；门禁 tools/check_api.mjs 自动判 8/8 逐字段一致 + 62/63 逐行闸门

#### ISS-issuesjsonl-b60502d2 [minor] M0-D（closed）

Dialog 覆盖层尺寸未定：宽撑满全屏、高与画布差 14px

- 处置: CR-002/B13：Dialog 宽=min(父宽,max_width 缺省 320)，在 Stack 内水平+竖直居中；L20 用例钉住（含窄父级反向）；05 屏由 360x122@(0,0) 改为 320x122@(20,7)，moon test 42/42

#### ISS-issuesjsonl-a431bf8e [minor] M1-A（closed）

js 导出默认 esm 格式在 file:// 下被 CORS 拦，页面无法双击打开

- 处置: cmd/api 改用 format=iife（globalThis 导出），live/play 两页复核可 file:// 直开；check_pages.py 增加 lumen_api.js 加载顺序校验

#### ISS-issuesjsonl-f557bdfe [minor] M+B（closed）

PowerShell 里 node ... | Select-Object -First N 会提前掐断上游进程，$LASTEXITCODE 读到 0，反向验证看起来像没失败

- 处置: 已沉淀：docs/规格卡-M1-B-单次调用与版本.md 第三节写明反向验证必须先 | Out-String 再取 $LASTEXITCODE（并附首次误读 rc=0 的实测）；本轮全部反向验证已按此口径取得真实 rc=2

#### ISS-issuesjsonl-12e26fa9 [minor] M+C（closed）

单趟解析只省 0.7% 时间（2.42→2.40 ms/8 屏），不值当性能卖点

- 处置: 已沉淀为规则：docs/规格卡-M1-C 第二节给出 2.40 vs 2.42 ms 对照并写明「不许当性能优化卖点，价值是几何与诊断同源」，避免下次有人拿它做提速结论

#### ISS-issuesjsonl-3e705938 [minor] M+D（closed）

A11 首版用例让按钮 toggle 自己：点一次按钮消失，第二次无处可点，往返用例前提就错了

- 处置: 已修并沉淀：A11 改为 toggle:panel 的开关往返用例，断言 state 由 hidden=panel 回到空串且 panel 盒回到盒子表；规格卡 M1-D 第三节记录该前提错误

#### ISS-issuesjsonl-017727af [minor] M2-A（closed）

语料 09_tabs 首版把面板平铺成兄弟，隐藏标题文本后列表行仍留在屏幕上

- 处置: 已修：09_tabs 每个面板包一层 Column，藏容器即藏子树（盒数 15→8）；判据 E22 + 用例 A17/A19

---

## 人工追加：本轮自我迭代结论（M2-B）

1. **两条真缺陷都记了账、也关了账**：`ISS-issuesjsonl-b1561401`（ScrollView 缺 padding，CR-005）、
   `ISS-issuesjsonl-47ebcea0`（命中未按 clip 求交 + `lumen_hittest` 漏 apply_scroll，E29）。
   两条都带「哪条用例/门禁钉住」，不是「只改代码」。
2. **不改共享技能**：仍 open 的 4 条（2 major：`关闭问题.py` 不写 `closed_at`、`度量.py` insufficient-data 拒写；
   2 minor：AUD-7 47/48、历史条目无 `found_phase`）都在 `.user_skills` 共享目录里，被多个项目会话共用，
   未经用户拍板不动他人资产。因此 `H` 继续 `null`，`blocking=true` 如实上报。
3. **本轮新增的两条工艺教训**：
   - 「红得整齐的多条用例」先查语料的**公共前提**（D15：六条同时红，真正的根因是一个字段不存在）；
   - 「裁剪」不只是不画，还必须不可命中（D16：`vis` 只解决整盒滚出，半行压兄弟要按 `clip` 求交）。
4. **cΔ=0.9675**：唯一没覆盖的新增行是 `render.mbt` 里 `run_layout` 的 `println`（CLI 薄壳，纯副作用），
   已把逻辑拆到可测的 `layout_doc`，不为凑覆盖率去劫持 stdout。
