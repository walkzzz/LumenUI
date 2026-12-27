# 事后复盘报告 · M2AF

- 时间: 2026-12-27T03:02:32Z  档位: M  未关问题: 9（已关闭 118，台账共 127）
- 严重度: 阻塞 0 / 重大 3 / 次要 6 / 建议 0
- 是否阻断自我迭代: 是（存在未关闭的阻塞/重大问题）

| # | 严重度 | 阶段 | 归属 | 摘要 |
|---|--------|------|------|------|
| 1 | major | METRICS | skill | 关闭问题.py 关闭时不写 closed_at，MTTR τ 结构性不可测 |
| 2 | major | METRICS | skill | 度量.py 在 H 不可测（status=insufficient-data）时拒绝 --write：metrics.json 的 history 恒为空，趋势与 H 无法回溯 |
| 3 | major | M2-AC | assets/render/lumen_canvas.js+tools/paint_layout.py | 字宽由各端字体度量给，判定表一致但输入不一致：同一个32px段一侧画字另一侧不画 |
| 4 | minor | SKILL | skill | sync_publish --mode audit 的 AUD-7 未过：理论覆盖 47/48，GATEEFFECT 未钉住，另有 EFF-001..005 悬空用例 |
| 5 | minor | METRICS | project | 台账 21 条历史记录无 found_phase，逃逸率 e 只能给 ePartial 不许驱动 H（本轮新增 2 条已带 pre-release） |
| 6 | minor | VERIFY | canvas | canvas 侧 Tabs 后置层没有像素判据：MUT-10/MUT-11 首轮双双 MISS，只能靠 check_api 的调用记账补（不是像素） |
| 7 | minor | M2-AB | project | lumen_check 调用面不回 nodes：E1d 的「拒完树里剩几个」在 JS 侧不可观测 |
| 8 | minor | M2-AB | project | Tabs.on_change 在 11 屏真语料里 0 使用（面板显隐必须按段分支） |
| 9 | minor | M2-AD | assets/render/lumen_canvas.js | canvas 绘制层只有 Tabs 段被像素判据覆盖：其余 30 个 kind 的浏览器实际绘制仍无任何判据（MAC-8 证明这类缺口代价高） |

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

### ISS-issuesjsonl-8167da11 [major] M2-AC

字宽由各端字体度量给，判定表一致但输入不一致：同一个32px段一侧画字另一侧不画

```
成假一致

**阶段**：M2-AC 验收图复核（pre-release）
**严重度**：major（跨端同画这条主命题被击穿，且判据看不见）

## 怎么发现的

M2-AC 收口后生成 `tabs4_accept.html` 截图复核，②「96 宽 / 3 段（每段 32px）」这一格
在 canvas 上**画出了字**。而按规格卡 §2 决断 1（`textW ≤ w − 8`）与 Pillow 侧实测，
32px 段的余量是 24，`textlength("段1") / SCALE ≈ 28` → 应当**不画**。

同一个 32px 段：Pillow 不画、canvas 画。

## 根因

`textW` 由各端**自己的字体度量**给：

| 端 | 调用 | 同串「段1」14px 量得 |
| :--- | :--- | ---: |
| Pillow | `draw.textlength(label, font=msyh.ttc@14*SCALE) / SCALE` | 28 |
| canvas | `ctx.measureText(label).width / S`（font = `Microsoft YaHei` + 系统回退） | 22 |

**判定函数一样（P82 15/15 全等），输入不一样。** 于是判定表全绿，
画面却在一侧画字、另一侧不画 —— 而 P82 只比对 `tabsFit(w, textW)`，
`textW` 是它自己喂进去的参数，两侧喂的是同一组常量，所以它**结构上看不见度量分叉**。

这不是「实现写错」，是**判据设计时把「输入」当成了不需要管的外部条件**。
规格卡 §2 决断 1 原文写「`textW` 由各端自己的度量 API 给（Pillow `textlength/SCALE`、
canvas `measureText`，**同一 font 串**）」——「同一 font 串」这句是错的：
同一串字体名在 Pillow 与浏览器里解析到的不是同一份字形数据，
前者是 `msyh.ttc` 的度量，后者是浏览器排版引擎 + hinting 后的 advance width。
**名字相同不等于度量相同。**

## 修法（不是调阈值）

把 `textW` 从「各端度量」改成「**字宽表估算**」，两端口径恒等且可复算：

```
text_w(s, px=14) = Σ (全角 ? px : round(px * 0.55))
```

- Pillow：`tools/paint_layout.py::tabs_text_w`
- canvas：`assets/render/lumen_canvas.js::tabsTextW`，并从 `LumenCanvas` 导出

代价：英文略保守（14px 英文实际约 7px advance，估 8px）。
方向是对的——**宁可少画一个字，也不要溢出半行**；E102 要的是二值，不是精度。

## 判据补强

P82 从「只比判定函数」扩到「判定函数 + 输入」：

- 判定 15 组 `(w, textW)` 两侧全等（原样）
- **新增**：8 个真实 label 的 `textW` 两侧全等（`段1`/`段`/`已支付`/`已取消`/`全部`/`Tab`/`A`/`订单 #20261225`）

## 变异锁

| 变异 | 改什么 | 结果 |
| :--- | :--- | :--- |
| MAC-11 | ca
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

### ISS-issuesjsonl-33205594 [minor] VERIFY

canvas 侧 Tabs 后置层没有像素判据：MUT-10/MUT-11 首轮双双 MISS，只能靠 check_api 的调用记账补（不是像素）

```
「M2-AA」canvas 侧的 Tabs 后置层没有像素判据：MUT-10/MUT-11 首轮双双 MISS。

现象：13 条变异里，改 canvas 的 `overlayTabs` 两条（指示条永远画第一段、指示条铺满父盒）在 `check_paint` 里**全绿**。原因是 `check_paint.py` 只用 Pillow 画图并数像素，canvas 侧一条像素判据都没有——它验的是 `paint_layout.py`，不是 `lumen_canvas.js`。

为什么这次才暴露：M2-AA 之前，canvas 与 Pillow 的 Tabs 绘制逻辑几乎逐字相同，改一处不改另一处会被「双后端盒表一致性」和源码审计蹭到一点；而 M2-AA 把两层（底色/基线 vs 竖线/指示条）拆开，canvas 侧多了一个 `overlayTabs` 函数和一次调用顺序约束，同型错误的空间变大了。

本轮处置（不假装是像素判据）：在 `check_api` 里补 35k/35l/35m 三条**调用记账**判据——用同一个假 ctx 把 `overlayTabs` 的 `fillRect` 逐笔记下来，判「只一笔主色、落在 sel 段上」「分隔线贴子盒左缘」「段宽 < 4px 抽稀」。补完 MUT-10/11 转 CAUGHT。

仍 open 的部分：这不是像素。记下来的矩形坐标对不对、最后画出来有没有被子盒底色盖住（MUT-4 那种），只有真截图能证明。当前 canvas 侧的「绘制顺序」只靠 Pillow 侧的同名判据（P75）间接背书——**两个后端各自实现，一个被证明不等于另一个被证明**。

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-041936d2 [minor] M2-AB

lumen_check 调用面不回 nodes：E1d 的「拒完树里剩几个」在 JS 侧不可观测

```
# D81 `lumen_check` 调用面不回 nodes：`E1d` 的「拒完树里剩几个」在 JS 侧看不见

## 事实

`probe/lumen-moon/cmd/api/api.mbt:109-114`：

```
pub fn lumen_check(source : String) -> String {
  let r = @lib.check_file(split_lines(source))
  "{\"mounted\":" + r.mounted.to_string() + ",\"rejected\":" + ...
```

返回 `{mounted, rejected, deferred, diags}`，**没有 `nodes`**。而 `check_file` 的返回值有 `nodes`。

## 后果

写 `check_api.mjs` 第 36 段时按 MoonBit 用例（A180/A182 断言 `r.nodes.length()==2`）写了
`g.nodes.length === 2`，直接 TypeError：

```
TypeError: Cannot read properties of undefined (reading 'length')
    at tools/check_api.mjs:3397
```

只能改成判 `mounted===2`。两者在**本段**等价（被拒的行不扣 mounted 正是 D78 的病），
但「拒完之后树里还剩哪些节点」这一面在调用面上不可观测——宿主若想知道「为什么少了一个盒子」，
拿不到「谁被拒了」的树，只有 `rejected` 计数与 `diags`（含行号）。

## 目前不算阻塞

`diags` 带 `code` 与 `line`，宿主可以定位到行；缺的是「拒后的树」。真需要时再加 `nodes` 字段
（属于调用面变更，要升版本），本段不擅自加。

## 结论

记 open / minor。加字段要走契约升版，不能在 M2-AB 里顺手做。

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-55098047 [minor] M2-AB

Tabs.on_change 在 11 屏真语料里 0 使用（面板显隐必须按段分支）

```
# D85 `Tabs.on_change` 在 11 屏真语料里 0 使用

## 事实

M2-AB 接好了 `Tabs.on_change`（切段之后执行、来源读父），用例 A176/A183/36c/36d 都绿。
但跑 `lumen_corpus()` 的 11 屏，`on_change` 出现在 `Tabs` 上的次数是 **0**。

## 原因

`09_tabs` 需要的是「切到哪段就显示哪个面板」——这**按段不同**，而动作串是静态的、
没有条件语义（`on_change` 无法读「现在选中谁」再分支）。所以面板显隐只能写在每段的 `on_tap` 上：

```
Button { id: "tab_b", parent_id: "tabs", ..., on_tap: "show:panel_b;hide:panel_a;hide:panel_c" }
```

`on_change` 真正合适的场景是「切段即做一件与哪段无关的事」（例如切段时把内容区滚回顶部），
11 屏里没有这种需求。

## 后果

- 能力有了，但没有一条真语料在用它 —— 与 M2-AA 之前 `Tabs` 组件本身「11 屏 0 使用」同型的问题。
- 不是缺陷，是**能力边界**：动作语言没有条件/变量，按段分支只能落在段上。

## 结论

记 open / minor。若将来要「切段时刷新内容区」，正确做法是让内容区订阅 `state.selected`
（渲染层读 state），而不是给动作语言加条件——这属于 1.31+ 的规格，不在本段。

## 证据

`cd .csiv && node exp_mab.cjs` 第 6 组：`Tabs{on_change:"hide:t2"}` 在 1.29.0 下 `handled=false`；
`grep -c on_change corpus.mbt` → 0 处出现在 Tabs 上。

```
- 来源: issues.jsonl  建议: （无）

### ISS-issuesjsonl-86b656ce [minor] M2-AD

canvas 绘制层只有 Tabs 段被像素判据覆盖：其余 30 个 kind 的浏览器实际绘制仍无任何判据（MAC-8 证明这类缺口代价高）

```
# D90：canvas 绘制层只有「Tabs 的段」被像素判据覆盖

## 事实

M2-AD 建起了从 canvas 缓冲读像素的能力（`tools/canvas_px.py`），但这一轮**只接了 Tabs 段**：

- `check_paint` P1–P83 全部跑在 `paint_layout.py` 产出的 PNG 上；
- P84–P89 是 canvas 侧唯一的像素判据，全部针对 `parent == Tabs` 的 `Button`（字/描边/选中环）。

也就是说，`lumen_canvas.js` 里这 30 个 kind 的绘制分支——Card 的圆角与阴影、
Image 的 fit/radius、ProgressBar 的分数段、Mask 的双层叠加、ScrollView 裁剪、
Palette 的 12 语义色、Text 的字重与色、Dialog 的居中与 `closable` 叉——
**至今没有任何一条判据读过浏览器真正画出来的像素**。

它们被检查的方式只有三种，都不是像素：

1. `check_api`（248 项/36 段）：调用契约与记账；
2. `check_pages`（3 页 0 错）：页面能加载、不抛错；
3. `check_paint`：Pillow 侧像素 —— 证明的是「参考实现画对了」，不证明「浏览器也画对了」。

MAC-8 已经用一次实证说明这个缺口有多贵：`edge` 恒 `true` 时，判定表、API、Pillow 像素
**全绿**，浏览器里那 1px 边照样在。同一类「判定对了但没照判定画」的缺陷，
在另外 30 个分支上目前一条都抓不到。

## 为什么本段不扩

每扩一个 kind 都需要三件事同时具备：该 kind 在 8 档或真语料里有**边界样本**（例如
Image 的 `fit` 四态在 canvas 侧没有单独成屏）、该 kind 的像素口径要在两侧**同构**、
以及噪声可分离（字体、抗锯齿、`shadowBlur` 在 canvas 与 Pillow 上不是同一套）。
这是逐 kind 的活，不是一次能铺开的。本段先把「链路 + 口径 + 变异能打红」这三件立住，
后面按 kind 铺就是同一套模板。

## 严重度

minor：现有 30 个分支都有 Pillow 侧像素判据兜着（同一份绘制意图），
积分风险在「两份实现分叉」而非「规则本身错」。但覆盖面账要记清——
现在不能声称「canvas 绘制层有像素判据」，只能说「canvas 侧的 Tabs 段有」。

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
| 21 | major | VERIFY | 门禁 17a 与用例 S20 判「诊断有没有点名某个 id」时用单字母 id 做子串断言，而父 id tabs 本身就含字母 a，msg.includes('a') 恒真：变异 MUT-3 把占位者 id 从 msg 里删掉后两条判据仍然全绿，MUT 存活 | M2-V 段内实证封闭：E-SELGROUP 的 msg 改成泛化文案后 check_api 的 17a 判据立即红（RESULT FAIL errors=1）、moon test 的用例 S20 在 m2i_wbtest.mbt:40 的 |
| 22 | major | METRICS | τ 结构性不可测不是缺数据而是字段名断层：度量.py 的 derive_mttr 只解析 at，记录问题.py 写的是 found_at（54 条全是时间戳），且其 note 写成「台账缺 closed_at」而实际 closed_at 有 49 条、缺的是记录时刻——方向说反 | M2-V 实测封闭：τ 统一走项目侧的检查器 tools/mttr.py（读 found_at 与 closed_at，跳过低于 major、仍开着、时间倒挂三类），本段实测 τ=0.0164 小时 / 样本 45 条，并把该值写进 obs |
| 23 | major | SETUP | 真语料 04_settings 第 3 行长期被 E1a 拒（Text 无 padding），且门禁逐行统计 100/101 与 T09 的 bad<=4 把它写成了基线——缺陷被驯化成期望 | 修语料而非放宽闸门：padding 交给 Row 容器承载、双份语料同改；门禁第 18e 段「11 屏全盘 rejected===0」与逐行 102/102、T09 的 bad==0 三道用例共同钉住，盒数 94→96 |
| 24 | major | GATE | Button 不在 containers 里但闸门允许挂子（往 Button 里挂 Text → rejected=0 无诊断），与「Button 是叶子」的说法不符 | 已收口（1.30.0，M2-AB）：非容器挂子从「rejected=0 无诊断」改为 **E1d 整行拒 + 报行号**（容器白名单写死在 check.mbt 的 containers 数组 = Column/Row/Stack/Scrol |
| 25 | major | GATE | Switch 永远画成「开着」：绘制层无 on 分支，on:false 得到开且无任何视觉线索 | 已修：lumen_canvas.js 与 paint_layout.py 的 Switch 分支改为按 b.on 取轨道色与圆钮位置（PRIMARY+右 / TRACK_OFF+左）。两侧色值统一到 #cbd5e1=(203,213,225 |
| 26 | major | GATE | Checkbox 永远空框：checked:true 与 false 画同一个框，checked 语义只到解析层没到像素 | 已修：两侧 Checkbox 分支按 b.on 画主色方块+两段折线白勾（joint=curve）或空框。门禁与用例两条：第 19a 段控制变量用例（同 label 只改 checked，差异键集合必须恰好等于 [on]）、第 19d 段（ |
| 27 | major | GATE | gate.py 没有任何构建步骤：check_api/build_viewer 读上一次构建的产物，mark_checked 改成恒 false 时 check_api 仍 RESULT OK（只 moon test 红）——已补第 0 道 build_js | 门禁补第 0 道 build_js：每次跑门禁先 moon build js 再拷产物到 assets/render/lumen_api.js，check_api/build_viewer 不再读上一次构建的残留；用例侧由 MUT-1/2  |
| 28 | major | VERIFY | 变异脚本被中断或并发时会把源码留在变异态：layout.mbt 停在 on=false、.bak 遗留，两进程同跑时文件在 in_list_of/false/true 间反复跳，moon test 时绿时红 | 变异检验改成 .csiv/mut_m2l2.py：带编号一次一处串行、原文只存内存不落 .bak、finally 必恢复；门禁收尾强制 moon clean + 全量重跑，否则红绿都不可信 |
| 29 | major | GATE | 变异检验的原地改写不可恢复：.bak 被沙箱吞掉、源码停在变异态，恢复后 _build 缓存仍指向变异体，出现「源码正确但 moon test 红 3 条」的假红信号，必须 moon clean 才现原形 | 同上：内存恢复 + 单条串行 + 收尾 moon clean 全量重跑三道规则，写进准出判据 E63 作为规则沉淀 |
| 30 | major | GATE | 跨边界判据未核对真实签名与回包字段：20d 把 dispatch 第三个参数当动作串（真签名是 dispatch(source,state,x,y)），20e 断言了只有 render 才有的 rejected 字段 | 20d 改成只测跨边界真能观察到的行为（点 Switch 翻、点 Button/Text 不翻、两开关互不影响），三动词幂等交 S26c 独占；20e 改用 state 与盒数。规则：写跨边界判据前先抄真实签名与回包字段清单，并入 E55  |
| 31 | major | GATE | 变异脚本被外部 kill 后源码停在变异态，且启动时无自检（E67 只约束 finally） | mut_m2m.py 增加 selfheal()：启动遍历 7 个变异，变异体在而原串不在就定点反向替换；恢复后强制重建两 target 与 api.js。判据升为 E69（自愈责任落在启动时，不只 finally）。检查器：python  |
| 32 | major | GATE | check_api 18 段在语料被整行拒时解引用 undefined 崩溃，红行数 0（假绿风险） | check_api.mjs 18a/21b/21c/21d 全部加空保护并显式 bad；dis1r 提到块外允许 null、18d 加前置断言。判据 E70：门禁取不到被测对象必须自己报红。门禁用例：重跑 MUT-7 现在输出 FAIL 1 |
| 33 | major | VERIFY | 变异脚本跨变异产物污染制造假 CAUGHT（canvas 侧变异读到上一条 .mbt 变异的残留产物） | 变异脚本每条变异前强制重建产物（源码与产物每次观测同源），已落进脚本注释作为规则；并新增判据「同一变异批量跑与单独跑结论必须一致」，重跑 8 条后 MUT-7 由门禁 22g 点名，红行原文含 ProgressBar 分支体，不再是残留产物 |
| 34 | major | GATE | canvas 侧绘制比例无任何判据：写死 0.4 时 8 道门禁全绿（MUT-7 MISS） | check_api 新增 22g 检查器（源码审计，明确标注弱判据）：canvas 的 ProgressBar 分支体必须含 b.prog，否则红并打印分支体；MUT-7 检验器从 check_paint 改到 check_api，重跑 C |
| 35 | major | RETRO | 度量项 p 被误用多轮：填的是「首轮走红率」，正确定义是「通过率」，历史 H 系统性低估约 0.05-0.10 | 本段起 p 按度量.py 的 LABELS「通过率 = 通过 ÷ 执行（跳过不计）」填（本轮 225/225 → 1.0），H 由 0.2272 纠正为 0.3626；历史条目不回填并在设计概要 §10 标注口径断层与不可横向比较；新增规则 |
| 36 | major | RETRO | schema 的 default 不进生成代码也无运行时消费者，靠门禁 23e 才成为契约 | 新增门禁 23e：读 schema 的 default 与盒表实测缺省逐组件比对，对不上即红；default 从此具备门禁约束力 |
| 37 | major | GATE | check_tests.py 的 DEFAULT_MIN_TESTS 停在 148 而多轮记录声称 161，闸门有 13 个用例余量 | 阈值改为 165 与 cmd/api 68，改完实测 check_tests.py 输出 PASS 165/165 与 PASS 68/68，规则：声称改基线必须附实测输出行 |
| 38 | major | test | M2-P 变异脚本自身两处缺陷：MUT-5 变异体没构成语义变更（假 MISS）、MUT-10 判据通道绑错（该走 check_api 却只跑 moon test） | 变异脚本改为：变异体必须构成语义变更（MUT-5 改分子）、判据通道按唯一能看见它的门绑定（MUT-10 走 check_api），并对 .mbt 变异强制先重建产物；重跑 11 条全 CAUGHT，用例已覆盖 |
| 39 | major | defect | Pillow 侧 ProgressBar 填充宽度用 round()（银行家舍入），与 canvas 的 Math.round 在奇数宽度+.5 比例时分叉 1 像素；语料宽度全偶数一直掩盖 | Pillow 侧改为整数 half-up (w*prog+500)//1000；check_paint 新增 41 宽 + prog=250 的分歧点用例，断言半像素点(10.5)是主色；变异 MUT-11 换回 round() 立刻红；规 |
| 40 | major | test | check_api 22f/24f 硬写版本号 1.18.0：bump 到 1.19.0 后两处红而代码正确（M2-O 只修了 21f，坏味道搬进了注释） | 门禁 22f/24f 改为读契约 apiVersion 比对，不再硬写；新增 25f 三来源比对（runtime/契约/源码常量 API_VERSION） |
| 41 | major | test | 25h 第一版判据判不出解析期钳位：目标实现与兜底实现都满足同一个断言，MUT-8 会 MISS | 门禁 25h 增加回包 state 文本断言 drag=t:0 / drag=t:1000；变异 MUT-8（去掉解析期钳位）由 MISS 转 CAUGHT |
| 42 | major | gate | ListTile 尾随在 Pillow 侧被画到画布外：w 已是像素坐标又乘一次 SCALE | paint_layout.py 的 tx 改为 x + w - 8*SCALE - tw（对齐量纲），check_paint 补第三条门禁断言「尾随在右端（右 60px 内有灰）」，MUT-8 左对齐变异由该断言 CAUGHT |
| 43 | major | gate | check_paint 副行判据容差/带区过松：副行改墨色仍判绿，MUT-6 首跑 MISS | check_paint 的 ink_band 容差收到 tol=6 且带区挪到 36..50（避开尾随字上半），门禁成对断言（有副行 ≥30 / 无副行 ≤4）；MUT-6 副行改墨色由 MISS 转 CAUGHT |
| 44 | major | VERIFY | M2-S 变异 MUT-7 绑错门：canvas 侧读了 wt 但不用，门禁全绿（靶门选了只渲 Pillow 的 check_paint，且 27i 只断言源码出现过 b.wt） | 检查器修复：check_api 第 27 段 27i 增加 wtPass 断言（Text 分支体内 b.wt 必须原样作为 text() 末参，正则 /,\s*b\.wt\)/，b.wt*0 即不匹配），变异脚本把 MUT-7 靶门由 ch |
| 45 | major | VERIFY | M2-T 变异 MUT-5 是无效变异：PIL 的 rounded_rectangle 自己钳 radius，绘制层不钳位画面一模一样，check_paint 全绿（MISS 的第三种原因：底层库把变异兜住了） | 检验器修复：MUT-5 从 Pillow 侧迁到 canvas 侧（canvas 的 rr() 不钳位会画出半径 128 的弧，行为可观测），靶门改 check_api，28i 增加 jsClamp 断言 Math.min(r0*S, Ma |
| 46 | major | VERIFY | M2-U 变异 MUT-9 首跑 MISS：变异体只改了 free 的条件没改返回体，行为根本没变（无效变异，E90 第二次命中，这次是脚本自己的错） | 检验器修复：变异体同时改条件与返回体（free 用 h 而非 ch）+ check_api 补 29k 断言 a.y 必须 110（按整盒算会得 130，两值可分辨，E83）；回归证据 mut_m2u.py 全量 10/10 CAUGHT、 |
| 47 | major | GATE | M2-U 撞出判据脆弱性：28j 钉死 contract.apiVersion === '1.22.0' 与 dispatchRules.length === 37，加一段就误红，红的原因与它想守的东西无关 | 检查器修复：28j 改为 ge(apiVersion,'1.22.0') + 模板存在性 + 规则存在性（不钉精确条数），并沉淀 E91「判据不许钉全局版本号与全局计数，只钉我引入的东西还在」；回归证据 check_api RESULT O |
| 48 | major | VERIFY | M2-S 用删功能补覆盖率：named_ink 删掉 primary 映射后 Named("primary") 静默等价于没写，Text.color 在 1.23.0 的全量审计里仍判 BLIND（我们自己造的「闸门认、链路不认」） | M2-V 修复并加严：palette() 成为唯一天色表（12 名），named_ink 与 check.mbt 的 KColor 分支读同一份，未知名一律闸门拒（E1b，诊断含「色板」与名字）；用例 A106-A113 七条钉住「能过闸门 |
| 49 | major | M2-X | hit_test 用 depth 近似命中顺序，覆盖层（对话框）上的点击落到后面被挡的行；05_dialog 实测 2px 网格 5232 点错 | 按 E94 改 hit_test 只按盒表顺序取最后一个包含点的盒；回归：check_api 32f 全 11 屏 2145 点采样分歧 0，A135/A136/A138 + A140 用例守着，MUT-1 退回 depth 法实测红 8  |
| 50 | major | implementation | corpus 11 屏一个 Card 都没有，两侧 Card 绘制分支从 M0 起零像素覆盖 | 门禁补口：check_paint 新增 P56-P62（自建 Card 屏，同 P52 范式），盒数不动；MUT-4/5/9/10 四条变异只挂在 Pillow 侧像素判据上，规则与检查器同步写入契约第 44 条 |
| 51 | major | dev | Tabs.active / Tabs.count 是第十二例：八种写法盒表逐字节相同，两侧源码各 0 次，且 11 屏语料 0 个 Tabs（09_tabs 是 Row+3 Ghost Button 手搭） | 盒加第30/31字段 tabs/tab + 两侧 Tabs 分支重写；用例 A154-A164、检查器 34a-34k 与 P63-P69 覆盖，变异 13 条全 CAUGHT |
| 52 | major | dev | 闸门无跨字段层：count: 2 + active: 5 两个值各自合法、合起来无意义，rej=0 被放过，走到绘制层会画出盒外指示条 | 新增 E3 跨字段错误码（check_file 计入 fatal），规则两条；用例 A159-A161 + 检查器 34g 回归 |
| 53 | major | RETRO | 台账 found_phase 错标：D56（M2-S 用删功能补覆盖率，VERIFY 阶段发现）被写成 post-release，让 e 从 0 变成 0.011、H 从 0.3626 掉到 0.3469——一个字符串字段动了 4.4% 的权重；项目从未上线 | M2-AF 用 tools/fix_phase.py 单向纠错：#88 由 post-release 改为 pre-release，留 phase_fix{from,to,why,evidence,at}；新增第 10 道 check_ph |
| 54 | major | IMPL | Tabs 从 M0 起是叶子：段收下了、不排、不报错、不下盒表——写下的结构被静默吞掉（闸门认链路不认第一次出现在结构层） | 规则：Tabs 进 containers，段=真子节点，段位由布局核边界式等分（E97/E98）；段选中初值由 Tabs.active 派生（E99），state 只覆盖被触碰的同父组。回归：A165–A173 九条（先红 6 条后转绿）、 |
| 55 | major | IMPL | M2-Z 的 E3 第一条（有 active 无 count → 拒）拿跨行事实做单行判定，真实语料一写 Tabs{active:0} 就把合法程序拒掉一行（逐行闸门 101/102） | 规则：E3 的槽位一致性全部收进结构层（有子=子数、无子=count），撤掉「有 active 无 count」这条单行判定；active 域只跟有效槽位数比。回归：A159 改为「不拒且 tabs/tab 恒 -1」，check_api  |
| 56 | minor | SCHEMA | schema 源用 JSON 而非立项书写明的 YAML，无法写注释 | 已处置：规格卡-M0-A §三 ADR-001 记录选型依据（JSON 零依赖）与复评条件；不是缺陷而是决策 |
| 57 | minor | TEST | FK 未派生 Eq/Debug，assert_eq 编译失败导致首轮红灯不是行为红灯 | 已修：给 FK 加 #derive(Eq, Debug)；由 T02（断言 id.k == KStr）钉住，编译期缺派生即红 |
| 58 | minor | LEX | MoonBit String[i] 返回 UInt16 而非 Char，词法层全部改写为码点比较 | 已修：词法层全部改码点比较（is_space/is_word/is_digit 按 32/97/48 判定），由 T05/T06/T15/T16 等解析用例集体钉住；README 与阶段0附录A.7 记录踩坑 |
| 59 | minor | LAYOUT | Row 内 Text 默认撑满可用宽，08_profile 画布溢出到 1008x1303 | 已修：Row 内 Text 改取内在宽度（字数×字号，夹 [20,可用宽]），emit 收显式尺寸；由 L13、L15 钉住（08_profile 1008→360 宽） |
| 60 | minor | TOOLING | cobertura 里是 basename，git diff 是仓库相对路径，cΔ 直接算成不可测 | 已处置：在 .csiv/cov.sh 里给 basename 补 probe/lumen-moon/ 前缀后再算 cΔ，产出 c=0.7402；口径写进规格卡 M0-B §六 |
| 61 | minor | LANG | MoonBit 没有 Array<T> 写法，必须 Array[T]，否则 [3002] | 已修：layout.mbt 全量改 Array[T]；编译错误 [3002] 由 moon test 全绿钉住（37/37） |
| 62 | minor | TOOLING | moon test -enable-coverage 被拒，必须双横线 --enable-coverage | 已处置：改用 --enable-coverage 双横线，生成 .csiv/coverage.xml 并据此算 cΔ；命令写进 cov.sh 可复现 |
| 63 | minor | LAYOUT | Dialog 子内容从内容区顶部开始，按钮压住标题文字 | 已修：新增 title_h_of，Dialog 有标题时内容区下移 30；由 L19 钉住，05_dialog 标题不再被按钮压住 |
| 64 | minor | TOOLS | 内置浏览器标签页 viewport=0x0，screenshot 报 BUA page viewport unavailable | 已处置：取证改用 Chrome --headless=new --screenshot，命令写入 M0-C 段与 README，可复现 |
| 65 | minor | M0-D | 抽出 lumen_canvas.js 后 viewer.html 漏引该脚本，离线页白屏 | viewer.html 补引 lumen_canvas.js 并置于 viewer.js 之前，canvas_8screens.png 复核 8 屏/62 盒/越界 0 |
| 66 | minor | M0-D | 页面内运行靠劫持 console.log 取结果，非稳定接口 | M1-A 已给布局核装上导出符号：cmd/api 以 foreign_library + options(link js iife) 导出 lumen_layout/lumen_check/lumen_corpus，页面改调 window. |
| 67 | minor | M0-D | Dialog 覆盖层尺寸未定：宽撑满全屏、高与画布差 14px | CR-002/B13：Dialog 宽=min(父宽,max_width 缺省 320)，在 Stack 内水平+竖直居中；L20 用例钉住（含窄父级反向）；05 屏由 360x122@(0,0) 改为 320x122@(20,7)，moo |
| 68 | minor | M1-A | js 导出默认 esm 格式在 file:// 下被 CORS 拦，页面无法双击打开 | cmd/api 改用 format=iife（globalThis 导出），live/play 两页复核可 file:// 直开；check_pages.py 增加 lumen_api.js 加载顺序校验 |
| 69 | minor | M+B | PowerShell 里 node ... / Select-Object -First N 会提前掐断上游进程，$LASTEXITCODE 读到 0，反向验证看起来像没失败 | 已沉淀：docs/规格卡-M1-B-单次调用与版本.md 第三节写明反向验证必须先 / Out-String 再取 $LASTEXITCODE（并附首次误读 rc=0 的实测）；本轮全部反向验证已按此口径取得真实 rc=2 |
| 70 | minor | M+C | 单趟解析只省 0.7% 时间（2.42→2.40 ms/8 屏），不值当性能卖点 | 已沉淀为规则：docs/规格卡-M1-C 第二节给出 2.40 vs 2.42 ms 对照并写明「不许当性能优化卖点，价值是几何与诊断同源」，避免下次有人拿它做提速结论 |
| 71 | minor | M+D | A11 首版用例让按钮 toggle 自己：点一次按钮消失，第二次无处可点，往返用例前提就错了 | 已修并沉淀：A11 改为 toggle:panel 的开关往返用例，断言 state 由 hidden=panel 回到空串且 panel 盒回到盒子表；规格卡 M1-D 第三节记录该前提错误 |
| 72 | minor | M2-A | 语料 09_tabs 首版把面板平铺成兄弟，隐藏标题文本后列表行仍留在屏幕上 | 已修：09_tabs 每个面板包一层 Column，藏容器即藏子树（盒数 15→8）；判据 E22 + 用例 A17/A19 |
| 73 | minor | TASK | regen_layouts.ps1 把屏数写死 1..10，加第 11 屏后静默少落一份 | tools/regen_layouts.ps1 改成 for(;;) 循环、layout <n> 回 error 才停，并打印 total screens；实测输出 11 屏（layout_11_form.json boxes=10 ph= |
| 74 | minor | VERIFY | 11g 门禁用例拿 max_chars=10 的 bio 测 13 码点串，被合法截断判成失败 | 用例改用刚好 10 个字且含全部五个分隔符的 a~;b,c:d=e，实测 PASS 值内转义：state=value=bio:a~0~1b~2c~3d~4e，回读 label 一字不差。沉淀物：准出判据 E34 写明「先按码点截断、后转义」 |
| 75 | minor | RELEASE | live.html 逐屏渐进绘制，Chrome 无头 --virtual-time-budget=6000 抢跑，只截到第一屏（28KB） | Chrome 无头预算 6000→20000；沉淀物：README「M2-D 首屏真输入」节的截图坑 + 判据「stats 行必须写 11 屏」，实测 canvas_live.png 172KB/11 屏/盒合计 100 |
| 76 | minor | VERIFY | check_tests.py 基线写 93/41，实际默认包集 96（foreign_library 已被默认收集） | 基线改 DEFAULT_MIN_TESTS=96 与 cmd/api 41；沉淀物：check_tests.py 自身「所有含测试的包都已登记」+ 本文件 rc=0 输出 96/41（按脚本收集口径复核，不用心算单包数） |
| 77 | minor | VERIFY | A10 数盒用 count_of 数 "id": 把回包头部的 hit id 也算进去（10!=9） | 改用 boxes_part(r) 只数盒表；沉淀物：cmd/api/m2d_wbtest.mbt 的 A10（41/41 绿）+ 门禁 12c 同口径（数 boxes.length） |
| 78 | minor | VERIFY | A05 把 "version":"1.6.0" 写死在断言里，升版就用例红——判据抄了产物里的常量 | 断言改成 count_of(one, "\"version\":\"" + lumen_version() + "\"")，从产物自证不抄常量。沉淀物：api_wbtest.mbt A05 新写法（旧断言在升版时实测必红，新断言绿） |
| 79 | minor | VERIFY | S13 期望「max_chars 10 注入 13 码点得 10 个点」实测 12 个：截断只在输入侧，with_values 可注入任意长 | 显示层也按 max_chars 钳一次（field_text 内 trunc_chars），对合法输入无影响。沉淀物：用例 S13（emoji 4 码点→4 点、超长注入被钳）+ 门禁 13c（9 码点 + max_chars 4 → 4  |
| 80 | minor | VERIFY | 门禁 13c 首版拿「Column 上写 secure:true 应被忽略」当判据，实际 check 拒整行、lumen_input 返回 rejected，用例自己崩 | 判据改成「相邻非 secure 框一个点都没有」，同时钉作用域与截断顺序。沉淀物：check_api.mjs 第 13 段 13c 现写法（守卫值与断言都在同一段） |
| 81 | minor | VERIFY | apply_action 收的是过滤后的可见树，show 在可见树上问不出「目标是否存在」「谁挡着它」 | dispatch 改传完整 AST + 契约第 20 条 + A12/A17/A19 回归绿 |
| 82 | minor | VERIFY | A13 首版又用无状态 center_of 取坐标（同一坑第二次），红在 handled 而非语义 | m2f_center(src,hidden,id) 函数化 + 门禁 14 段统一 helper |
| 83 | minor | VERIFY | selected:true 没有分组校验：两个同父兄弟都写就两个都亮（实测 state=selected=a,b），M2-A 的 select 动作却互斥 | check_file 加 sel_groups 跨行约束：同父第二个 selected:true 整行拒（rejected+1 + diag E-SELGROUP，msg 点名父 id 与占位者 id），顶层不参与、selected:fal |
| 84 | minor | VERIFY | 规格卡 M2-H 写「variant 大小写不敏感，GHOST 也认」，实测语法闸门整行拒绝（rejected=1，节点不进盒表），tone_of 里的 to_lower 归一化永不执行 | 规格卡 §2.5/§5/§8.2 改成实情（variant 精确拼写，GHOST 整行被 check 拒），tone_of 删掉永不执行的 to_lower 并加注释说明闸门更早更严；门禁 16d「GHOST 被闸门整行拒绝（不静默回落 p |
| 85 | minor | VERIFY | A21 数回包里 "en":false 出现次数得 2!=1：回包合法地同时含派发结果与盒表，判据对象选错（E55 第四次） | 用例改为带前缀上下文的定点匹配 ("hit":true,"id":"del")，E55 增补「同一字段在回包内合法多次出现」这一变种 |
| 86 | minor | VERIFY | E55 第五次：首判未做控制变量，把 label 差异当成 checked 生效的证据 | 已固化为判据规则：准出判据 E59 第五条——判「两盒差异来自哪个字段」必须控制变量，且必须同时断言差异键集合恰好等于目标字段，只断言 a.on != b.on 不够（那还是「有差异就算对」）。落到资产：check_api 19a 的 di |
| 87 | minor | VERIFY | 口径变更未同步旧用例：M2-K 的 S25b 用空 state 触发滚动，在「state 是唯一真相」下空 state 等于全关，用例失效 | S25b 改走真实链路（先 encode_state(init_state(nodes)) 再递回 dispatch）；规则：口径变更时必须先全量找出依赖旧口径的用例并改到新链路，否则全绿只是巧合，并入 E63 |
| 88 | minor | VERIFY | 21d 判据把 toggle 语义写成连点两次不变；A29/A30 的 en 计数误判字段定义域 | 21d 改为断言副作用不漂移（第一次 checked=agree;disabled=submit，取消后 disabled=submit 且 en 仍 false）；A29/A30 的 en:true 计数改为 3 并注明 en 对每个盒都 |
| 89 | minor | VERIFY | A33/A34/A35 用盒尾切片数 prog，被 root 干扰（该字段对每个盒都存在） | A33/A34 改用 box_field 按 id 取值并额外断言 root 的 prog=0；A35 改遍历 @lib.corpus() 与断言屏数==11 的用例，不再硬编码屏名；口径补进 E55 判据纪律「字段定义域」规则一条 |
| 90 | minor | VERIFY | A38 断言错误码写错：E1b 应为 E1a（E1a=组件无该字段，E1b=值非法） | A38 三条断言改用 E1a（实测 diags 而来）；判据纪律加规则：断言错误码前必须实跑一次看真实 diags，不许凭记忆选码 |
| 91 | minor | gate | check_api 24j 源码审计未剥注释，被分支里那句「原来写死在 x + w / 2」的注释骗成 FAIL（假阳） | 24j 判前先剥 // 注释；检查器已修，并在注释里留下首次 FAIL 原文作回归用例 |
| 92 | minor | retro | check_api 21f/22f 把 API 版本硬写在断言里，每个里程碑 bump 都要手改 N 处；已把 21f 改为读契约比对 | 21f 改为读 schema/api-contract.json 的 apiVersion 比对（不硬写），硬写守卫集中在最新段 24f 的检查器；规则入准出判据 |
| 93 | minor | M2-V | E91 的反例在 M2-V 又出现两处：m2k/m2l wbtest 钉死 1.23.0、check_api 29i 钉死版本与规则条数，升级即误红，红点不指向本段任何真实风险 | M2-V 已修：m2k/m2l wbtest 改为只断形状，check_api 29i 改为 n==27 && rules>=38 && 第38条存在性，30h 改用 s30Ge 做数字比较（字符串字典序会把 1.9.0 判成大于 1.24 |
| 94 | minor | M2-V | 变异检验里的产物同步噪声会冒充目标红：MUT-9 首条红是 js 与 native 盒表不一致（因变异只重建 js），与变异内容无关，已改为只认目标判据红行并单列噪声计数 | M2-V 已修：mut_m2v.py 增加 NOISE 过滤，只认目标判据红行（30x/27x/m2v_wbtest）并把产物同步类红单列计数，不计入 CAUGHT；沉淀为变异脚本的口径规则（E88/E90 补充：门禁同时含目标判据与一致性 |
| 95 | minor | M2-W | Dialog.mask 是第九例「闸门认、链路不认」：schema 与校验都完备（非 Dialog 写它 E1a、非 bool 写它 E1b），但盒表 27 字段里没有 mask、两个绘制后端一处都没有 | 盒加第 28 字段 mask + 两侧绘制分趟（E93）+ 用例 A114-A124 与 check_api 31a-31j + check_paint P48-P51 像素判据 + 变异 mut_m2w 10/10 |
| 96 | minor | M2-W | E91 新增 5 处同型反例：m2k/m2l/m2p 与 check_api 的 22f/24f/29i/30h 把「盒尾巴整串」或「27 字段」写死，加第 28 字段 mask 后一次红 5 条，而代码是对的 | 5 条用例改为 box_field 按盒取字段、m2p 改用边界计数检查器 m2w_field_count、check_api 四处改为 shapeOk+fieldBefore 读契约；规则侧 E91 反例扩到 12 处 |
| 97 | minor | M2-W | 变异首轮 3 条 MISS：mask_of 的 kind 守卫无样本（语料里没有非 Dialog 写 mask）、canvas 的 maskSplit 只有源码审计（语义变了文本还在），判据没有区分力 | 补用例 A123/A124 绕过闸门钉 kind 守卫 + check_api 31i/31j 行为判据（导出 maskSplit 直接喂盒表）；重跑变异 10/10 CAUGHT |
| 98 | minor | M2-X | check_api 有 8 处钉死盒数 96（E91 第 19 处反例），加一个盒就让 7 条无关断言同时红 | 规则修正：判据不许钉全局计数（E91），check_api 改用 layout_*.json 累加的 nativeBoxes 作基准；检查器 7 处 === 96 全部改掉，E91 反例清单 19 处清零，门禁 check_api 202  |
| 99 | minor | M2-X | canvas 的 Close 分支画了没人验：删掉 fillText 一行，10 道判据全绿（变异 MUT-8 首轮 MISS） | 门禁补口：check_api 新增 32m（drawBox 喂假 ctx，断言 fillText("×") + fillStyle=MUTED_INK + font 32px）与 32n（vis=false 不画）；用例回归守两侧；变异 M |
| 100 | minor | M2-X | 窄 Dialog（w<52）的叉钳位分支无样本，变更覆盖率首测 15/16 | 用例补口：新增 A141（Dialog width Px(40)，断言 close.x==d.x+4 且不出框）；变更覆盖率复测 c=1.0（16/16），check_tests 下限 240→258 |
| 101 | minor | gate | check_api 28f 把「非 Image」写死成白名单，Card 合法带 radius 会红（E91 家族） | 规则与检查器同步：28f 语义改为三张白名单（fit⊆Image、radius⊆Image∪Card、elev⊆Card），MUT-1 由新增的 33d 抓到，回归 214 项全绿 |
| 102 | minor | implementation | 加第 29 字段的盒复制点实为 5 处，PowerShell 按 CRLF 的 replace 对 LF 文件静默失效 | 用例与回归：Box 新增字段后所有 struct 字面量编译期强制写全（主防线），补 fix_m2y_copies.py 幂等脚本（按 r?n 匹配）作辅助防线；moon test 270 绿、scroll.mbt 只增 2 行 |
| 103 | minor | gate | P61 初版取样离边缘 18px，offsetY=0 的实现也能过（MUT-6 首轮 MISS） | 门禁补口：P61 取样改到贴身 6px（下边落在偏移后矩形内部、上边在外部），实测正常 10.85、MUT-6 1.18，阈值 1.5；检查器已改并复跑 62 项红 0 |
| 104 | minor | gate | MUT-7 是等价变异：阴影被盒的不透明填充覆盖，「溢进盒内」在 Pillow 侧不可观测 | 规则：变异体语义必须不同（E90），换成语义真不同的「阴影画在盒之后」，实测 CAUGHT（盒内 255→203）；检查器不许绑中间层，paint_layout 的调用点加注释说明阴影必须在 draw_box 之前 |
| 105 | minor | schema | Tabs.active 的 schema 域上界写成 32，但 active<count<=32 使 32 永远取不到：域边界应由能否被合法组合取到定义 | schema 上界收到 31 并写 note；契约第 47 条同步；A160/A161 回归不变 |
| 106 | minor | tooling | 变异脚本多行锚点在 CRLF 文件上静默不匹配（5 条白跑一轮），且 skip 不计入汇总，退出码仍为 0 | 规则：read/write 归一 LF 并按原行尾恢复；门禁：汇总行分三段且 skip 显式计数，退出码非零。用例：重跑后 5 条全部落到预期判定 |
| 107 | minor | gate | check_api 34d 判据单位错：drawKind 收到的 w 已是像素，期望值却用逻辑宽度算（90 vs 180） | 34d 期望宽改为 trunc(w*2*3/4)-trunc(w*2*2/4)；检查器重跑 PASS |
| 108 | minor | gate | 数数量的判据抓不到位置错：累加式等分在整除时位置完全正确，MUT-4 首轮 MISS；补 34k / P69 位置判 | 检查器：新增 34k 与 P69 逐条比对分隔线位置；回归：变异 MUT-4/13 重写后均 CAUGHT（13/13） |
| 109 | minor | tooling | 审计脚本按单字段独立变体测，跨字段依赖字段（Tabs.active）在无 count 基线上误报 REJECT | 规则：BASE 基线须满足同组件跨字段约束（Tabs 带 count:32 让 active 两候选都合法）。回归：审计 REJECT 0、VISION 56、BLIND 9；检查器 check_ledger RESULT OK |
| 110 | minor | IMPL | 窄段没有降级策略：96 宽 32 段（每段 3px）时分隔线抽稀到 0，但段自身的 Ghost 描边糊成一片、label 直接溢出 | 1.31.0 落地二值可见降级：textW<=段宽-8 才画字、段宽<8 不画描边、段宽<12 不画选中环；门禁 check_paint 新增 P77–P83 七条像素判据（含跨端判定表 15 组逐组一致）；规则写入准出判据 E102；变异 |
| 111 | minor | M2-AB | mut_ab.py v1 把编译失败记成 SURVIVED（缺 Total tests 校验） | 脚本已改：v2 先校验 Total tests: 行，缺失即判 BUILD-ERR（不算 CAUGHT）并打印前 4 行编译错误。回归：本段 15 条变异重跑 15/15 CAUGHT、0 SURVIVED、0 BUILD-ERR（.csi |
| 112 | minor | M2-AC | D80 归因错：窄段糊片来自 label 溢出（蓝跨度恒为段宽 2 倍）而非分隔线抽稀；描边在 3~6px 格里把整格染满 | 归因已按八档实测更正并写进规格卡 §1.1 与 D86 证据档：蓝跨度恒为段宽 2 倍=label 居中不裁；分隔线抽稀无辜。据此定的降级规则由 check_paint P77–P83 七条像素判据钉住（96/16 中部蓝=0、96/32  |
| 113 | minor | M2-AC | canvas 侧窄段降级无像素判据：MAC-8（edge 恒 true）SURVIVED；与 D79 同一缺口 | 新增 tools/canvas_px.py 采集 canvas 真像素（页内 getImageData，一次 chrome 抓九屏），check_paint 增 P84–P89 共 6 条判据（83→89 项），口径与 Pillow 侧 g |
| 114 | minor | M2-AD | canvas 像素判据无法区分「不可测」与「像素真错」：chrome 缺失时 P84–P89 全红，变异/门禁读不出原因类型 | 已修：check_paint 三态化（不可测打 [SKIP] 不计红、TOTAL 追加 skip s、有 skip 仍退 3）；canvas_px._chrome() 支持 LUMEN_CHROME=none 强制不可测；gate 新增第  |
| 115 | nit | M2-AB | E1d 第一版「不动点迭代」的连带分支不可达（变异 AB-9 暴露） | 规则：E1d 改成单趟 for（删 gone/changed/while），注释写明「父都在同一批 keep 里，一趟就够」。回归：moon test 301/301 绿；变异 AB-9 换成「E1d 只对 Button 生效」后 CAUG |
| 116 | nit | M2-AB | A178 初版挑错失败样本：hide:nope 是成功的空操作 | 规则：A178 的失败样本改用 show:nope（show 要求目标存在）。回归：moon test 301 绿 + 变异 AB-6「on_change 失败就回滚本体」红 S27f/A178。检查器：A178 断言终态 state==s |
| 117 | nit | M2-AE | 判据名内嵌失败原因，三态下 [SKIP] 行原因被打印两遍 | 已修：判据名改固定形态、读数取不到留空、原因只在 [SKIP] 后缀出现一次；门禁 tools/check_skip.py S1 的用例钉住 [SKIP]x6 且无 [FAIL]，三态文案不再重复 |
| 118 | nit | METRICS | 技能侧度量字段 misplacedTimeInFoundAt 名不副实：名字指「阶段塞进 found_at」，实际是 19 条「有合规时间戳、缺 found_phase」 | 记项目账不在本段改技能（改度量字段要单独一轮回归）；本项目侧 output 统一用 unphased；已在 .csiv/iss_maf_1.md 留建议与兼容方案 |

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

#### ISS-issuesjsonl-1e597ae8 [major] VERIFY（closed）

门禁 17a 与用例 S20 判「诊断有没有点名某个 id」时用单字母 id 做子串断言，而父 id tabs 本身就含字母 a，msg.includes('a') 恒真：变异 MUT-3 把占位者 id 从 msg 里删掉后两条判据仍然全绿，MUT 存活

- 处置: M2-V 段内实证封闭：E-SELGROUP 的 msg 改成泛化文案后 check_api 的 17a 判据立即红（RESULT FAIL errors=1）、moon test 的用例 S20 在 m2i_wbtest.mbt:40 的 contains 断言红；两条判据现在都用完整 token（tabs / tab_first / 反向 tab_second），单字母子串恒真的旧写法已被替换，沉淀为门禁 17a + 用例 S20 的双向断言

#### ISS-issuesjsonl-3aca091a [major] METRICS（closed）

τ 结构性不可测不是缺数据而是字段名断层：度量.py 的 derive_mttr 只解析 at，记录问题.py 写的是 found_at（54 条全是时间戳），且其 note 写成「台账缺 closed_at」而实际 closed_at 有 49 条、缺的是记录时刻——方向说反

- 处置: M2-V 实测封闭：τ 统一走项目侧的检查器 tools/mttr.py（读 found_at 与 closed_at，跳过低于 major、仍开着、时间倒挂三类），本段实测 τ=0.0164 小时 / 样本 45 条，并把该值写进 obs 由度量.py 采信；同时定下门禁纪律：每次度量必须带实测 tau，度量.py 的 derive_mttr 缺口按用户拍板不修技能本体

#### ISS-issuesjsonl-ef3a5379 [major] SETUP（closed）

真语料 04_settings 第 3 行长期被 E1a 拒（Text 无 padding），且门禁逐行统计 100/101 与 T09 的 bad<=4 把它写成了基线——缺陷被驯化成期望

- 处置: 修语料而非放宽闸门：padding 交给 Row 容器承载、双份语料同改；门禁第 18e 段「11 屏全盘 rejected===0」与逐行 102/102、T09 的 bad==0 三道用例共同钉住，盒数 94→96

#### ISS-issuesjsonl-d0c193ce [major] GATE（closed）

Button 不在 containers 里但闸门允许挂子（往 Button 里挂 Text → rejected=0 无诊断），与「Button 是叶子」的说法不符

- 处置: 已收口（1.30.0，M2-AB）：非容器挂子从「rejected=0 无诊断」改为 **E1d 整行拒 + 报行号**（容器白名单写死在 check.mbt 的 containers 数组 = Column/Row/Stack/ScrollView/Dialog/Card/Tabs）。实测真相修正：这条原本记为「Button 可挂子」，1.30.0 起点实验证明是「挂了等于没挂」（mounted 照算、盒表少一个、零诊断），所以不是「可挂」而是「静默失效」。回归与检查器：moon 侧 A180（Button 挂 Text → rejected=1 / code=E1d / line=3 / nodes=2 / mounted=2）、A181（7 容器各挂一子零拒 + 父不存在仍 E2 软失败）、A182（Button→Text→Text 两行都拒）；JS 调用面 36g/36h/36i；变异 AB-12（把 Button 也加进容器集）→ 红 A180/A182，AB-9（E1d 只对 Button 生效）→ 红 A180/A182。门禁：check_api 第 36 段 + gate.py 八道全绿。

#### ISS-issuesjsonl-e999e4ed [major] GATE（closed）

Switch 永远画成「开着」：绘制层无 on 分支，on:false 得到开且无任何视觉线索

- 处置: 已修：lumen_canvas.js 与 paint_layout.py 的 Switch 分支改为按 b.on 取轨道色与圆钮位置（PRIMARY+右 / TRACK_OFF+左）。两侧色值统一到 #cbd5e1=(203,213,225)，未沿用 py 侧 BORDER=(209,213,219)。判据两条：check_api 第 19b（on:true→true、on:false→false、不写→false 默认关）与 check_paint 四态像素「Switch 关着是灰轨道 / 开在右关在左」（12 项）；变异 MUT-4 把 paint 的 on 写死 True，check_paint 立刻红，证明该门禁真的守这条。

#### ISS-issuesjsonl-722129da [major] GATE（closed）

Checkbox 永远空框：checked:true 与 false 画同一个框，checked 语义只到解析层没到像素

- 处置: 已修：两侧 Checkbox 分支按 b.on 画主色方块+两段折线白勾（joint=curve）或空框。门禁与用例两条：第 19a 段控制变量用例（同 label 只改 checked，差异键集合必须恰好等于 [on]）、第 19d 段（同父两个 checked 合法、rejected=0），第 7 道门禁 check_paint 四态像素「Checkbox 勾上是主色填充 / 没勾不是主色」；变异检验 MUT-1/MUT-2 把 on_of 写死 true/false，19a 分别报 [true,true,[]] 与 [false,false,[]]，证明该门禁真的守这条。

#### ISS-issuesjsonl-2e521035 [major] GATE（closed）

gate.py 没有任何构建步骤：check_api/build_viewer 读上一次构建的产物，mark_checked 改成恒 false 时 check_api 仍 RESULT OK（只 moon test 红）——已补第 0 道 build_js

- 处置: 门禁补第 0 道 build_js：每次跑门禁先 moon build js 再拷产物到 assets/render/lumen_api.js，check_api/build_viewer 不再读上一次构建的残留；用例侧由 MUT-1/2 复验（改实现不重建时 check_api 必红）

#### ISS-issuesjsonl-6a43573a [major] VERIFY（closed）

变异脚本被中断或并发时会把源码留在变异态：layout.mbt 停在 on=false、.bak 遗留，两进程同跑时文件在 in_list_of/false/true 间反复跳，moon test 时绿时红

- 处置: 变异检验改成 .csiv/mut_m2l2.py：带编号一次一处串行、原文只存内存不落 .bak、finally 必恢复；门禁收尾强制 moon clean + 全量重跑，否则红绿都不可信

#### ISS-issuesjsonl-a8008f80 [major] GATE（closed）

变异检验的原地改写不可恢复：.bak 被沙箱吞掉、源码停在变异态，恢复后 _build 缓存仍指向变异体，出现「源码正确但 moon test 红 3 条」的假红信号，必须 moon clean 才现原形

- 处置: 同上：内存恢复 + 单条串行 + 收尾 moon clean 全量重跑三道规则，写进准出判据 E63 作为规则沉淀

#### ISS-issuesjsonl-08e7a9d6 [major] GATE（closed）

跨边界判据未核对真实签名与回包字段：20d 把 dispatch 第三个参数当动作串（真签名是 dispatch(source,state,x,y)），20e 断言了只有 render 才有的 rejected 字段

- 处置: 20d 改成只测跨边界真能观察到的行为（点 Switch 翻、点 Button/Text 不翻、两开关互不影响），三动词幂等交 S26c 独占；20e 改用 state 与盒数。规则：写跨边界判据前先抄真实签名与回包字段清单，并入 E55 条文

#### ISS-issuesjsonl-c0562d2f [major] GATE（closed）

变异脚本被外部 kill 后源码停在变异态，且启动时无自检（E67 只约束 finally）

- 处置: mut_m2m.py 增加 selfheal()：启动遍历 7 个变异，变异体在而原串不在就定点反向替换；恢复后强制重建两 target 与 api.js。判据升为 E69（自愈责任落在启动时，不只 finally）。检查器：python .csiv/mut_m2m.py 7 全链复跑 7/7 CAUGHT

#### ISS-issuesjsonl-d00701ed [major] GATE（closed）

check_api 18 段在语料被整行拒时解引用 undefined 崩溃，红行数 0（假绿风险）

- 处置: check_api.mjs 18a/21b/21c/21d 全部加空保护并显式 bad；dis1r 提到块外允许 null、18d 加前置断言。判据 E70：门禁取不到被测对象必须自己报红。门禁用例：重跑 MUT-7 现在输出 FAIL 18a 目标盒 sub 根本不存在（rejected=1）

#### ISS-issuesjsonl-b9565068 [major] VERIFY（closed）

变异脚本跨变异产物污染制造假 CAUGHT（canvas 侧变异读到上一条 .mbt 变异的残留产物）

- 处置: 变异脚本每条变异前强制重建产物（源码与产物每次观测同源），已落进脚本注释作为规则；并新增判据「同一变异批量跑与单独跑结论必须一致」，重跑 8 条后 MUT-7 由门禁 22g 点名，红行原文含 ProgressBar 分支体，不再是残留产物的间接红

#### ISS-issuesjsonl-08d91bcc [major] GATE（closed）

canvas 侧绘制比例无任何判据：写死 0.4 时 8 道门禁全绿（MUT-7 MISS）

- 处置: check_api 新增 22g 检查器（源码审计，明确标注弱判据）：canvas 的 ProgressBar 分支体必须含 b.prog，否则红并打印分支体；MUT-7 检验器从 check_paint 改到 check_api，重跑 CAUGHT

#### ISS-issuesjsonl-041a8ccf [major] RETRO（closed）

度量项 p 被误用多轮：填的是「首轮走红率」，正确定义是「通过率」，历史 H 系统性低估约 0.05-0.10

- 处置: 本段起 p 按度量.py 的 LABELS「通过率 = 通过 ÷ 执行（跳过不计）」填（本轮 225/225 → 1.0），H 由 0.2272 纠正为 0.3626；历史条目不回填并在设计概要 §10 标注口径断层与不可横向比较；新增规则「填任何度量项前先读度量.py 的 LABELS 与 sign，口头别名不算」

#### ISS-issuesjsonl-99e789d5 [major] RETRO（closed）

schema 的 default 不进生成代码也无运行时消费者，靠门禁 23e 才成为契约

- 处置: 新增门禁 23e：读 schema 的 default 与盒表实测缺省逐组件比对，对不上即红；default 从此具备门禁约束力

#### ISS-issuesjsonl-10dc3de1 [major] GATE（closed）

check_tests.py 的 DEFAULT_MIN_TESTS 停在 148 而多轮记录声称 161，闸门有 13 个用例余量

- 处置: 阈值改为 165 与 cmd/api 68，改完实测 check_tests.py 输出 PASS 165/165 与 PASS 68/68，规则：声称改基线必须附实测输出行

#### ISS-issuesjsonl-6a10edb8 [major] test（closed）

M2-P 变异脚本自身两处缺陷：MUT-5 变异体没构成语义变更（假 MISS）、MUT-10 判据通道绑错（该走 check_api 却只跑 moon test）

- 处置: 变异脚本改为：变异体必须构成语义变更（MUT-5 改分子）、判据通道按唯一能看见它的门绑定（MUT-10 走 check_api），并对 .mbt 变异强制先重建产物；重跑 11 条全 CAUGHT，用例已覆盖

#### ISS-issuesjsonl-510df20e [major] defect（closed）

Pillow 侧 ProgressBar 填充宽度用 round()（银行家舍入），与 canvas 的 Math.round 在奇数宽度+.5 比例时分叉 1 像素；语料宽度全偶数一直掩盖

- 处置: Pillow 侧改为整数 half-up (w*prog+500)//1000；check_paint 新增 41 宽 + prog=250 的分歧点用例，断言半像素点(10.5)是主色；变异 MUT-11 换回 round() 立刻红；规则 E79 入准出判据

#### ISS-issuesjsonl-e0c38c60 [major] test（closed）

check_api 22f/24f 硬写版本号 1.18.0：bump 到 1.19.0 后两处红而代码正确（M2-O 只修了 21f，坏味道搬进了注释）

- 处置: 门禁 22f/24f 改为读契约 apiVersion 比对，不再硬写；新增 25f 三来源比对（runtime/契约/源码常量 API_VERSION）

#### ISS-issuesjsonl-39c243c2 [major] test（closed）

25h 第一版判据判不出解析期钳位：目标实现与兜底实现都满足同一个断言，MUT-8 会 MISS

- 处置: 门禁 25h 增加回包 state 文本断言 drag=t:0 / drag=t:1000；变异 MUT-8（去掉解析期钳位）由 MISS 转 CAUGHT

#### ISS-issuesjsonl-76f49b75 [major] gate（closed）

ListTile 尾随在 Pillow 侧被画到画布外：w 已是像素坐标又乘一次 SCALE

- 处置: paint_layout.py 的 tx 改为 x + w - 8*SCALE - tw（对齐量纲），check_paint 补第三条门禁断言「尾随在右端（右 60px 内有灰）」，MUT-8 左对齐变异由该断言 CAUGHT

#### ISS-issuesjsonl-772d8180 [major] gate（closed）

check_paint 副行判据容差/带区过松：副行改墨色仍判绿，MUT-6 首跑 MISS

- 处置: check_paint 的 ink_band 容差收到 tol=6 且带区挪到 36..50（避开尾随字上半），门禁成对断言（有副行 ≥30 / 无副行 ≤4）；MUT-6 副行改墨色由 MISS 转 CAUGHT

#### ISS-issuesjsonl-ce442006 [major] VERIFY（closed）

M2-S 变异 MUT-7 绑错门：canvas 侧读了 wt 但不用，门禁全绿（靶门选了只渲 Pillow 的 check_paint，且 27i 只断言源码出现过 b.wt）

- 处置: 检查器修复：check_api 第 27 段 27i 增加 wtPass 断言（Text 分支体内 b.wt 必须原样作为 text() 末参，正则 /,\s*b\.wt\)/，b.wt*0 即不匹配），变异脚本把 MUT-7 靶门由 check_paint 改为 check_api 并注明理由；回归证据 mut_m2s.py 全量 10/10 CAUGHT、gate.py 8 道全绿、check_api 149 项 RESULT OK；沉淀物 .csiv/detail_m2s_mut7.md 与判据 E88

#### ISS-issuesjsonl-bf89c7fc [major] VERIFY（closed）

M2-T 变异 MUT-5 是无效变异：PIL 的 rounded_rectangle 自己钳 radius，绘制层不钳位画面一模一样，check_paint 全绿（MISS 的第三种原因：底层库把变异兜住了）

- 处置: 检验器修复：MUT-5 从 Pillow 侧迁到 canvas 侧（canvas 的 rr() 不钳位会画出半径 128 的弧，行为可观测），靶门改 check_api，28i 增加 jsClamp 断言 Math.min(r0*S, Math.min(iw,ih)/2)；回归证据 mut_m2t.py 全量 10/10 CAUGHT、gate.py 8 道全绿；沉淀物 .csiv/detail_m2t_mut5.md 与判据 E90

#### ISS-issuesjsonl-765277ae [major] VERIFY（closed）

M2-U 变异 MUT-9 首跑 MISS：变异体只改了 free 的条件没改返回体，行为根本没变（无效变异，E90 第二次命中，这次是脚本自己的错）

- 处置: 检验器修复：变异体同时改条件与返回体（free 用 h 而非 ch）+ check_api 补 29k 断言 a.y 必须 110（按整盒算会得 130，两值可分辨，E83）；回归证据 mut_m2u.py 全量 10/10 CAUGHT、gate.py 8 道全绿；沉淀物 .csiv/detail_m2u_mut9.md 与 E90 的动作化要求

#### ISS-issuesjsonl-dc0dddb7 [major] GATE（closed）

M2-U 撞出判据脆弱性：28j 钉死 contract.apiVersion === '1.22.0' 与 dispatchRules.length === 37，加一段就误红，红的原因与它想守的东西无关

- 处置: 检查器修复：28j 改为 ge(apiVersion,'1.22.0') + 模板存在性 + 规则存在性（不钉精确条数），并沉淀 E91「判据不许钉全局版本号与全局计数，只钉我引入的东西还在」；回归证据 check_api RESULT OK 且后续加段不再误红

#### ISS-issuesjsonl-8a998da4 [major] VERIFY（closed）

M2-S 用删功能补覆盖率：named_ink 删掉 primary 映射后 Named("primary") 静默等价于没写，Text.color 在 1.23.0 的全量审计里仍判 BLIND（我们自己造的「闸门认、链路不认」）

- 处置: M2-V 修复并加严：palette() 成为唯一天色表（12 名），named_ink 与 check.mbt 的 KColor 分支读同一份，未知名一律闸门拒（E1b，诊断含「色板」与名字）；用例 A106-A113 七条钉住「能过闸门的名字 = 真能解析的名字」；门禁 check_api 第 30 段 30a-30i 九条（含 30i 从契约抠名字做同源性反向抽样）；变异 11/11 CAUGHT（MUT-1 就是本条缺陷复现）；新增判据 E92「覆盖率缺口优先用用例补，只许删永远执行不到的代码」，本段实测 c=1.0 且 BLIND 不增

#### ISS-issuesjsonl-7da84c38 [major] M2-X（closed）

hit_test 用 depth 近似命中顺序，覆盖层（对话框）上的点击落到后面被挡的行；05_dialog 实测 2px 网格 5232 点错

- 处置: 按 E94 改 hit_test 只按盒表顺序取最后一个包含点的盒；回归：check_api 32f 全 11 屏 2145 点采样分歧 0，A135/A136/A138 + A140 用例守着，MUT-1 退回 depth 法实测红 8 行（分歧 530/2145）

#### ISS-issuesjsonl-84b3d56e [major] implementation（closed）

corpus 11 屏一个 Card 都没有，两侧 Card 绘制分支从 M0 起零像素覆盖

- 处置: 门禁补口：check_paint 新增 P56-P62（自建 Card 屏，同 P52 范式），盒数不动；MUT-4/5/9/10 四条变异只挂在 Pillow 侧像素判据上，规则与检查器同步写入契约第 44 条

#### ISS-issuesjsonl-e1f473de [major] dev（closed）

Tabs.active / Tabs.count 是第十二例：八种写法盒表逐字节相同，两侧源码各 0 次，且 11 屏语料 0 个 Tabs（09_tabs 是 Row+3 Ghost Button 手搭）

- 处置: 盒加第30/31字段 tabs/tab + 两侧 Tabs 分支重写；用例 A154-A164、检查器 34a-34k 与 P63-P69 覆盖，变异 13 条全 CAUGHT

#### ISS-issuesjsonl-426c5771 [major] dev（closed）

闸门无跨字段层：count: 2 + active: 5 两个值各自合法、合起来无意义，rej=0 被放过，走到绘制层会画出盒外指示条

- 处置: 新增 E3 跨字段错误码（check_file 计入 fatal），规则两条；用例 A159-A161 + 检查器 34g 回归

#### ISS-issuesjsonl-7413c536 [major] RETRO（closed）

台账 found_phase 错标：D56（M2-S 用删功能补覆盖率，VERIFY 阶段发现）被写成 post-release，让 e 从 0 变成 0.011、H 从 0.3626 掉到 0.3469——一个字符串字段动了 4.4% 的权重；项目从未上线

- 处置: M2-AF 用 tools/fix_phase.py 单向纠错：#88 由 post-release 改为 pre-release，留 phase_fix{from,to,why,evidence,at}；新增第 10 道 check_phase T1-T5 与 mut_maf 6/6 CAUGHT；e 0.0093→0.0，H 0.3488→0.3617（纠错非质量变化）

#### ISS-issuesjsonl-9163b458 [major] IMPL（closed）

Tabs 从 M0 起是叶子：段收下了、不排、不报错、不下盒表——写下的结构被静默吞掉（闸门认链路不认第一次出现在结构层）

- 处置: 规则：Tabs 进 containers，段=真子节点，段位由布局核边界式等分（E97/E98）；段选中初值由 Tabs.active 派生（E99），state 只覆盖被触碰的同父组。回归：A165–A173 九条（先红 6 条后转绿）、35a–35m 十三条行为/记账判据、P70–P76 七条像素判据、语料 09_tabs 改写真 Tabs+3 段；moon test 290/290、check_paint 76 项。检查器/门禁：gate.py 八道全绿 + 变异 13/13 CAUGHT（mut_maa.py）

#### ISS-issuesjsonl-cda2ae7d [major] IMPL（closed）

M2-Z 的 E3 第一条（有 active 无 count → 拒）拿跨行事实做单行判定，真实语料一写 Tabs{active:0} 就把合法程序拒掉一行（逐行闸门 101/102）

- 处置: 规则：E3 的槽位一致性全部收进结构层（有子=子数、无子=count），撤掉「有 active 无 count」这条单行判定；active 域只跟有效槽位数比。回归：A159 改为「不拒且 tabs/tab 恒 -1」，check_api 34g 五态（含 D77 那条不拒）、逐行闸门 102/102、35f/35g 钉新规则；moon test 290/290。检查器/门禁：tools/check_api.mjs 34g + gate.py 八道全绿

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

#### ISS-issuesjsonl-9e4b80bd [minor] VERIFY（closed）

selected:true 没有分组校验：两个同父兄弟都写就两个都亮（实测 state=selected=a,b），M2-A 的 select 动作却互斥

- 处置: check_file 加 sel_groups 跨行约束：同父第二个 selected:true 整行拒（rejected+1 + diag E-SELGROUP，msg 点名父 id 与占位者 id），顶层不参与、selected:false 不占组；用例 S20/S21/S22 与 A19/A20 钉住，门禁第 17 段 17a-17c 钉住，变异检验 .csiv/mut_m2i.py 三处全被抓；契约升 1.11.0（rejected 语义含语义冲突）；视觉证据 selgroup_accept.png

#### ISS-issuesjsonl-48072c7d [minor] VERIFY（closed）

规格卡 M2-H 写「variant 大小写不敏感，GHOST 也认」，实测语法闸门整行拒绝（rejected=1，节点不进盒表），tone_of 里的 to_lower 归一化永不执行

- 处置: 规格卡 §2.5/§5/§8.2 改成实情（variant 精确拼写，GHOST 整行被 check 拒），tone_of 删掉永不执行的 to_lower 并加注释说明闸门更早更严；门禁 16d「GHOST 被闸门整行拒绝（不静默回落 primary）」钉住该口径，规格与实现不再分叉

#### ISS-issuesjsonl-8251944c [minor] VERIFY（closed）

A21 数回包里 "en":false 出现次数得 2!=1：回包合法地同时含派发结果与盒表，判据对象选错（E55 第四次）

- 处置: 用例改为带前缀上下文的定点匹配 ("hit":true,"id":"del")，E55 增补「同一字段在回包内合法多次出现」这一变种

#### ISS-issuesjsonl-27c9d104 [minor] VERIFY（closed）

E55 第五次：首判未做控制变量，把 label 差异当成 checked 生效的证据

- 处置: 已固化为判据规则：准出判据 E59 第五条——判「两盒差异来自哪个字段」必须控制变量，且必须同时断言差异键集合恰好等于目标字段，只断言 a.on != b.on 不够（那还是「有差异就算对」）。落到资产：check_api 19a 的 diffKeys.length===1 && diffKeys[0]==='on'、exp_m2k3.mjs 的控制变量版；规格卡 §5 S25c 写明。

#### ISS-issuesjsonl-b552ea46 [minor] VERIFY（closed）

口径变更未同步旧用例：M2-K 的 S25b 用空 state 触发滚动，在「state 是唯一真相」下空 state 等于全关，用例失效

- 处置: S25b 改走真实链路（先 encode_state(init_state(nodes)) 再递回 dispatch）；规则：口径变更时必须先全量找出依赖旧口径的用例并改到新链路，否则全绿只是巧合，并入 E63

#### ISS-issuesjsonl-c137c989 [minor] VERIFY（closed）

21d 判据把 toggle 语义写成连点两次不变；A29/A30 的 en 计数误判字段定义域

- 处置: 21d 改为断言副作用不漂移（第一次 checked=agree;disabled=submit，取消后 disabled=submit 且 en 仍 false）；A29/A30 的 en:true 计数改为 3 并注明 en 对每个盒都存在。规则：判计数前先确认字段定义域，已补进 E55 附注与门禁 21a-21d

#### ISS-issuesjsonl-5281f2e4 [minor] VERIFY（closed）

A33/A34/A35 用盒尾切片数 prog，被 root 干扰（该字段对每个盒都存在）

- 处置: A33/A34 改用 box_field 按 id 取值并额外断言 root 的 prog=0；A35 改遍历 @lib.corpus() 与断言屏数==11 的用例，不再硬编码屏名；口径补进 E55 判据纪律「字段定义域」规则一条

#### ISS-issuesjsonl-c6bdd375 [minor] VERIFY（closed）

A38 断言错误码写错：E1b 应为 E1a（E1a=组件无该字段，E1b=值非法）

- 处置: A38 三条断言改用 E1a（实测 diags 而来）；判据纪律加规则：断言错误码前必须实跑一次看真实 diags，不许凭记忆选码

#### ISS-issuesjsonl-a3a8f249 [minor] gate（closed）

check_api 24j 源码审计未剥注释，被分支里那句「原来写死在 x + w / 2」的注释骗成 FAIL（假阳）

- 处置: 24j 判前先剥 // 注释；检查器已修，并在注释里留下首次 FAIL 原文作回归用例

#### ISS-issuesjsonl-4c687fa6 [minor] retro（closed）

check_api 21f/22f 把 API 版本硬写在断言里，每个里程碑 bump 都要手改 N 处；已把 21f 改为读契约比对

- 处置: 21f 改为读 schema/api-contract.json 的 apiVersion 比对（不硬写），硬写守卫集中在最新段 24f 的检查器；规则入准出判据

#### ISS-issuesjsonl-d9bd831c [minor] M2-V（closed）

E91 的反例在 M2-V 又出现两处：m2k/m2l wbtest 钉死 1.23.0、check_api 29i 钉死版本与规则条数，升级即误红，红点不指向本段任何真实风险

- 处置: M2-V 已修：m2k/m2l wbtest 改为只断形状，check_api 29i 改为 n==27 && rules>=38 && 第38条存在性，30h 改用 s30Ge 做数字比较（字符串字典序会把 1.9.0 判成大于 1.24.0，新写法比钉死更糟）；沉淀为检查器 s30Ge + 判据 E91 反例清单扩到 7 处

#### ISS-issuesjsonl-0c912670 [minor] M2-V（closed）

变异检验里的产物同步噪声会冒充目标红：MUT-9 首条红是 js 与 native 盒表不一致（因变异只重建 js），与变异内容无关，已改为只认目标判据红行并单列噪声计数

- 处置: M2-V 已修：mut_m2v.py 增加 NOISE 过滤，只认目标判据红行（30x/27x/m2v_wbtest）并把产物同步类红单列计数，不计入 CAUGHT；沉淀为变异脚本的口径规则（E88/E90 补充：门禁同时含目标判据与一致性判据时，变异只认前者）

#### ISS-issuesjsonl-8cef9fa3 [minor] M2-W（closed）

Dialog.mask 是第九例「闸门认、链路不认」：schema 与校验都完备（非 Dialog 写它 E1a、非 bool 写它 E1b），但盒表 27 字段里没有 mask、两个绘制后端一处都没有

- 处置: 盒加第 28 字段 mask + 两侧绘制分趟（E93）+ 用例 A114-A124 与 check_api 31a-31j + check_paint P48-P51 像素判据 + 变异 mut_m2w 10/10

#### ISS-issuesjsonl-fcf2e7b0 [minor] M2-W（closed）

E91 新增 5 处同型反例：m2k/m2l/m2p 与 check_api 的 22f/24f/29i/30h 把「盒尾巴整串」或「27 字段」写死，加第 28 字段 mask 后一次红 5 条，而代码是对的

- 处置: 5 条用例改为 box_field 按盒取字段、m2p 改用边界计数检查器 m2w_field_count、check_api 四处改为 shapeOk+fieldBefore 读契约；规则侧 E91 反例扩到 12 处

#### ISS-issuesjsonl-0429aaed [minor] M2-W（closed）

变异首轮 3 条 MISS：mask_of 的 kind 守卫无样本（语料里没有非 Dialog 写 mask）、canvas 的 maskSplit 只有源码审计（语义变了文本还在），判据没有区分力

- 处置: 补用例 A123/A124 绕过闸门钉 kind 守卫 + check_api 31i/31j 行为判据（导出 maskSplit 直接喂盒表）；重跑变异 10/10 CAUGHT

#### ISS-issuesjsonl-103f7043 [minor] M2-X（closed）

check_api 有 8 处钉死盒数 96（E91 第 19 处反例），加一个盒就让 7 条无关断言同时红

- 处置: 规则修正：判据不许钉全局计数（E91），check_api 改用 layout_*.json 累加的 nativeBoxes 作基准；检查器 7 处 === 96 全部改掉，E91 反例清单 19 处清零，门禁 check_api 202 项 RESULT OK

#### ISS-issuesjsonl-4a5a1785 [minor] M2-X（closed）

canvas 的 Close 分支画了没人验：删掉 fillText 一行，10 道判据全绿（变异 MUT-8 首轮 MISS）

- 处置: 门禁补口：check_api 新增 32m（drawBox 喂假 ctx，断言 fillText("×") + fillStyle=MUTED_INK + font 32px）与 32n（vis=false 不画）；用例回归守两侧；变异 MUT-8 复跑 CAUGHT，10/10

#### ISS-issuesjsonl-6b996531 [minor] M2-X（closed）

窄 Dialog（w<52）的叉钳位分支无样本，变更覆盖率首测 15/16

- 处置: 用例补口：新增 A141（Dialog width Px(40)，断言 close.x==d.x+4 且不出框）；变更覆盖率复测 c=1.0（16/16），check_tests 下限 240→258

#### ISS-issuesjsonl-67efdb08 [minor] gate（closed）

check_api 28f 把「非 Image」写死成白名单，Card 合法带 radius 会红（E91 家族）

- 处置: 规则与检查器同步：28f 语义改为三张白名单（fit⊆Image、radius⊆Image∪Card、elev⊆Card），MUT-1 由新增的 33d 抓到，回归 214 项全绿

#### ISS-issuesjsonl-fc254543 [minor] implementation（closed）

加第 29 字段的盒复制点实为 5 处，PowerShell 按 CRLF 的 replace 对 LF 文件静默失效

- 处置: 用例与回归：Box 新增字段后所有 struct 字面量编译期强制写全（主防线），补 fix_m2y_copies.py 幂等脚本（按 r?n 匹配）作辅助防线；moon test 270 绿、scroll.mbt 只增 2 行

#### ISS-issuesjsonl-1e56f3e7 [minor] gate（closed）

P61 初版取样离边缘 18px，offsetY=0 的实现也能过（MUT-6 首轮 MISS）

- 处置: 门禁补口：P61 取样改到贴身 6px（下边落在偏移后矩形内部、上边在外部），实测正常 10.85、MUT-6 1.18，阈值 1.5；检查器已改并复跑 62 项红 0

#### ISS-issuesjsonl-330e595c [minor] gate（closed）

MUT-7 是等价变异：阴影被盒的不透明填充覆盖，「溢进盒内」在 Pillow 侧不可观测

- 处置: 规则：变异体语义必须不同（E90），换成语义真不同的「阴影画在盒之后」，实测 CAUGHT（盒内 255→203）；检查器不许绑中间层，paint_layout 的调用点加注释说明阴影必须在 draw_box 之前

#### ISS-issuesjsonl-edea5954 [minor] schema（closed）

Tabs.active 的 schema 域上界写成 32，但 active<count<=32 使 32 永远取不到：域边界应由能否被合法组合取到定义

- 处置: schema 上界收到 31 并写 note；契约第 47 条同步；A160/A161 回归不变

#### ISS-issuesjsonl-0d19212b [minor] tooling（closed）

变异脚本多行锚点在 CRLF 文件上静默不匹配（5 条白跑一轮），且 skip 不计入汇总，退出码仍为 0

- 处置: 规则：read/write 归一 LF 并按原行尾恢复；门禁：汇总行分三段且 skip 显式计数，退出码非零。用例：重跑后 5 条全部落到预期判定

#### ISS-issuesjsonl-3e5e2e8f [minor] gate（closed）

check_api 34d 判据单位错：drawKind 收到的 w 已是像素，期望值却用逻辑宽度算（90 vs 180）

- 处置: 34d 期望宽改为 trunc(w*2*3/4)-trunc(w*2*2/4)；检查器重跑 PASS

#### ISS-issuesjsonl-73d87f03 [minor] gate（closed）

数数量的判据抓不到位置错：累加式等分在整除时位置完全正确，MUT-4 首轮 MISS；补 34k / P69 位置判

- 处置: 检查器：新增 34k 与 P69 逐条比对分隔线位置；回归：变异 MUT-4/13 重写后均 CAUGHT（13/13）

#### ISS-issuesjsonl-16bfc0b2 [minor] tooling（closed）

审计脚本按单字段独立变体测，跨字段依赖字段（Tabs.active）在无 count 基线上误报 REJECT

- 处置: 规则：BASE 基线须满足同组件跨字段约束（Tabs 带 count:32 让 active 两候选都合法）。回归：审计 REJECT 0、VISION 56、BLIND 9；检查器 check_ledger RESULT OK

#### ISS-issuesjsonl-09d8b8db [minor] IMPL（closed）

窄段没有降级策略：96 宽 32 段（每段 3px）时分隔线抽稀到 0，但段自身的 Ghost 描边糊成一片、label 直接溢出

- 处置: 1.31.0 落地二值可见降级：textW<=段宽-8 才画字、段宽<8 不画描边、段宽<12 不画选中环；门禁 check_paint 新增 P77–P83 七条像素判据（含跨端判定表 15 组逐组一致）；规则写入准出判据 E102；变异 mut_mac.py 9/10 CAUGHT（唯一 MISS 是 canvas 侧无像素判据，已记 D87）

#### ISS-issuesjsonl-144d9fa8 [minor] M2-AB（closed）

mut_ab.py v1 把编译失败记成 SURVIVED（缺 Total tests 校验）

- 处置: 脚本已改：v2 先校验 Total tests: 行，缺失即判 BUILD-ERR（不算 CAUGHT）并打印前 4 行编译错误。回归：本段 15 条变异重跑 15/15 CAUGHT、0 SURVIVED、0 BUILD-ERR（.csiv/mut_ab_result.json）。规则：变异脚本必须把「没跑到断言」与「断言通过」分开——同 SKILL 定律 12③。检查器：.csiv/mut_ab.py v2。

#### ISS-issuesjsonl-682e2cc7 [minor] M2-AC（closed）

D80 归因错：窄段糊片来自 label 溢出（蓝跨度恒为段宽 2 倍）而非分隔线抽稀；描边在 3~6px 格里把整格染满

- 处置: 归因已按八档实测更正并写进规格卡 §1.1 与 D86 证据档：蓝跨度恒为段宽 2 倍=label 居中不裁；分隔线抽稀无辜。据此定的降级规则由 check_paint P77–P83 七条像素判据钉住（96/16 中部蓝=0、96/32 主色=0、360/8 有字），变异 MAC-1/3/4/5/10 全部 CAUGHT

#### ISS-issuesjsonl-07751821 [minor] M2-AC（closed）

canvas 侧窄段降级无像素判据：MAC-8（edge 恒 true）SURVIVED；与 D79 同一缺口

- 处置: 新增 tools/canvas_px.py 采集 canvas 真像素（页内 getImageData，一次 chrome 抓九屏），check_paint 增 P84–P89 共 6 条判据（83→89 项），口径与 Pillow 侧 glyph_box/mid_blue/primary_in/sel_in/nonwhite_ratio 五式同构；变异 mut_mad.py 14/14 CAUGHT，MAC-8（edge 恒 true）由 SURVIVED 转 CAUGHT（红在 P86 96/32 主色 152 与 P88 断开）；规则落 docs/准出判据.md E103「跨端一致性必须落到像素，函数级相等不构成证据」

#### ISS-issuesjsonl-efe0a348 [minor] M2-AD（closed）

canvas 像素判据无法区分「不可测」与「像素真错」：chrome 缺失时 P84–P89 全红，变异/门禁读不出原因类型

- 处置: 已修：check_paint 三态化（不可测打 [SKIP] 不计红、TOTAL 追加 skip s、有 skip 仍退 3）；canvas_px._chrome() 支持 LUMEN_CHROME=none 强制不可测；gate 新增第 9 道门禁 tools/check_skip.py（S1 用例钉住 rc=3 + skip 6 + [SKIP]x6 + 无 [FAIL]，S2 采集可用，S3/S5 parse_total 向后兼容，S4 verdict_of 四态）；.csiv/mut_mae.py 6 条协议变异 6/6 CAUGHT；规则 E104 入 docs/准出判据.md

#### ISS-issuesjsonl-f1d3ef72 [nit] M2-AB（closed）

E1d 第一版「不动点迭代」的连带分支不可达（变异 AB-9 暴露）

- 处置: 规则：E1d 改成单趟 for（删 gone/changed/while），注释写明「父都在同一批 keep 里，一趟就够」。回归：moon test 301/301 绿；变异 AB-9 换成「E1d 只对 Button 生效」后 CAUGHT（红 A180/A182）。检查器：A182 钉「Button→Text→Text 两行都拒」。

#### ISS-issuesjsonl-e30a476d [nit] M2-AB（closed）

A178 初版挑错失败样本：hide:nope 是成功的空操作

- 处置: 规则：A178 的失败样本改用 show:nope（show 要求目标存在）。回归：moon test 301 绿 + 变异 AB-6「on_change 失败就回滚本体」红 S27f/A178。检查器：A178 断言终态 state==selected=t1。

#### ISS-issuesjsonl-8daf9d80 [nit] M2-AE（closed）

判据名内嵌失败原因，三态下 [SKIP] 行原因被打印两遍

- 处置: 已修：判据名改固定形态、读数取不到留空、原因只在 [SKIP] 后缀出现一次；门禁 tools/check_skip.py S1 的用例钉住 [SKIP]x6 且无 [FAIL]，三态文案不再重复

#### ISS-issuesjsonl-43176767 [nit] METRICS（closed）

技能侧度量字段 misplacedTimeInFoundAt 名不副实：名字指「阶段塞进 found_at」，实际是 19 条「有合规时间戳、缺 found_phase」

- 处置: 记项目账不在本段改技能（改度量字段要单独一轮回归）；本项目侧 output 统一用 unphased；已在 .csiv/iss_maf_1.md 留建议与兼容方案

---

## 人工复盘（M2-AF，level M）

### 一、本段做了什么（只写事实）

1. 审计：`.csiv/audit_phase.py` 跑出 126 条的 `found_phase` 分布（106 / 1 / 19 空）、
   `found_at` 形态（**126 条全是规范时间戳，0 条错位**）、唯一 post 条目、19 条缺项索引、`e` 复现。
2. 规格卡：`docs/规格卡-M2-AF-found-phase.md`（LF，含 §1 审计 / §2 五条决断 / §4 T1–T5 / §7 不做）。
3. 先红：`tools/check_phase.py` 首跑 **T1 红**，红因精确点名 `#88`（major / stage=VERIFY / 标题片段）。
4. 纠错：`tools/fix_phase.py` 单向纠 `#88`，`phase_fix` 留痕；`repair_ledger --rebuild` + `check_ledger` OK。
5. 度量：`--derive-e --write` → `e=0.0`、`tagged/total=108/127`、`H=0.3617 healthy`。
6. 变异：`.csiv/mut_maf.py` **6/6 CAUGHT**（MAF-1…MAF-6）。
7. 门禁：第 10 道 `check_phase` 进 `gate.py`，十道全绿 `TOTAL 10 道，红 0，skip 0`。
8. 规则：`docs/准出判据.md` 追加 **E105**（95846 → 98928 B，CRLF，lone_lf 0）。
9. 台账：关 D76（原 #110）、新记并关 D92（`misplacedTimeInFoundAt` 命名），**127 条 / 118 闭 / 9 开**。
10. 设计过程台账 3 条（`--check` → records 9 / corrupt 0 / violations 0）。
11. 文档：README 2091 → 2187 行（`### M2-AF`）；验收图 `assets/render/phase_accept.png`（3120×2079@2x，四格全真跑）。

### 二、账是怎么算的：一个字符串字段值 0.013 的 H

`H` 的权重里 `e` 占 **0.2778**，而 `e` 的全部输入就是 `found_phase` 一个字段。
`e` 从 0.0093 归 0，`H` 从 0.3488 升到 **0.3617**，差 **+0.0129**。

这个数字的意义不是「质量变好」，而是**度量的输入里有一个没有守卫的洞**：
126 条记录、一个字段、零道门禁看着它（本段之前）。D76 是「这条被标错了」，
但真正的问题是「错了也没人知道，因为没人看」。所以本段的产物不是「改对了那一条」，
是**第 10 道门禁**——一条常年跑、会在下次有人写错时立刻红的门。

### 三、决断与弃案（为什么不是别的做法）

| 决断 | 弃了什么 | 弃因（一句话） |
| :--- | :--- | :--- |
| 只纠 1 条，19 条一条不填 | 批量填 `pre-release` | 全局事实不能推个体事实；填了覆盖率立刻 84.9%→100%，缺口从视野里消失 |
| —— | 打 `legacy-unphased` 标记后计入分母 | 该标记既非 pre 也非 post，进分母等于变相填 0（把「不知道」当「上线前」） |
| —— | 等人工回忆 | 同一台机器两天的连续产出，回忆不出比推断更多的东西 |
| 缺口锁死而非抹平 | 只要求「历史缺口为零」 | 那条要求做不到，做不到的要求等于没有要求；改成「起点之后不许新增 + 规模锁死」才是可执行的 |
| 纠错受限 + 留痕 | 手工编辑 jsonl | 无留痕，下次复算对不上无法追因（`#110` 那条账正是靠 detail 才判得出错标） |
| —— | 让 `度量.py` 忽略 post | 改技能且等于把判据关掉 |
| —— | 允许双向改写（带 `--why`） | `pre→post` 是把开发期缺陷改写成线上事故，`e` 虚高、`H` 虚低，外观更严格实则造假 |

### 四、先红与过程红（这次多了一种红）

- **先红**：T1 红，且只有 T1 红、其余四条绿。一份坏样本只说一句真话，这是判据质量的一部分——
  如果先红时五条一起红，就分不清「缺的是什么」。
- **过程红**：改完台账、还没重新度量时，**T3 立刻变红**（`台账复算 e=0.0` vs `metrics 0.0093`）。
  这是本次设计里最有价值的一次意外：T3 把「改了数据忘了重算」从「事后发现」变成「当场拦下」。
  M2-AE 的 D91 就是同一类毛病（改一处忘了同步另一处），那次的发现靠人眼，这次靠门禁。

### 五、变异：6/6 CAUGHT，但第一版设计是错的

MAF-5（fix 允许反向）第一版用样本 A 测——A 里 `#88` 是 `post-release`，
跑 `--from pre-release` 会被 `cur != a.src` 这道守卫先挡住 → 变异「存活」。
但那是**纵深防御**起了作用（两道守卫同时挡住反向），不是 `ALLOWED` 那道没用。
补样本 R（该条本来就是 `pre-release`）后才真正测到 `ALLOWED`，MAF-5 转 CAUGHT。

这与 M2-AE 的 MAE-1 是同一类教训，写在这里作为本段最该被记住的一条：
**变异设计错了，会得出「判据没用」的假结论；而假结论会诱使人去拆掉本来有用的判据。**

另外 MAF-1/3/4 的第一轮也全 SURVIVED——原因不是判据弱，是**判定逻辑写反了**
（把「rc=0 = 放过 = CAUGHT」写成了「rc=0 = SURVIVED」）。变异脚本自己也需要先被验一次。

### 六、判据自身的修正

1. `check_phase` / `fix_phase` 都加了 `LUMEN_ISSUES` / `LUMEN_METRICS` 注入——不是为了生产，
   是为了让变异能在**副本**上跑。真台账全程只被 `fix_phase` 写过一次（那一次是它该写的）。
2. `--match` 要求唯一命中：本段第一次调用就撞上了 `D76` 那条账的 summary 引用 D56 措辞，
   命中 2 条被拒。工具第一次干活先防住了自己的作者。
3. T4 保留了「<80% 时 `e` 必须为 null」的联动——这条在本段是绿的，但它防的是
   将来有人为了「让 e 有值」去调低 `MIN_E_COVERAGE`。

### 七、下一段优先级（据当前 9 条 open）

1. **D90（canvas 绘制面）**：除 Tabs 段外 30 个 kind 无任何像素判据。判据链（M2-AD/AE/AF）已就位，
   这是当前最大的**判据面**缺口，且每补一个 kind 都会顺带扩大变异覆盖面。
2. **major：字宽判定表一致但输入不一致**（M2-AC 遗留）：两侧用不同字体度量，同 32px 一段
   一侧画字另一侧不画。这是「判据对、输入不对」的典型，比判据缺口更隐蔽。
3. **D81（lumen_check 不回 nodes）**：E1d 的「拒完树里剩几个」在 JS 侧不可观测，补上是廉价的。
4. **D85（`Tabs.on_change` 语料 0 使用）**：要么补语料、要么按「无人使用」删 API，不能挂着。
5. **技能侧 3 条**（`关闭问题.py` 不写 `closed_at`、`度量.py` 拒写、`sync_publish` AUD-7）
   集中一轮做，因为改技能要单独回归，混在开发段里两头都做不干净。

### 八、遗留与未决（不假装已经解决）

- **19 条历史缺口是永久 unknown**。本段的处置是「锁死 + 不再扩大」，不是「补齐」。台账里那条
  「21 条历史记录无 found_phase」的 open 条目**保留**：它现在代表这 19 条永久缺口，
  summary 里的「21」是当时口径（含 2 条 `found_at` 带阶段词的），不改历史记录，口径以 T5 常量为准。
- **R1「MoonBit 无 UI 后端」的 kill 条件口径**仍未拍板（「MoonBit 独立完成渲染」vs
  「布局 MoonBit、绘制宿主」）。本段零库改动，不影响该问题，但它悬着越久，越难在收口时回答。
- **技能侧 3 条 open** 本段未动（按第七条集中处理）。
- `H` 从本段起进入 0.36 档。跨 D76 前后的 H **不可直接比较**，已在 README / 设计概要 / 验收图三处标注。

### 九、本段自己漏做了一次 repair（补记，提交后复核时发现）

跑完 \事后复盘.py\ 之后**没有立刻** epair_ledger --rebuild\，于是 \check_ledger\ 报
\RESULT FAIL errors=3\：\ound_at\ / \ound_phase\ / \closed_at\ 在派生视图 \issues.json\ 里
**全丢**（jsonl 完好，127/108/118 条都在）。这是踩坑库里写着的一条已知纪律，仍然漏了。

两条要记的：

1. **「已知」不等于「会做」**。纪律写在文档里、上一段刚踩过，这一段的执行顺序里还是没有它。
2. **复核必须放在最后一次写盘之后**。复盘脚本本身就是一次写盘（它会重写台账视图），
   而它的位置在流程末段——所以 \check_ledger\ 的复核点应该在它**之后**，不是之前。
   本段是提交后才复核发现，代价是一次额外提交。
