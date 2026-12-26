# 事后复盘报告 · M2H

- 时间: 2026-12-26T06:40:08Z  档位: M  未关问题: 5（已关闭 48，台账共 53）
- 严重度: 阻塞 0 / 重大 2 / 次要 3 / 建议 0
- 是否阻断自我迭代: 是（存在未关闭的阻塞/重大问题）

| # | 严重度 | 阶段 | 归属 | 摘要 |
|---|--------|------|------|------|
| 1 | major | METRICS | skill | 关闭问题.py 关闭时不写 closed_at，MTTR τ 结构性不可测 |
| 2 | major | METRICS | skill | 度量.py 在 H 不可测（status=insufficient-data）时拒绝 --write：metrics.json 的 history 恒为空，趋势与 H 无法回溯 |
| 3 | minor | SKILL | skill | sync_publish --mode audit 的 AUD-7 未过：理论覆盖 47/48，GATEEFFECT 未钉住，另有 EFF-001..005 悬空用例 |
| 4 | minor | METRICS | project | 台账 21 条历史记录无 found_phase，逃逸率 e 只能给 ePartial 不许驱动 H（本轮新增 2 条已带 pre-release） |
| 5 | minor | VERIFY | project | selected:true 没有分组校验：两个同父兄弟都写就两个都亮（实测 state=selected=a,b），M2-A 的 select 动作却互斥 |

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

### ISS-issuesjsonl-9e4b80bd [minor] VERIFY

selected:true 没有分组校验：两个同父兄弟都写就两个都亮（实测 state=selected=a,b），M2-A 的 select 动作却互斥

```
M2-G 给 `visible:false` 做完语义后，发现少了一半：**初始选中**（哪个标签默认亮）同样没有声明手段，
所以 play.js 里写着 `state = name === '09_tabs' ? 'hidden=...;selected=tab_a' : ''`——
宿主被迫知道「这一屏有几个标签、默认亮哪个」，这正是 D24 的同谋。

处置：common 加 `selected`（KBool），与 `visible` 完全对称，由 `init_state(nodes)` 一起折成 UiState，
render 用既有 v4 格式回出（`hidden=pb;selected=ta`），没有新语法。play.js 里那行写死被删掉。

留下的口子：没有分组校验。两个同父兄弟都写 `selected:true` → 两个都亮（实测 `state=selected=a,b`），
而 `select:` 动作是**同父互斥**的。两处口径不一致：声明侧宽松、动作侧严格。

不修的理由：要判「组」得先定义组（同父即一组？跨容器呢？多个独立互斥组呢？），
这是 `select` 的分组语义还没抽象清楚的老问题，不是 M2-G 能顺手带走的。已写进规格卡 §8 诚实边界。

证据：.csiv/exp_m2g.mjs 第 4 项输出 `4 双声明亮几个 : a,b | state: "selected=a,b"`。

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
| 11 | major | SPECIFY | 契约 20 个组件里没有任何输入类，01_login 的手机号/密码是 ListTile 假装的 | CR-006 加 TextField（value/placeholder/max_chars/on_change）+ Text.text_from，fieldsTotal 307→324（python tools/gen_schema.py |
| 12 | major | TASK | lumen_input 写进 pub fn 但漏进 moon.pkg exports，js 产物里没有该导出 | cmd/api/moon.pkg 的 exports 加 "lumen_input"；copy 后浏览器里 globalThis.lumen_input=function（.csiv/probe_api.html 实测 version=1. |
| 13 | major | VERIFY | play.js 的 ?type= 读取写在 const params 之前（TDZ），整页白板且 file:// 只报 Script error. | play.js 的 ?type= 读取移到 const params 之后；play.html 加全局 error 监听把异常写进诊断框。实测 form_typed.png 里 bio 由灰占位符变墨色「写代码的人」、state=value |
| 14 | major | VERIFY | 受控输入只在为验证自造的 11_form 上成立，真实首屏 01_login 仍是 ListTile+focus_phone 假装，六轮未被发现 | 01_login 迁 TextField（10 行 / 100 盒）+ 回显行 + submit 换 hide:hint；沉淀物：门禁第 12 段 12a-12c（E35-E37，check_api.mjs）+ S10/S11 + A08/ |
| 15 | major | VERIFY | 密码框把输入原样画在屏上：TextField 没有任何字段能表达「这是密码」，M2-D 交付了一个错的东西 | CR-007 加 TextField.secure（fieldsTotal 325）+ Box.sec；掩码在库的 field_text 里做（按码点/先截断后掩码/空值走占位符）；API 1.7.0。沉淀物：用例 S12/S13、A11/ |
| 16 | major | M2-F | 09_tabs 初始态三面板同时可见（.csiv/d24_tabs.md） | E45/E47 门禁 15a/15d 钉首帧与同源；init_state 折 visible:false+selected:true；play.js 写死初态删除；build_viewer 双后端一致兜底 |
| 17 | major | EXPLORE | M2-F 前 5 轮实验语料自带三处错（漏 parent_id / 子挂叶子 / 用旧态坐标），连出两个假缺陷 | 实验语料纪律三条 + check_api 14 段的 boxIn/click helper + m2f_center 函数化 |
| 18 | major | VERIFY | variant: Ghost 声明了但 Box 没有 tone/variant 字段，三个标签画成同一种实心蓝（.csiv/d26_variant.md） | Box.tone + tone_of 落地（Button 四值精确映射，非 Button 空串），layout_json 吐 tone，两份绘制后端按 tone 四路取色；API 升 1.10.0；门禁第 16 段 16a-16f 钉住（四 |
| 19 | major | VERIFY | 门禁 16f 初版用真语料 10_feed 断言滚动复制保住 tone，但 10_feed 的两个按钮挂在 root 下、不走 copy_box；变异 MUT-3 把 copy_box 改坏后仍全绿——判据测的不是它自称在测的路径 | 门禁第 16 段 16f 改判据：用构造语料（ScrollView 内含 inner_ghost/inner_danger，点 pull 真滚 96）断言 tone 仍为 ghost/danger 且 y 已平移，规则写进规格卡 §8.4「 |
| 20 | major | VERIFY | 事后复盘.py 重建 issues.json 只搬 id/summary/severity/stage/status/target/resolution/detail，丢掉 found_at/found_phase/closed_at：jsonl 里 44 条有 found_phase、47 条有 closed_at，json 里全是 0，于是 e 永远 tagged=0（被判成没有一条带发现阶段）而 τ 永远不可测 | 在项目侧加门禁 tools/check_ledger.py（规则：派生视图不许比真相源少字段，found_at/found_phase/closed_at/resolution 四项逐项比条数，少一条即 RESULT FAIL 退 3）+  |
| 21 | minor | SCHEMA | schema 源用 JSON 而非立项书写明的 YAML，无法写注释 | 已处置：规格卡-M0-A §三 ADR-001 记录选型依据（JSON 零依赖）与复评条件；不是缺陷而是决策 |
| 22 | minor | TEST | FK 未派生 Eq/Debug，assert_eq 编译失败导致首轮红灯不是行为红灯 | 已修：给 FK 加 #derive(Eq, Debug)；由 T02（断言 id.k == KStr）钉住，编译期缺派生即红 |
| 23 | minor | LEX | MoonBit String[i] 返回 UInt16 而非 Char，词法层全部改写为码点比较 | 已修：词法层全部改码点比较（is_space/is_word/is_digit 按 32/97/48 判定），由 T05/T06/T15/T16 等解析用例集体钉住；README 与阶段0附录A.7 记录踩坑 |
| 24 | minor | LAYOUT | Row 内 Text 默认撑满可用宽，08_profile 画布溢出到 1008x1303 | 已修：Row 内 Text 改取内在宽度（字数×字号，夹 [20,可用宽]），emit 收显式尺寸；由 L13、L15 钉住（08_profile 1008→360 宽） |
| 25 | minor | TOOLING | cobertura 里是 basename，git diff 是仓库相对路径，cΔ 直接算成不可测 | 已处置：在 .csiv/cov.sh 里给 basename 补 probe/lumen-moon/ 前缀后再算 cΔ，产出 c=0.7402；口径写进规格卡 M0-B §六 |
| 26 | minor | LANG | MoonBit 没有 Array<T> 写法，必须 Array[T]，否则 [3002] | 已修：layout.mbt 全量改 Array[T]；编译错误 [3002] 由 moon test 全绿钉住（37/37） |
| 27 | minor | TOOLING | moon test -enable-coverage 被拒，必须双横线 --enable-coverage | 已处置：改用 --enable-coverage 双横线，生成 .csiv/coverage.xml 并据此算 cΔ；命令写进 cov.sh 可复现 |
| 28 | minor | LAYOUT | Dialog 子内容从内容区顶部开始，按钮压住标题文字 | 已修：新增 title_h_of，Dialog 有标题时内容区下移 30；由 L19 钉住，05_dialog 标题不再被按钮压住 |
| 29 | minor | TOOLS | 内置浏览器标签页 viewport=0x0，screenshot 报 BUA page viewport unavailable | 已处置：取证改用 Chrome --headless=new --screenshot，命令写入 M0-C 段与 README，可复现 |
| 30 | minor | M0-D | 抽出 lumen_canvas.js 后 viewer.html 漏引该脚本，离线页白屏 | viewer.html 补引 lumen_canvas.js 并置于 viewer.js 之前，canvas_8screens.png 复核 8 屏/62 盒/越界 0 |
| 31 | minor | M0-D | 页面内运行靠劫持 console.log 取结果，非稳定接口 | M1-A 已给布局核装上导出符号：cmd/api 以 foreign_library + options(link js iife) 导出 lumen_layout/lumen_check/lumen_corpus，页面改调 window. |
| 32 | minor | M0-D | Dialog 覆盖层尺寸未定：宽撑满全屏、高与画布差 14px | CR-002/B13：Dialog 宽=min(父宽,max_width 缺省 320)，在 Stack 内水平+竖直居中；L20 用例钉住（含窄父级反向）；05 屏由 360x122@(0,0) 改为 320x122@(20,7)，moo |
| 33 | minor | M1-A | js 导出默认 esm 格式在 file:// 下被 CORS 拦，页面无法双击打开 | cmd/api 改用 format=iife（globalThis 导出），live/play 两页复核可 file:// 直开；check_pages.py 增加 lumen_api.js 加载顺序校验 |
| 34 | minor | M+B | PowerShell 里 node ... / Select-Object -First N 会提前掐断上游进程，$LASTEXITCODE 读到 0，反向验证看起来像没失败 | 已沉淀：docs/规格卡-M1-B-单次调用与版本.md 第三节写明反向验证必须先 / Out-String 再取 $LASTEXITCODE（并附首次误读 rc=0 的实测）；本轮全部反向验证已按此口径取得真实 rc=2 |
| 35 | minor | M+C | 单趟解析只省 0.7% 时间（2.42→2.40 ms/8 屏），不值当性能卖点 | 已沉淀为规则：docs/规格卡-M1-C 第二节给出 2.40 vs 2.42 ms 对照并写明「不许当性能优化卖点，价值是几何与诊断同源」，避免下次有人拿它做提速结论 |
| 36 | minor | M+D | A11 首版用例让按钮 toggle 自己：点一次按钮消失，第二次无处可点，往返用例前提就错了 | 已修并沉淀：A11 改为 toggle:panel 的开关往返用例，断言 state 由 hidden=panel 回到空串且 panel 盒回到盒子表；规格卡 M1-D 第三节记录该前提错误 |
| 37 | minor | M2-A | 语料 09_tabs 首版把面板平铺成兄弟，隐藏标题文本后列表行仍留在屏幕上 | 已修：09_tabs 每个面板包一层 Column，藏容器即藏子树（盒数 15→8）；判据 E22 + 用例 A17/A19 |
| 38 | minor | TASK | regen_layouts.ps1 把屏数写死 1..10，加第 11 屏后静默少落一份 | tools/regen_layouts.ps1 改成 for(;;) 循环、layout <n> 回 error 才停，并打印 total screens；实测输出 11 屏（layout_11_form.json boxes=10 ph= |
| 39 | minor | VERIFY | 11g 门禁用例拿 max_chars=10 的 bio 测 13 码点串，被合法截断判成失败 | 用例改用刚好 10 个字且含全部五个分隔符的 a~;b,c:d=e，实测 PASS 值内转义：state=value=bio:a~0~1b~2c~3d~4e，回读 label 一字不差。沉淀物：准出判据 E34 写明「先按码点截断、后转义」 |
| 40 | minor | RELEASE | live.html 逐屏渐进绘制，Chrome 无头 --virtual-time-budget=6000 抢跑，只截到第一屏（28KB） | Chrome 无头预算 6000→20000；沉淀物：README「M2-D 首屏真输入」节的截图坑 + 判据「stats 行必须写 11 屏」，实测 canvas_live.png 172KB/11 屏/盒合计 100 |
| 41 | minor | VERIFY | check_tests.py 基线写 93/41，实际默认包集 96（foreign_library 已被默认收集） | 基线改 DEFAULT_MIN_TESTS=96 与 cmd/api 41；沉淀物：check_tests.py 自身「所有含测试的包都已登记」+ 本文件 rc=0 输出 96/41（按脚本收集口径复核，不用心算单包数） |
| 42 | minor | VERIFY | A10 数盒用 count_of 数 "id": 把回包头部的 hit id 也算进去（10!=9） | 改用 boxes_part(r) 只数盒表；沉淀物：cmd/api/m2d_wbtest.mbt 的 A10（41/41 绿）+ 门禁 12c 同口径（数 boxes.length） |
| 43 | minor | VERIFY | A05 把 "version":"1.6.0" 写死在断言里，升版就用例红——判据抄了产物里的常量 | 断言改成 count_of(one, "\"version\":\"" + lumen_version() + "\"")，从产物自证不抄常量。沉淀物：api_wbtest.mbt A05 新写法（旧断言在升版时实测必红，新断言绿） |
| 44 | minor | VERIFY | S13 期望「max_chars 10 注入 13 码点得 10 个点」实测 12 个：截断只在输入侧，with_values 可注入任意长 | 显示层也按 max_chars 钳一次（field_text 内 trunc_chars），对合法输入无影响。沉淀物：用例 S13（emoji 4 码点→4 点、超长注入被钳）+ 门禁 13c（9 码点 + max_chars 4 → 4  |
| 45 | minor | VERIFY | 门禁 13c 首版拿「Column 上写 secure:true 应被忽略」当判据，实际 check 拒整行、lumen_input 返回 rejected，用例自己崩 | 判据改成「相邻非 secure 框一个点都没有」，同时钉作用域与截断顺序。沉淀物：check_api.mjs 第 13 段 13c 现写法（守卫值与断言都在同一段） |
| 46 | minor | VERIFY | apply_action 收的是过滤后的可见树，show 在可见树上问不出「目标是否存在」「谁挡着它」 | dispatch 改传完整 AST + 契约第 20 条 + A12/A17/A19 回归绿 |
| 47 | minor | VERIFY | A13 首版又用无状态 center_of 取坐标（同一坑第二次），红在 handled 而非语义 | m2f_center(src,hidden,id) 函数化 + 门禁 14 段统一 helper |
| 48 | minor | VERIFY | 规格卡 M2-H 写「variant 大小写不敏感，GHOST 也认」，实测语法闸门整行拒绝（rejected=1，节点不进盒表），tone_of 里的 to_lower 归一化永不执行 | 规格卡 §2.5/§5/§8.2 改成实情（variant 精确拼写，GHOST 整行被 check 拒），tone_of 删掉永不执行的 to_lower 并加注释说明闸门更早更严；门禁 16d「GHOST 被闸门整行拒绝（不静默回落 p |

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

#### ISS-issuesjsonl-1f85a9cb [major] SPECIFY（closed）

契约 20 个组件里没有任何输入类，01_login 的手机号/密码是 ListTile 假装的

- 处置: CR-006 加 TextField（value/placeholder/max_chars/on_change）+ Text.text_from，fieldsTotal 307→324（python tools/gen_schema.py 幂等产出，schema/manifest.json 已核对）；第 11 屏 11_form 专门验输入。沉淀物：api_wbtest I01–I07、lumen_wbtest S04–S07、check_api 第 11 段 11a–11h、准出判据 E30–E34

#### ISS-issuesjsonl-75973b29 [major] TASK（closed）

lumen_input 写进 pub fn 但漏进 moon.pkg exports，js 产物里没有该导出

- 处置: cmd/api/moon.pkg 的 exports 加 "lumen_input"；copy 后浏览器里 globalThis.lumen_input=function（.csiv/probe_api.html 实测 version=1.6.0 screens=11）。沉淀物：check_api.mjs 的 need 表列全 8 个导出，缺一个即 RESULT FAIL

#### ISS-issuesjsonl-7dcfef6a [major] VERIFY（closed）

play.js 的 ?type= 读取写在 const params 之前（TDZ），整页白板且 file:// 只报 Script error.

- 处置: play.js 的 ?type= 读取移到 const params 之后；play.html 加全局 error 监听把异常写进诊断框。实测 form_typed.png 里 bio 由灰占位符变墨色「写代码的人」、state=value=bio:写代码的人。沉淀物：play.html 的 error 兜底（白板不再无解释）+ 规格卡 §11 记下「file:// 读不到真堆栈要用本地 http」

#### ISS-issuesjsonl-2f99128a [major] VERIFY（closed）

受控输入只在为验证自造的 11_form 上成立，真实首屏 01_login 仍是 ListTile+focus_phone 假装，六轮未被发现

- 处置: 01_login 迁 TextField（10 行 / 100 盒）+ 回显行 + submit 换 hide:hint；沉淀物：门禁第 12 段 12a-12c（E35-E37，check_api.mjs）+ S10/S11 + A08/A09/A10 + docs/准出判据.md E35-E37

#### ISS-issuesjsonl-094d2137 [major] VERIFY（closed）

密码框把输入原样画在屏上：TextField 没有任何字段能表达「这是密码」，M2-D 交付了一个错的东西

- 处置: CR-007 加 TextField.secure（fieldsTotal 325）+ Box.sec；掩码在库的 field_text 里做（按码点/先截断后掩码/空值走占位符）；API 1.7.0。沉淀物：用例 S12/S13、A11/A12、门禁第 13 段 13a-13c、准出判据 E38-E40

#### ISS-issuesjsonl-e5dcc4df [major] M2-F（closed）

09_tabs 初始态三面板同时可见（.csiv/d24_tabs.md）

- 处置: E45/E47 门禁 15a/15d 钉首帧与同源；init_state 折 visible:false+selected:true；play.js 写死初态删除；build_viewer 双后端一致兜底

#### ISS-issuesjsonl-108dc8d6 [major] EXPLORE（closed）

M2-F 前 5 轮实验语料自带三处错（漏 parent_id / 子挂叶子 / 用旧态坐标），连出两个假缺陷

- 处置: 实验语料纪律三条 + check_api 14 段的 boxIn/click helper + m2f_center 函数化

#### ISS-issuesjsonl-a7587b0d [major] VERIFY（closed）

variant: Ghost 声明了但 Box 没有 tone/variant 字段，三个标签画成同一种实心蓝（.csiv/d26_variant.md）

- 处置: Box.tone + tone_of 落地（Button 四值精确映射，非 Button 空串），layout_json 吐 tone，两份绘制后端按 tone 四路取色；API 升 1.10.0；门禁第 16 段 16a-16f 钉住（四值齐/缺省与空串/几何不变/精确拼写/真语料配色/滚动复制不丢），变异检验 .csiv/mut_m2h.py 三处全被抓；视觉证据 dialog_tone.png 与 tabs_tone.png

#### ISS-issuesjsonl-030441e2 [major] VERIFY（closed）

门禁 16f 初版用真语料 10_feed 断言滚动复制保住 tone，但 10_feed 的两个按钮挂在 root 下、不走 copy_box；变异 MUT-3 把 copy_box 改坏后仍全绿——判据测的不是它自称在测的路径

- 处置: 门禁第 16 段 16f 改判据：用构造语料（ScrollView 内含 inner_ghost/inner_danger，点 pull 真滚 96）断言 tone 仍为 ghost/danger 且 y 已平移，规则写进规格卡 §8.4「判据必须覆盖它自称在测的那条路径」；变异检验 .csiv/mut_m2h.py 把 copy_box 的 tone 改成常量即 FAIL 滚动复制丢了 tone，三处变异全被抓

#### ISS-issuesjsonl-15310d9b [major] VERIFY（closed）

事后复盘.py 重建 issues.json 只搬 id/summary/severity/stage/status/target/resolution/detail，丢掉 found_at/found_phase/closed_at：jsonl 里 44 条有 found_phase、47 条有 closed_at，json 里全是 0，于是 e 永远 tagged=0（被判成没有一条带发现阶段）而 τ 永远不可测

- 处置: 在项目侧加门禁 tools/check_ledger.py（规则：派生视图不许比真相源少字段，found_at/found_phase/closed_at/resolution 四项逐项比条数，少一条即 RESULT FAIL 退 3）+ 回填工具 tools/repair_ledger.py（只补缺不改值、只从 jsonl 搬、按 summary 全等匹配，52/52 命中无重复，匹配不上整体拒绝写盘）；回填后 check_ledger RESULT OK，度量 e 从 tagged=0 变成 44/52=84.6% 可判、e=0.0、H 首次非空 0.3853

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

#### ISS-issuesjsonl-11e830a9 [minor] TASK（closed）

regen_layouts.ps1 把屏数写死 1..10，加第 11 屏后静默少落一份

- 处置: tools/regen_layouts.ps1 改成 for(;;) 循环、layout <n> 回 error 才停，并打印 total screens；实测输出 11 屏（layout_11_form.json boxes=10 ph=2）与 total screens: 11。沉淀物：check_api 的屏数/盒数断言（11 屏 97 盒）与 build_viewer 的 11 屏期望

#### ISS-issuesjsonl-a3cb1611 [minor] VERIFY（closed）

11g 门禁用例拿 max_chars=10 的 bio 测 13 码点串，被合法截断判成失败

- 处置: 用例改用刚好 10 个字且含全部五个分隔符的 a~;b,c:d=e，实测 PASS 值内转义：state=value=bio:a~0~1b~2c~3d~4e，回读 label 一字不差。沉淀物：准出判据 E34 写明「先按码点截断、后转义」；check_api 11g 注释留因

#### ISS-issuesjsonl-f30d55db [minor] RELEASE（closed）

live.html 逐屏渐进绘制，Chrome 无头 --virtual-time-budget=6000 抢跑，只截到第一屏（28KB）

- 处置: Chrome 无头预算 6000→20000；沉淀物：README「M2-D 首屏真输入」节的截图坑 + 判据「stats 行必须写 11 屏」，实测 canvas_live.png 172KB/11 屏/盒合计 100

#### ISS-issuesjsonl-7a8ec479 [minor] VERIFY（closed）

check_tests.py 基线写 93/41，实际默认包集 96（foreign_library 已被默认收集）

- 处置: 基线改 DEFAULT_MIN_TESTS=96 与 cmd/api 41；沉淀物：check_tests.py 自身「所有含测试的包都已登记」+ 本文件 rc=0 输出 96/41（按脚本收集口径复核，不用心算单包数）

#### ISS-issuesjsonl-02c5b7ff [minor] VERIFY（closed）

A10 数盒用 count_of 数 "id": 把回包头部的 hit id 也算进去（10!=9）

- 处置: 改用 boxes_part(r) 只数盒表；沉淀物：cmd/api/m2d_wbtest.mbt 的 A10（41/41 绿）+ 门禁 12c 同口径（数 boxes.length）

#### ISS-issuesjsonl-36819380 [minor] VERIFY（closed）

A05 把 "version":"1.6.0" 写死在断言里，升版就用例红——判据抄了产物里的常量

- 处置: 断言改成 count_of(one, "\"version\":\"" + lumen_version() + "\"")，从产物自证不抄常量。沉淀物：api_wbtest.mbt A05 新写法（旧断言在升版时实测必红，新断言绿）

#### ISS-issuesjsonl-1cbfb640 [minor] VERIFY（closed）

S13 期望「max_chars 10 注入 13 码点得 10 个点」实测 12 个：截断只在输入侧，with_values 可注入任意长

- 处置: 显示层也按 max_chars 钳一次（field_text 内 trunc_chars），对合法输入无影响。沉淀物：用例 S13（emoji 4 码点→4 点、超长注入被钳）+ 门禁 13c（9 码点 + max_chars 4 → 4 个点）

#### ISS-issuesjsonl-6c0785e1 [minor] VERIFY（closed）

门禁 13c 首版拿「Column 上写 secure:true 应被忽略」当判据，实际 check 拒整行、lumen_input 返回 rejected，用例自己崩

- 处置: 判据改成「相邻非 secure 框一个点都没有」，同时钉作用域与截断顺序。沉淀物：check_api.mjs 第 13 段 13c 现写法（守卫值与断言都在同一段）

#### ISS-issuesjsonl-8f1492f8 [minor] VERIFY（closed）

apply_action 收的是过滤后的可见树，show 在可见树上问不出「目标是否存在」「谁挡着它」

- 处置: dispatch 改传完整 AST + 契约第 20 条 + A12/A17/A19 回归绿

#### ISS-issuesjsonl-cd6d4746 [minor] VERIFY（closed）

A13 首版又用无状态 center_of 取坐标（同一坑第二次），红在 handled 而非语义

- 处置: m2f_center(src,hidden,id) 函数化 + 门禁 14 段统一 helper

#### ISS-issuesjsonl-48072c7d [minor] VERIFY（closed）

规格卡 M2-H 写「variant 大小写不敏感，GHOST 也认」，实测语法闸门整行拒绝（rejected=1，节点不进盒表），tone_of 里的 to_lower 归一化永不执行

- 处置: 规格卡 §2.5/§5/§8.2 改成实情（variant 精确拼写，GHOST 整行被 check 拒），tone_of 删掉永不执行的 to_lower 并加注释说明闸门更早更严；门禁 16d「GHOST 被闸门整行拒绝（不静默回落 primary）」钉住该口径，规格与实现不再分叉


---

## 人工复盘（M2-H，2026-12-26）

> 这一节只写进本指纹档；滚动的 `复盘报告.md` 留给脚本独占，避免下一轮补存指纹不一致。

### 这一轮真正的产出不是 tone，是三条「会骗人的东西」

1. **规格会骗人（D27）**。规格卡第一稿写「`variant` 大小写不敏感，`GHOST` 也认」。实测一句 `variant: GHOST` 就把它推翻了：
   `check` 整行拒绝、节点根本不进盒表。而那层 `to_lower()` 永远收不到小写输入——它是一句空话。
   与前两例（D25 `visible` 没人读、D26 `variant` 没人搬）同构，只是这次空话写在文档里。
   **处置口径**：规格里承诺的每一条，都要能指到一行会执行它的代码或一条会红它的判据；指不到就删。

2. **判据会骗人（D28）**。门禁 16f 自称在测「滚动复制保住 tone」，把 `copy_box` 改坏后照样全绿。
   原因是它用了真语料 `10_feed`，而那两个按钮挂在 `root` 下——`copy_box` 那条路径上一个按钮都没有。
   **没有变异检验，这条判据会一直绿着给人安心。** 教训写进 E52：判据必须覆盖它自称在测的那条路径，
   而「覆盖面」不能靠读代码确认，只能靠故意改坏看它红不红。

3. **证据文件会骗人（D29）**。`e` 与 `τ` 报了十几轮的 `null`，台账上写着「没人填 `found_phase`」。
   真相是 `事后复盘.py` 重建 `issues.json` 时把 `found_at`/`found_phase`/`closed_at` 丢了：
   jsonl 里 44 条有 `found_phase`，json 里 0 条。**不是数据缺失，是工具把数据丢了。**
   补回来之后 `e` 立刻可判（45/53 = 84.9%）、`H` 第一次非空、`metrics.json` 第一次写入且可复算。

### 度量第一次成立，但要连着三句话说

- `H=0.3853 healthy` 带 `weightRenormalized=true`：`τ`/`tfb`/`f` 三项缺，权重按四项归一。
  **只与同口径历史比，不与「七项齐」的 H 相比。**
- `e=0.0` 的成因是项目未上线（45 条全 `pre-release`），不是质量好。一个永不为 0 的指标才是危险的。
- `cΔ=1.0` 的分母只有 11 行，另有 132 行变更落在覆盖率采不到的文件里（`check_api.mjs` 90 行等）。
  **未度量不等于未覆盖**，这句话每轮都要重写一遍，否则 1.0 会变成安慰剂。

### 工序上的两处收口

- `tools/gate.py`：六道串成一个入口。起因很朴素——这轮 `moon test` 已经 110，`check_tests.py` 还写着 108，
  单看前者会误判门禁全绿。分散手跑的命令，漏一道没人会发现。
- `.csiv/sync_ledger.sh`：复盘 → 回填 → 自检，三步一条命令。因为复盘**一定**会抹字段、回填**一定**要做，
  而做完不自检，下次只能等度量报 `tagged=0` 才发现。

### 仍未解决（不在本轮范围，如实列）

- `τ` 不可测：`at`（记录时刻）字段为空，53/53 全 `None`。口径是 `at → closed_at`，起点没有就无解，
  不估算、不改口径。
- 共享技能三处缺陷（`关闭问题.py` 的 `at`、`度量.py` insufficient-data 拒写、`事后复盘.py` 丢字段）
  仍不动：那是多会话共用目录，改了会被别人的 `heal` 回退。本轮只在项目侧加门禁与回填绕过第三条。
- `selected: true` 的分组校验、`sel × tone` 的叠加规则、`tone4` 的接入，都是明确的下一处候选。