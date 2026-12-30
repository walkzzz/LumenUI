# lumen-moon（Lumen 的 MoonBit 侧实验原型）

阶段 0 实验：验证官方 `moonbitlang/parser@0.4.11` 是否能承载 Lumen 行级解析，并测首过率、延迟、坏行隔离、跨目标一致性。

## 复现

```powershell
moon run cmd/main --target native -- check          # 首过校验：61/63
moon run cmd/main --target native -- iso            # 坏行隔离：12 行 → 9 挂载 / 3 拒 / 0 级联
moon run cmd/main --target native --release -- bench 50000   # 延迟：p50 15.3µs / p95 23.4µs
moon run cmd/main --target wasm-gc --release -- check        # wasm 结果应与 native 逐行一致
moon run cmd/main --target wasm-gc --release -- bench 20000
```

## 结构

| 文件 | 职责 |
| :--- | :--- |
| `schema.mbt` | 10 组件字段契约（与 Rust 原型 `../lumen-lab/src/schema.rs` 同源） |
| `parse.mbt` | 归一化 `Type {` → `Type::{` + `@parser` 语法闸门 + 字段切分 |
| `check.mbt` | L1–L5 校验（E0/E1a/E1b/E1c/E2） |
| `corpus.mbt` | 内嵌 8 屏 63 行语料 + 隔离语料（与 Rust 侧完全相同） |
| `report.mbt` | check / iso / bench 驱动 |
| `cmd/main` | CLI 入口 |

## 已实测的语言摩擦（踩过，别重踩）

1. 裸 `Type { ... }` 不被 MoonBit parser 接受，必须 `Type::{ ... }` 且包在 `let` 里。
2. 展开基必须**小写**：`..DEFAULT_COLUMN` 直接报 `Unexpected token '..'`。
3. AST 字段全是 labelled，模式必须写 `TopLetDef(expr=Record(type_name=Some(tn), ..), ..)`，位置匹配报 `requires 0 positional arguments`。
4. `String[i]` 返回 `UInt16` 代码单元，不是 `Char`；`c >= 'a'` 会类型错误，写 `c >= 97`。
5. `Char` 插值输出码点数字，拼字符串用 `StringView` 切片 `v[a:b].to_owned()`。
6. `@debug.render` 只吃 `Repr`，需 `@debug.render(Debug::to_repr(x))`。

数据与结论见 `../Lumen UI 阶段 0 实验报告与决断.md` 附录 A。

## 工程化（M0-A）

字段契约已改为单一来源：`../../schema/lumen-schema.json` → `tools/gen_schema.py` → `schema_gen.mbt`。

```powershell
python tools\gen_schema.py     # 重新生成（幂等：同输入两次产物字节相同）
moon test                      # 22 条用例：T01–T22，覆盖 E0/E1a/E1b/E1c/E2 与 P1/P4
```

当前 20 组件 / 288 字段；首过 61/63 = 96.8%；p95 28.2 µs；隔离 mounted 9/12。
新增组件的唯一正确姿势：改 JSON → 重跑生成器 → `moon test` 必须仍全绿。

## M0-B 布局核 + 可见证据

```powershell
moon test                                   # 37 用例（T01–T22 + L01–L15）
moon run cmd/main --target native -- layout 3   # 第 3 屏 → 布局 JSON
python tools\paint_layout.py assets\render\layout_*.json --sheet assets\render\contact_sheet.png
```

实测（2026-12-25）：8 屏全 PASS（7/9/10/7/8/6/4/11 盒），首过 62/63 = 98.4%，
`cΔ = 0.7402`、`d = 1.66`、`H = null`（缺 e/τ/tfb/f）。

协议变更 CR-001（N4）：`..BASE` 进语法闸门前剥除，语义 = 用 schema 默认值补齐。
原因是 `..DEFAULT_COLUMN` 按旧口径报 E0 会让 02 屏整屏无根、画不出东西。

## M0-C Canvas 真渲染

```powershell
moon build --target js --release
node _build\js\release\build\cmd\web\web.js > ..\..\.csiv\js_screens.txt   # js 后端算 8 屏
python tools\build_viewer.py            # 双后端逐盒比对 + 生成 screens.js
# 截图：Chrome --headless=new --screenshot=assets\render\canvas_8screens.png viewer.html
```

结果：双后端 **8/8 一致**（62 盒）、浏览器**越界 0**、单测 41/41。
新增规则 B10 主轴溢出保护、B11 Row 自动高度取最高子（原实现把宽度加进高度，03 屏被撑到 968）、
B12 Dialog 标题占位（否则按钮压标题）。页面内**不运行 MoonBit**（布局在 node 里算），
「MoonBit 在页面内运行」属 M0-D。

## M0-D 页面内运行（MoonBit 在浏览器里算布局）

```powershell
moon build --target js --release
Copy-Item "_build\js\release\build\cmd\web\web.js" ..\..\assets\render\moon_live.js -Force
# 截图：chrome --headless=new --screenshot=assets\render\canvas_live.png assets\render\live.html
```

两条路线都试过：**wasm-gc 不可当库**（EXPORTS 仅 `_start`，IMPORTS 含 fs/time/spectest）；
**js 产物可用**——普通脚本、无 `export`/`require`、唯一宿主依赖 `globalThis.crypto`、入口在文件末尾。
页面加载前劫持 `console.log` 收 `SCREEN|名字|盒数|JSON` 行，交给 `lumen_canvas.js` 作画。
结果：8 屏 / 62 盒 / 越界 0，与 M0-C 一致；页内自测「200 次重绘共 19.7ms ≈ 0.012ms/屏」——
但这是离屏原地重绘的 CPU 时间，不含上屏合成，**不能当 60 fps 判据**。抽取绘制层时 `viewer.html` 漏引 `lumen_canvas.js`
导致白屏，被截图当场逮到并修复（D-REG-01）。详见 `docs\规格卡-M0-D-页面内运行.md`。


## M1-A 导出函数（布局核变成可调用的库）

```powershell
cd probe\lumen-moon
moon build --target js --release
Copy-Item "_build\js\release\build\cmd\api\api.js" ..\..\assets\render\lumen_api.js -Force
cd ..\..
node tools\check_api.mjs     # 必须 RESULT OK
python tools\check_pages.py  # 必须 errors=0
```

`cmd\api` 用 `pkgtype(kind: "foreign_library")` + 每个 `pub fn` 上的 `#export_name("lumen_…")`，`options(link: { "js": { "format": "iife" } })` 只留 iife 格式（`link.js.exports` 已废弃，会报 Warning [0027]）
导出 `lumen_layout(source)` / `lumen_check(source)` / `lumen_corpus()`（iife 挂 `globalThis`，
这样 `file://` 双击也能用；esm 会被 CORS 拦）。页面 `live.html` 改成真调用，
`play.html` 是 playground：左源码右布局，改一行就能立刻看到几何变化。
门禁 `tools\check_api.mjs` 把「8/8 屏逐字段与 native 一致 + 62/63 逐行闸门 + E1c/E0 负例」变成可复跑判定。

## M1-B 单次调用与版本协商

```powershell
node tools\check_api.mjs     # PASS 版本协商通过（1.1.0）… RESULT OK
python tools\check_tests.py  # 115/115 · cmd/api 49/49（需 -p 才收集）
```

新增 `lumen_version()` 与 `lumen_render(source)`，后者一次回包给齐
`{version, mounted, rejected, deferred, boxes, diags}`；`lumen_layout` / `lumen_check` 保留不破。
版本号与 `schema\api-contract.json` 绑定：契约改号而产物没跟，门禁直接 `rc=2`，页面统计行也会打印 `API 1.1.0` 供肉眼核对。
页面 `live.js` / `play.js` 已全部改走单次调用，不再两次跨界。详见 `docs\规格卡-M1-B-单次调用与版本.md`。

## M1-C 单趟解析与命中测试

- `mount_nodes(lines)` 退化成 `check_file(lines).nodes`：几何与诊断来自同一趟解析。
- 新增 `lumen_hittest(source, x, y)` → `{hit, id, kind, depth, path}`；`Box` 带声明 `parent`，
  命中链走 parent 回溯（**不能靠矩形包含猜祖先**：`05_dialog` 的 `row2` 与按钮区重叠，实测会造出假祖先）。

## M1-D 事件执行器

```powershell
node tools\check_api.mjs     # PASS 版本协商通过（1.4.0）… RESULT OK
python tools\check_tests.py  # 63/63（cmd/api 19 个）
```

新增 `lumen_dispatch(source, state, x, y)`：点一下回 `{hit,id,kind,handler,action,handled,state,boxes}`。
动作语法 `verb:target`，只认 `hide` / `show` / `toggle`；隐藏连整棵子树摘掉；
**库不持有状态**，宿主把回包 `state` 递回下一次调用即可连续点击。
CR-003 把 `on_tap` 提到 `common`（容器也可点，冒泡才有意义）；CR-004 把 `05_dialog` 的动作名改成
`hide:confirm`，让语料本身可点。详见 `docs\规格卡-M1-D-事件执行器.md`。

## M2-A 状态模型 v2 与选中态

```powershell
node tools\check_api.mjs     # 9 段判定，含「点标签换面板 15→8 盒」… RESULT OK
python tools\check_tests.py  # 63/63（cmd/api 19 个）
python tools\check_pages.py  # pages=3 errors=0（canvas 的 drawKind / drawSel 拆开后重跑）
```

状态串从 `hidden=a,b` 升到 `hidden=a,b;selected=x`（v1 仍可读），动词加 `select` / `tselect` / `unselect`，
动作串用 `;` 串联且**原子执行**；`select` 在同父兄弟间互斥、跨组共存。
`Box` 增 `sel`，由 `mark_selected` 事后标（布局是纯几何，选中是视图属性）。
新增第 9 屏 `09_tabs`：3 个标签 + 3 个**容器面板**（面板必须是容器，否则只藏标题、列表行还留在屏幕上）。

复现两张证据图：

```powershell
node .csiv\gen_tabs.js                       # 用 lumen_dispatch 拿「初始态」与「点过 tab_b」两份盒表
python tools\paint_layout.py D:\forMoonbit365\LumenUI\.csiv\tabs_a.json -o assets\render\tabs_a.png
python tools\paint_layout.py D:\forMoonbit365\LumenUI\.csiv\tabs_b.json -o assets\render\tabs_b.png
```

> 改了 `cmd/api` 之后 **必须** 重新 `Copy-Item` 到 `assets\render\lumen_api.js`（页面与 `.csiv` 探针读的是这份副本），
> M2-A 期间就漏拷过一次，看到的是旧语料。详见 `docs\规格卡-M2-A-状态模型v2与选中态.md`。

## M2-B 滚动视口与裁剪（API 1.5.0）

```powershell
moon test                                        # 78/78
moon test -p walkzzz/lumen-moon/cmd/api          # 31/31（foreign_library 包必须显式 -p）
node tools\check_api.mjs                         # 10 段 · 10 屏 87 盒 · RESULT OK
python tools\check_tests.py                      # 78 / cmd-api 31
python tools\check_pages.py                      # pages=3 errors=0
```

滚动是**视图变换**，不是布局输入：布局核算完整几何之后再走一遍 `apply_scroll`（O(n) 平移 + 裁剪），
所以未滚动的屏几何与 M2-A 逐字节相同，布局核完全不知道 `scroll` 存在。

- 状态串升 v3：`hidden=…;selected=…;scroll=feed:68`（`:` 分 id 与偏移，偏移 0 不写，v1/v2 照读）。
- `Box` 增 `vis: Bool`（滚出视口=false，**仍在盒表里**）、`clip: String`（最近的滚动祖先 id）。
- `hit_test` 跳过 `vis=false`：看不见就点不到。
- 偏移钳到 `[0, max(0, 内容底 − 视口底)]`，分母用无滚动布局算；越界不报错，回包 state 永远是钳位值。
- 动词 `scrollto:target=offset`（绝对）/ `scrollby:target=delta`（相对），目标必须是 `ScrollView`，否则整步失败。

第 10 屏 `10_feed`：`feed` 视口 220 高、6 行 ×48 = 288，最大偏移 `300−232=68`。
初始态 `f6` 就在视口外（`vis=false`，10 盒里只画 9 个）。

```powershell
# 证据：滚到底 vs 回顶（state 直接写进 URL）
chrome --headless=new --window-size=760,940 --screenshot=assets\render\canvas_feed_scrolled.png `
  "file:///D:/forMoonbit365/LumenUI/assets/render/play.html?state=scroll=feed:68#10_feed"
```

坑：`file://` 加 `%3D`/`%3A` 百分号编码时 Chrome 无头会静默不写文件（rc=0、没有图），URL 里直接写 `scroll=feed:68` 就行。
Pillow 侧同理要按 `clip` 裁（`tools\paint_layout.py` 用透明图层裁完再贴），Canvas 侧是 `ctx.save/clip/restore`。

CR-005：`ScrollView` 原来没有 `padding` 字段，`padding: 0` 会被 E1a 拒行、整屏挂不上（B01–B06 六条一起红就是它）。
已给 schema 补 `padding`（`KInt` 0–96，默认 0），`fieldsTotal` 306→307。

## M2-C 受控输入（API 1.6.0）

```powershell
moon test                                        # 100/100
moon test -p walkzzz/lumen-moon/cmd/api          # 43/43
node tools\check_api.mjs                         # 13 段 · 11 屏 100 盒 · RESULT OK
pwsh -NoProfile -File tools\regen_layouts.ps1                   # 11 屏（屏数自适应，别再写死 1..10）
python tools\check_pages.py                      # pages=3 errors=0
```

到这一步才发现**契约里根本没有输入组件**（D17）：20 个组件里没有输入类，`01_login` 的「手机号/密码」是
`ListTile` + `on_tap: focus_phone`（未知动词 → `handled=false`）假装的。所以 M2-C 先走 CR-006 加组件。

- CR-006：新增 `TextField { value, placeholder, max_chars(0–512), on_change }`；`Text` 增 `text_from`（回显绑定）。
  `fieldsTotal` 307 → **324**（TextField 16 + Text.text_from 1）。
- ADR-008 值与声明分离：`TextField.value` 只是**初始值**，运行期真值在状态串 v4 的 `value=` 段。
  渲染前 `with_values(nodes, values)` 把状态注入节点字段——布局核与绘制层都看不到「状态」。
- 状态串 v4：`value=mail:a@lumen.dev,code:1234`，段序固定 `hidden → selected → scroll → value`，空值不写。
- 值内转义用 `~` + 一位数字（`~0 ~1 ~2 ~3 ~4` 对应 `~ ; , : =`），不用百分号：
  状态串整条会被宿主塞进 URL，`%3B` 在 URL 解码后又变回 `;` 再被拆段，只有不参与 URL 转义的 `~` 能穿两层。
  顺序是**先按码点截断、后转义**（`max_chars` 判的是用户看到的字数，转义只涨编码体积）。
- `max_chars` 按**码点**截（`for c in s.iter()` + `break`），不按 UTF-16 码元切——按码元会把 emoji 切出半个代理对。
- 输入不改几何，除非声明了回显：`text_from` 指向存在的 `TextField` → 取值（无值则空串）；指向不存在的 id → 保留声明文本（错误要看得见）。
- 新导出 `lumen_input(source, state, target, text)`，`text` 是**输入之后的整串**（光标/IME 归宿主）；`API_VERSION` 1.6.0。
- 失败面三条：目标不是 `TextField`/不存在 → `handled=false` 且 state 逐字节不变；`on_change` 失败 → 整次输入回滚；超限 → 截断后仍 `handled=true`。
- `Box` 增 `ph`：当前显示的是占位符（绘制层据此画灰字）。

第 11 屏 `11_form`：`mail` 有初始值、`bio`/`phone` 显示占位符（`ph=true`），`echo` 用 `text_from: mail` 回显。

```powershell
# 证据：初始态 vs 输入后（脚本打一次字，无头也留得下证据）
chrome --headless=new --window-size=760,940 --screenshot=assets\render\form_initial.png `
  "file:///D:/forMoonbit365/LumenUI/assets/render/play.html#11_form"
chrome --headless=new --window-size=760,940 --screenshot=assets\render\form_typed.png `
  "file:///D:/forMoonbit365/LumenUI/assets/render/play.html?type=bio:写代码的人#11_form"
```

坑：`moon.pkg` 的 `exports` 列表漏加函数名时，**编译不报错、`moon test` 全绿**，只是 js 产物里没有该导出，
到浏览器里才炸（`lumen_input` 本轮实际踩到）。`file://` 下脚本异常只报 `Script error.`（跨源被屏蔽），
要读真堆栈得 `python -m http.server` 起本地 http；`play.html` 现在把 `error` 事件直接贴进诊断框，白板不再无解释。
`regen_layouts.ps1` 原来写死 `1..10`，加屏后静默少落一份——改成「`layout <n>` 回 `error` 才停」。

## M2-D 首屏真输入（API 版本不动）

```powershell
moon test                                        # 96/96
moon test -p walkzzz/lumen-moon/cmd/api          # 41/41
node tools\check_api.mjs                         # 12 段 · 11 屏 100 盒 · RESULT OK
python tools\check_tests.py                      # 100 / cmd-api 43
python tools\check_pages.py                      # pages=3 errors=0
```

M2-C 把受控输入做出来了，但只有一个「为验证而造」的第 11 屏在用。`01_login` 的「手机号/密码」
仍然是 `ListTile` + `on_tap: focus_phone`（未知动词 → `handled=false`）——看着像输入框，点了一点反应都没有。
这一段就干一件事：把首屏换成真框。

- `phone` / `pwd` 改 `TextField`（`max_chars` 11 / 32），加一行 `Row { "账号：" + Text(text_from: phone) }` 回显。
- `submit` 的 `on_tap` 从 `do_login`（未知动词）换成 `hide:hint`：首屏点得动，状态可回读，**这不是登录实现**。
- **API 版本仍是 1.6.0**：没有新导出、新字段、新动词，宿主代码一行都不用改。改语料就升版本号，
  等于逼宿主做一次无意义的重协商。
- 语料 98 → 101 行，盒 97 → 100（`01_login` 7 → 10）。

```powershell
# 证据：首屏初始态 vs 输入后（脚本打一次字）
chrome --headless=new --window-size=760,940 --screenshot=assets\render\login_initial.png `
  "file:///D:/forMoonbit365/LumenUI/assets/render/play.html#01_login"
chrome --headless=new --window-size=760,940 --screenshot=assets\render\login_typed.png `
  "file:///D:/forMoonbit365/LumenUI/assets/render/play.html?type=phone:13800138000#01_login"
```

坑：`live.html` 是逐屏渐进绘制的，`--virtual-time-budget=6000` 有时只截到第一屏（28KB 那张），
要 15000–20000 才稳；判据是图里能看到 11 个 `figcaption`（或 stats 行写「屏数 11 · 盒合计 100」）。

## M2-E 密码掩码（API 1.7.0）

```powershell
moon test                                        # 100/100
moon test -p walkzzz/lumen-moon/cmd/api          # 43/43
node tools\check_api.mjs                         # 13 段 · 11 屏 100 盒 · RESULT OK
```

`TextField` 加 `secure: true` 之后，值在**显示层**被掩成 `•`：一个码点一个点，先按 `max_chars` 截断再掩，
空值仍显示灰色占位符（空密码不该是一串点）。

- 掩码在库的 `field_text` 里做，**两个绘制后端一行都不用改**——`label` 出来就已经是点。
- `Box` 新增 `sec`，`apiVersion` 1.6.0 → **1.7.0**：`renderShape` 的字段集变了，宿主必须知道。
- **掩码不是加密**：`state` 里的值仍是明文，`play.html?type=pwd:12345678` 会把明文写进 URL。
  `sec` 的唯一含义是「这段显示文本不能当真值回填」。

```powershell
# 证据：首屏密码框敲 8 位 → 8 个点，账号行不受影响
chrome --headless=new --window-size=760,940 --screenshot=assets\render\login_typed.png `
  "file:///D:/forMoonbit365/LumenUI/assets/render/play.html?type=pwd:12345678#01_login"
```

坑：`live.html` 是逐屏渐进绘制的，`--virtual-time-budget` 给 15000 仍可能只截到第一屏（28KB 那张就是），
给 20000–25000 才稳；判据是图里 stats 行写「屏数 11 · 盒合计 100」。

## M2-F 显隐语义：`show` 不许静默成功（API 1.8.0）

```powershell
moon test                                        # 104/104
moon test -p walkzzz/lumen-moon/cmd/api          # 45/45
node tools\check_api.mjs                         # 14 段 · 11 屏 100 盒 · RESULT OK
```

`show` 原来的实现是「把 target 从 `hidden` 数组里删掉」。这带来两种撒谎：

| 情况 | 旧行为 | 现行为 |
| --- | --- | --- |
| 祖先仍 hidden，`show:<子>` | `handled=true`，盒表与状态一字未变（**点了没反应**） | 连带把挡路的祖先从 `hidden` 去掉，`handled=true`，目标真的可见 |
| `show:<不存在的 id>` | `handled=true` | `handled=false`，整串不执行（原子性） |

- 语义是「让目标真的可见」，与 `hide` 的「连带整棵子树」**对称**——这是它比照抄浏览器 `display=''` 更适合本项目的理由。
- 连带只清**挡路**的祖先，不清整个 `hidden`：`hidden=card,other` + `show:body` → 恰为 `hidden=other`。
- `apiVersion` 1.7.0 → **1.8.0**（形状未变，但行为可观察），`dispatchRules` 19 → 21 条。
- 判定必须做在**完整 AST** 上：`dispatch` 原来把 `filter_hidden` 之后的可见树传给 `apply_action`，
  被藏的节点正好全被摘掉，`show` 在它上面什么也问不出来。

### 写实验语料的纪律（这条是三条假缺陷换来的）

1. 每个子节点都要写 `parent_id`，否则变顶层兄弟、全部 `y=0` 叠放，命中永远落在 z-order 最后那个盒上。
2. 子不能挂在叶子（`Text` 等）下，`check` 会拒整行，盒表里从初始就没有它。
3. 点击坐标必须按**当前 state** 渲染出的盒取（见门禁 14 段的 `boxIn(state,id)` / `click(state,id)`），用旧状态坐标必偏。

## M2-G 初始可见性：`visible` / `selected` 终于有人执行（API 1.9.0）

```powershell
moon test                                        # 108/108
moon test -p walkzzz/lumen-moon/cmd/api          # 47/47
node tools\check_api.mjs                         # 15 段 · 11 屏 94 盒 · RESULT OK
```

`visible` 从 M0-A 起就在 `common` 里，但**没有一行代码读它**——schema 认、check 放行、渲染当没看见。
现在它有语义了，并且补上了对称的另一半：

| 声明 | 含义 | 落进哪 |
| --- | --- | --- |
| `visible: false` | 该节点及整棵子树**初始不可见**（只留最上层） | 初态 `hidden=` 段 |
| `selected: true` | **初始选中** | 初态 `selected=` 段 |

`lumen_render` 把这份初态作为 `state` 一起回（`hidden=panel_b,panel_c;selected=tab_a`），
宿主照抄、之后一律由状态段接管。**必须递回**：否则第一次点击会把初始不可见的全放出来。

- `apiVersion` 1.8.0 → **1.9.0**（`renderShape` 多 `state`）。
- `common` 加 `selected`（KBool）→ `fieldsTotal` 325 → **346**。
- 11 屏盒合计 100 → **94**：`09_tabs` 首帧只画一块面板（15→9 盒），这是首帧第一次真的正确。
- 已知口子：`selected: true` 不校验分组（两个同父兄弟都写就两个都亮）。

## M2-H `tone`：`variant` 终于有人搬到绘制层（API 1.10.0）

```powershell
python tools\gate.py                             # 6 道全绿（新入口，见下）
node tools\check_api.mjs                         # 16 段 · RESULT OK
moon test                                        # 110/110
moon test -p walkzzz/lumen-moon/cmd/api          # 47/47
```

`variant4 = [Primary, Secondary, Ghost, Danger]`，语料用了 13 处（全在 Button）。
`parse` 认它、`check` 校验枚举、**`Box` 里没有承载字段**，两个绘制后端只能按默认主色画：
`05_dialog` 的「删除」和「取消」同色，`09_tabs` 三个标签同为实心蓝——**危险动作和主按钮长得一样**。

这是 D25（`visible` 没人读）的变体，更隐蔽：`visible` 是没人读，`variant` 是**有人写、没人搬**，
写的人以为它生效了。

| 落地 | 说明 |
| --- | --- |
| `Box.tone : String` | `primary` / `secondary` / `ghost` / `danger`（小写） |
| `tone_of(node)` | 只有 Button 取 `variant`；非 Button 空串（不假装有语义）；没写 `variant` → `primary` |
| 精确拼写 | `variant` 是声明侧枚举，`GHOST`/`ghost`/`Weird` 一律**整行被 check 拒**，不是静默回落主色 |
| 复制处 | `copy_box`（平移）与 `with_view`（落 `vis`/`clip`）都补 `tone: b.tone` |
| 绘制层 | `paint_layout.py` 与 `lumen_canvas.js` 按同一张四值配色表取色 |
| 契约 | `renderShape.boxes` 多 `tone`，`apiVersion` 1.9.0 → **1.10.0** |

`tone` 是纯绘制属性、**不得影响几何**（门禁 16c：Ghost 与 Danger 同为 `0,0 120x44`）。

本段还治了两个「判据会骗人」的病：

- **门禁 14d 的版本断言**原来手写 `=== '1.9.0'`，改成读 `contract.apiVersion`——手写常量会永远绿，
  抓不到「改语义忘了升版」；`cmd/api` 里四处 `assert_eq(lumen_version(), "1.9.0")` 同样改成比对 `API_VERSION`。
- **门禁 16f 初版是空判据**：用真语料 `10_feed` 断言「滚动复制保住 tone」，但 `10_feed` 的两个按钮挂在
  `root` 下、不走 `copy_box`，把 `copy_box` 改坏照样绿（变异 MUT-3 揭出）。改成构造语料
  （`ScrollView` 内含 `inner_ghost`/`inner_danger`，点一下真滚 96）后才抓得住。

### 门禁统一入口 `tools/gate.py`

本段的真事故之一是「改完实现忘了抬基线」：`moon test` 已经 110，`tools/check_tests.py` 还写着 108，
单看 `moon test` 全绿会误判门禁全绿。现在六道串成一个入口，任一道红即整体退 3：

```
1 moon test          真用例数
2 check_tests.py     用例数基线（防用例被删/包漏收集）
3 check_api.mjs      API 契约 18 段
4 build_viewer.py    11 屏双后端盒数一致
5 check_pages.py     页面脚本顺序
6 check_ledger.py    台账派生视图不许比真相源少字段
7 check_paint.py     绘制层两侧同表（像素级：Canvas 与 Pillow 的禁用色必须一致）
```

第 7 道是 M2-J 加的。理由值得记：`lumen_canvas.js` 与 `paint_layout.py` 是两份独立实现、同一张色表，
历史上靠「看着差不多」对齐。禁用态是个**优先级判断**（`en === false` 早返回，压在 tone 分派之前），
只改一侧就静默漂移：JS 灰了、Pillow 还红着，而两侧各自的用例都是绿的（它们只测自己那一侧）。
所以它不看代码、看像素：同一份盒表，Pillow 画出来读底色，禁用的 Danger 必须是
`(241,245,249)`、不能还是 `(220,38,38)`。

### 台账的派生视图会丢字段（D29，已加门禁）

`事后复盘.py` 重建 `.csiv/issues.json` 时只搬 9 个字段，**丢掉 `found_at`/`found_phase`/`closed_at`**。
后果不是「数据缺失」而是「数据被工具丢了」：jsonl 里 44 条写着 `found_phase`，json 里 0 条，
于是 `度量.py --derive-e` 一直报 `tagged=0`，`e` 与 `τ` 结构性不可测。

项目侧的两件东西把它补上（不动共享技能目录）：

- `tools/check_ledger.py`：四个字段逐项比条数，派生视图少于真相源即 FAIL；并区分「条数不等＝视图没刷新」
  与「条数相等但字段少＝字段被抹」，两种修法不同。
- `tools/repair_ledger.py`：只从 jsonl 搬、只补缺不改值、按 `summary` 全等匹配（53/53 命中无重复），
  匹配不上就整体拒绝写盘——绝不按顺序猜，猜错等于给 RCA 造假时间线。
- 工序固化成 `.csiv/sync_ledger.sh`：复盘 → 回填 → 自检，三步一条命令。

补上之后 `e` 第一次可判：`45/53 = 84.9%`（≥80% 门槛），`e=0.0`、`H` 第一次非空。

## M2-I `selected` 的两个入口必须给同一个答案（API 1.11.0）

```powershell
python tools\gate.py                             # 6 道全绿
node tools\check_api.mjs                         # 17 段 · RESULT OK
moon test                                        # 115/115
moon test -p walkzzz/lumen-moon/cmd/api          # 49/49
python .csiv\mut_m2i.py                          # 三处变异全 CAUGHT
```

同一个「选中」有两个入口：源码里写 `selected: true`（声明），和点一下触发 `select:id`（动作）。
动作侧是**同父互斥**的（`select_one` 只保留 `parent(s) != par`），声明侧此前**完全不互斥**：

```
Column{root}
Row{tabs, root}
Button{a, tabs, selected:true}
Button{b, tabs, selected:true}
→ 首帧 state=selected=a,b、两个都亮；点一下任何一个才收敛到 selected=b
```

**所有交互用例都会绿，坏的只有首帧**——与 D24 同型。实验（`.csiv/exp_m2i.mjs`）还证明：
不同父各一个 `selected: true` 本来就合法（跨组独立），所以修法不能是「见到第二个就拒」。

| 落地 | 说明 |
| --- | --- |
| `selected_true(node)` | 读 `fields` 里的 `selected`，`unquote` 后比 `"true"` |
| `check_file` 的 `sel_groups` | 跨行表：父 id → 占位者 id。同父第二个 `selected: true` **整行被拒**（`rejected+1`） |
| 诊断 `E-SELGROUP` | `line` 指被拒行，`msg` 点名父 id 与占位者 id——只说「某处冲突」等于让人自己猜 |
| 边界 | 顶层（`parent_id` 为空）不参与；`selected: false` 不占组；只拦源码声明，**不拦宿主手写 `state=selected=a,b`** |
| 契约 | `apiVersion` 1.10.0 → **1.11.0**（形状没变，但「同一语料的可观察输出变了」：`rejected` 语义扩到含语义冲突） |

几何零改动：11 屏盒合计仍是 94。

### 判据用子串匹配 id，会被上下文词吃掉（D30）

17a 原本断言 `msg.includes('a')`，而父 id 就是 `tabs`——`"tabs"` 含字母 `a`，判据恒真。
变异 MUT-3（把占位者 id 从 diag 里删掉）因此 **SURVIVED**。同一类陷阱第三次出现：

1. 17b 判「跨组的 c 有没有被选中」用 `state.includes('c')`，而 `"selected"` 含 `c`；
2. 17a 判「b 有没有进 state」用 `includes('b,')`，换个语料就漏；
3. 17a/S20 判「diag 有没有点名 a」用单字母 id。

固化成两条纪律（准出判据 E55）：

- 判 state 里有没有某个 id：用分隔符边界正则 `(^|[,=;])id(,|;|$)`；
- 判 diag 有没有点名某个 id：用不会出现在上下文里的**完整 token**（`tab_first`），并加一条
  「反向 id 不许出现」（`!msg.includes('tab_second')`）。

## M2-J `Button.enabled` 必须真的挡得住，且挡住时不许冒泡（API 1.12.0）

```powershell
python tools\gate.py                             # 7 道全绿
node tools\check_api.mjs                         # 18 段 · RESULT OK
moon test                                        # 122/122
moon test -p walkzzz/lumen-moon/cmd/api          # 51/51
python .csiv\mut_m2j.py                          # 四处变异全 CAUGHT
python .csiv\verify_mut2.py                      # 单点复验 MUT-2
python tools\check_paint.py                      # 像素级两侧同表
```

动机不是「有人写了没人搬」，而是更糟的一种：`Button` 声明了四个字段（`label/variant/enabled/loading`），
`enabled` 是 `KBool`、闸门会校验，但**整个语料 0 处使用**——声明了、收了、一个使用者都没有。
而它的危害是**行为安全**级别：禁用态本是「提交中 / 无权限 / 前置条件不满足」，一旦可点就是真提交、真删除。

实验（`.csiv/exp_m2j.mjs`）四条事实，第 4 条最严重：

```
enabled: false  点中=true handler="" handled=false  state=""       ← 已修
enabled: true   点中=true handler="del" handled=true  state="hidden=tip"
盒的全部字段： id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec,tone,en
四、父节点有 on_tap 时，点禁用子元素会去哪
   点禁用按钮 → handler="" handled=false                             ← 修前是 handler="card"
```

修前它**冒泡了**：`Card{on_tap}` 里放一个禁用按钮，点它会把卡片的动作执行——「误触即删」的结构。

| 落地 | 说明 |
| --- | --- |
| `enabled_of(node)` | 只有 `Button` 读 `enabled`，`!= "false"` 即 true；非 Button 恒 true |
| `Box.en` | 盒表末位多一个 `en`；`copy_box`/`with_view`/`mark_selected` 三处重建都要带上，漏一处滚动后就丢 |
| `Dispatch.blocked` | 回包多一个 `blocked` |
| `dispatch` 的 blocker 扫描 | 在 `find_handler` **之前**，命中链（叶到根）扫第一个 `!b.en`；命中就地吞掉：`blocked=true`、`handled=false`、`handler`/`action` 空串、`state` 一字不动 |
| 顺序为什么关键 | 「先看有没有人被禁用，再谈谁接这个点击」。若写成「跳过禁用节点继续往上找」，父容器的 `on_tap` 就会替它执行 |
| 绘制层 | 禁用优先于色调：`en === false` 早返回，四种 tone 一律灰（`#f1f5f9`/`#94a3b8`/`#cbd5e1`）。灰化要回答「点不了」，不能是「点不了的危险按钮」 |

### 判据口径必须是「为 0」，不是「不超过 N」（D33，本段最值钱）

第 18e 段「11 屏全盘 `rejected === 0`」上线第一天就抓到一条活了很久的缺陷：
`04_settings` 第 3 行的 `Text{…, padding: 16}` 每天被 E1a 拒（`padding` 只属于 Column/Row/Card），
而**三处口径都把它当成了基线**：

- 第 4 段逐屏比 js/native 一致 —— 两边都少同一行，一致得完美；
- 逐行统计写的是 `100/101`「与 P8 一致」；
- T09 的注释直接写「失败行数仍应停在 1（E1a Text 无 padding）」。

缺陷就这样被驯化成了期望。修法是修语料（padding 交给 `Row` 承载、双份语料同改），
并把三处判据全部改成「为 0」（`102/102`、`bad == 0`、`rejectedScreens == 0`）。盒数 94 → 96。

**教训一句话：`≤ N` 的判据会被缺陷驯化，`== 0` 的不会。**

### MUT-1 与 MUT-2 输出相同，才必须单点复验

`mut_m2j.py` 四处全 CAUGHT，但 MUT-1（去掉 `!b.en`）与 MUT-2（不挡、继续往上冒泡）的失败输出
**一模一样**——都是 A21/S24 红。只看那张表分不清「18c 真的在拦冒泡」还是「18c 被 S24 带着红」。
所以另写 `.csiv\verify_mut2.py` 只注入 MUT-2 并跑 `check_api`：

```
FAIL 18a 禁用没挡住：[true,"sub",true,false,"sub","hidden=tip",false]
FAIL 18c 禁用元素把事件漏给了父容器：["del",false,true,"card","hidden=cardtip"]
```

`handler=card`、`state=hidden=cardtip`——父容器的动作真的执行了，18c 自己会红、且红得精确到是哪个父动作。




## M2-K `Checkbox.checked` / `Switch.on`：组件第一次有「状态」（API 1.13.0）

M2-J 的病是「字段没被执行」，M2-K 的病更重一层：**组件整体只有静态外观，没有状态**。

`.csiv/exp_m2k_scan.py` 先扫了一遍语料：`Tabs` / `Checkbox` / `Switch` 在 11 屏里 **0 处使用**
（`active` / `checked` / `on` 各 0 次）。再用 `.csiv/exp_m2k.mjs` 证明这三个组件**布局是正常的**
（`Tabs` 328×40 满宽、`Checkbox`/`Switch` 140×32、对照 `Button` 120×44）——所以不是「坏了」，
是「从来没人碰过」。

控制变量实验 `.csiv/exp_m2k3.mjs` 给出四条事实：

    Checkbox: true vs false → 盒完全相同？ true
    Switch:   true vs false → 盒完全相同？ true
    三者 state 都是 ""

盒表字段 `id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec,tone,en` —— 没有 `on`。
点三个组件：`handler=""`、`handled=false`、`state=""`。

最狠的是绘制层：`case 'Switch'` **没有任何分支读 `on`**，写 `on: false` 得到的是开（蓝底+白圆在右）。
这个组件从第一天起就只能表达一个状态，而它看起来「正常」——因为它画出来的就是你想要的一半。

### 做了什么

1. `Box.on : Bool`，注释写明「方向与 `en` 相反：`en` 恒 `true` 是「不拦」，`on` 恒 `false` 是「没开」；
   与 `sel` 也不同，`sel` 同父互斥、`on` 可以全开」
2. `fn on_of(node)`：`Checkbox` 读 `checked`、`Switch` 读 `on`、其余恒 `false`，只有 `"true"` 才算开
3. 进 `layout_json` 末位（`boxes` 字段序 `…,tone,en,on`）
4. 三处重建（`mark_selected`、`copy_box`、`with_view`）各补 `on: b.on`——不补的话滚一下或选中就丢
5. 两侧绘制层按 `b.on` 分派：Checkbox 主色方块 + 两段折线白勾 / 空框；Switch 主色轨道 + 圆在右 / 灰轨道 + 圆在左
6. 门禁第 19 段六条（19a–19f）+ 第 7 道 `check_paint` 扩到四态（12 项）

### 为什么默认必须是「关」（E60）

`Switch` 本来就永远画成开。如果初态再默认 `true`，这个缺陷就**永远不可见**——
写不写 `on` 都得到开，门禁也没法区分「默认对」和「默认错」。
所以 `on_of` 对没写的情况返回 `false`，门禁 19b 专门断言「不写 → false」。
**默认开是最危险的默认**：它让「用户忘了开启」这种最常见的输入直接得到错误结果，而且看不出来。

### 变异检验必须穿过「构建」这道真实的门（D36 / E62）

首轮 `mut_m2k.py` 报 `CAUGHT 4/4`，看着很漂亮——但细看每一行：

    MUT-1 → moon test 抓的（m2k_wbtest.mbt:19）
    MUT-2 → moon test 抓的（m2k_wbtest.mbt:17）
    MUT-3 → moon test 抓的
    MUT-4 → check_paint 抓的

`check_api` **一条都没抓到**。原因：它读的是构建产物 `assets/render/lumen_api.js`，不是源码。
改 `layout.mbt` 不重建，门禁根本看不见变异。

如果停在 `CAUGHT 4/4` 就收工，第 19 段的六条断言在这段等于**没人验过**。
修法：变异脚本里加 `rebuild(path)`，落在 `probe/lumen-moon/**` 下就先构建两个 target 再拷产物。
加完后 MUT-1/2 立刻改由 19a 抓住，且两者输出**可区分**：

    MUT-1 → FAIL 19a 差异不止 on 或 on 没生效：[true,true,[]]
    MUT-2 → FAIL 19a 差异不止 on 或 on 没生效：[false,false,[]]

这条的普适形态：**变异被「另一道门」抓住，不等于「这道门有效」**。

### 两侧色值要逐字节同表（E61）

py 侧原本没有 `LINE` 常量，最接近的是 `BORDER=(209,213,219)`，canvas 的 `LINE` 是
`#cbd5e1`=(203,213,225)。差 6/2/6，肉眼完全看不出。第一版图省事写 `… else LINE` 直接 `NameError`；
要是当时「就近」改成 `BORDER`，带颜色比对的像素断言会全部静默偏色，而画面看上去正常。
最终显式加 `TRACK_OFF=(203,213,225)` 并注明与 js 的 `LINE` 同值。

### 读像素的判据，取点前先想清楚盒子会画出什么

`check_paint` 新增六项，首轮红三项，全是**判据自己站错位置**：

- 「Checkbox 勾上是主色填充」取 `(8,16)` —— 正好压在白勾的线上
- 「Switch 关着是灰轨道」取 `(6,16)` —— 关态白圆钮占 `x+2..x+22`，这一枪打在圆钮里
- 「Switch 关着圆钮在左」写成 `near(...) is False` —— 实际就该是白，方向写反

盲取中央 = 大概率戳到标签或图形主体。**任何读像素的断言，取点前先在脑子里过一遍这个盒子画成什么样。**

### 截至 M2-L 的数字（M2-K 段落当时没单列，这几行后来被后续段刷新过）

- `moon test` **126/126**、`cmd/api` **53/53**
- `check_api` **19 段 RESULT OK**、`check_paint` **12 项红 0**、`gate.py` **7 道全绿**
- 11 屏 **96 盒、0 拒绝**（语料零 `checked`/`on`，19e 钉住「本段零几何改动」）
- 变异 **4/4 CAUGHT**，四处各有专属判据
- 度量 `p=0.2222` `c=0.9825（56/57）` `d=4.91（66 条）` `e=0.0（59/66 可判）` `τ=0.0190（27 样本）` → **`H=0.2281 healthy`**，`loopValue 0.5763`（59 闭 / 34 沉淀）

### 这一族还没做

- ~~**点一下翻转**~~：已由 M2-L 落地（state 第五段 `checked` + 三动词 + 自动翻转）
- **`Tabs.active`**：它是索引，要表达「第 N 段高亮」必须先有「段」实体，而盒表里 `Tabs` 是单盒——
  做它等于先改 `Tabs` 的布局模型（牵动几何/命中/裁剪/滚动），另一个量级
- ~~**`on_change`** 的绑定执行~~：已由 M2-M 落地（`Checkbox`/`Switch`，顺序 blocker→toggle→on_change→on_tap）；
  `TextField.on_change` 仍未接（要穿 `lumen_input` 链路），`Slider.value`、`ProgressBar` 的进度值、`tone4` 也未接

## M2-L 点一下真的会翻转（API 1.14.0）

M2-K 让开关**第一次有状态**，但只到首帧为止。M2-L 的病是「画出来点不动」：`dispatch` 点中
`Checkbox`/`Switch` 仍 `handled=false`，`state="checked=cb"` 被规范化吞掉且 `rejected=0`。

修法与 M2-G 的 `sel` 同构：**声明只是初值，state 是唯一真相**。`UiState` 加第五段 `checked`
（排在 `selected` 之后）+ 第六段 `unknown`；`init_checked(nodes)` 折声明；`mark_checked` 覆盖
`on_of`；`mark_view(boxes, sel, checked)` 成为视图位唯一收口。三个动词 `check`/`uncheck`/
`togglecheck`，点击走**自动翻转**（不需要写 `on_tap`：翻转是控件语义，不是页面动作）。
顺序 **blocker → toggle → on_tap**——M2-J 的 `enabled:false` 必须先吞掉这次点击。

未知段原样保留、不报错（**保留 ≠ 校验**，强诊断要改回包形状，留给后续段）。

两件流程事故换来两条纪律：① `check_api` 读的是构建产物 `assets/render/lumen_api.js`，
改源码不重建它看不见变异——已给 `gate.py` 加第 0 道 `build_js`；② 变异脚本恢复只从**内存原文**
写回（不写 `.bak`），且不许并发跑同一份源码。

## M2-M 一个控件改另一个控件（API 1.15.0）

M2-L 让开关点得动了，但点动之后什么也不发生：`on_change` 写在 schema 里、被闸门收了、
被 `on_of` 读了，**没有代码执行它**；`enabled: false` 也只能写在声明上，宿主改不了——
「勾选同意 → 提交可用」这条最普通的表单链路在结构上无法表达。

实验三条事实（`.csiv/exp_m2m.mjs` / `exp_m2m2.mjs`）：`[A]` 点带 `on_change` 的 Checkbox →
`state="checked=agree"` 而 `submit.en` 仍 `true`（`on_change` 等于没写）；`[B]` 手写 `enable:b2` →
`handled=false`（动词不存在、静默失败）；`[C+D]` 递回 `disabled=b`，没写 `enabled` 的按钮照样
`en=true` 且段被原样保留（`disabled` 段完全无效）。

- 落点：`UiState` 第六段 `disabled`（排在 `checked` 之后）+ 第七段 `unknown`；
  `init_disabled(nodes)` 折声明；`mark_view` 变**四参**；`mark_enabled` 覆盖 `enabled_of`
- schema：`Checkbox`/`Switch` 补 `enabled`（`fieldsTotal 346→348`，`tools/gen_schema.py` 幂等）。
  **不补就只能伪造**——实测不补时 `enabled: false` 被 E1a 整行拒，`disabled` 段根本立不起来
- 语义：`en` 的真相是 state 的 `disabled`；**缺段 = 全可用**（危险的默认，与 `checked` 缺段=全关相反）；
  非 `Button`/`Checkbox`/`Switch` 恒 `true`
- 为什么不能「缺段保持声明」：那样宿主永远无法把禁用的按钮**打开**，而「勾选同意 → 提交可用」
  正是本段唯一的业务价值。代价写进契约最强措辞，并由 A31（两条只差 state 的对照）显式钉住
- `on_change` 顺序 **blocker → toggle → on_change → on_tap**；**失败不回滚翻转**
  （翻转是控件语义，`on_change` 是附加副作用；宿主写错 id 不该让用户点了没反应）
- 门禁第 21 段：21a 控制变量（只改 `disabled` 段，差异键恰好 `en`）/ 21b 真执行 / 21c 禁用优先 /
  21d 副作用不漂移 / 21e 真语料零副作用 / 21f 版本与段序
- 变异 **7/7 CAUGHT**

### 两条判据是从事故里长出来的

- **E69 变异自愈必须落在启动时**：`finally` 只保护「正常返回/抛异常」。PowerShell 工具 10 分钟上限
  整体掐断进程时 `finally` 不跑，`init_disabled` 停在 `if false {`；下一个进程看到的是**看起来正常**
  的工作区，报 `[SKIP] 锚点未找到`，差一点把「MUT-3 根本没验证」记成「这处变异跑不了」。
  现在 `mut_m2m.py` 启动先 `selfheal()`（变异体在、原串不在 → 定点反向替换）；
  **不用 `git checkout`**，工作区有 370 行未提交改动，checkout 会一起丢掉。
- **E70 门禁取不到对象必须自己报红**：MUT-7 让 `enabled` 从 schema 消失 → E1a 整行拒 →
  `boxes.find(...)` 返回 `undefined` → `subB.x` 抛 `TypeError`，**红行数 0**；而变异脚本按 `rc != 0`
  记账，差一步就把「门禁崩了」记成「判据抓到了」。判据三态：绿 / 红 / **自身失效**，
  第三种必须落在红里——「失效」意味着这条不变式此刻没被验证，与「验证通过」等价危险。

### 本段数字

- `moon test` **152/152**、`cmd/api` **61/61**（`check_tests` 基线同步升到 152 / 61）
- `check_api` **21 段 RESULT OK**、`check_paint` **12 项红 0**、`gate.py` **8 道全绿**
- 11 屏 **96 盒、0 拒绝**，且 **0 个 `en=false`、0 个 `disabled` 段**（21e 钉住本段零副作用）
- 变异 **7/7 CAUGHT**（6 处由 `check_api` 抓、MUT-6 由 `moon test` 的 S27c 抓）
- 度量 `p=0.5` `c=0.98（49/50）` `d=4.91（69 条，沿用窗口）` `e=0.0（62/69 可判）`
  `τ=0.0178（29 样本）` → **`H=0.2737 healthy`**，`loopValue 0.5968`（62 闭 / 37 沉淀）

### 这一族还没做

- **`TextField.on_change`**：要穿 `lumen_input` 的受控链路（输入事件与点击事件是两条路）
- **`Slider.value` / `ProgressBar` 的进度值**：值要参与测量（改宽度），不只是标个字段
- **`Tabs.active`**：必须先让 `Tabs` 有「段」实体，等于改布局模型
- **`Dialog.on_close`**、`tone4` 接入、`sel × tone` / `disabled × selected` 的组合样式、
  `visible_when` 数据驱动可见性、密码「点眼睛看明文」、`Button.loading`

## M2-N `ProgressBar.value` 真参与绘制（API 1.16.0）

**这一段补的是「收了却没人执行」的第四例**：`ProgressBar` 的 `value`/`total` 从 M0
起就在 schema 里，语法闸门也一直把两者钳在 `[0,100]`（`value: 180` 整行拒，`E1b`），
但两侧绘制都写死 `0.4`——`value: 0` 与 `value: 100` 画出来一模一样，盒表里也没有任何比例字段。

实验三事实（`.csiv/exp_m2n.mjs`）：

```
[A] 盒的字段: id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec,tone,en,on
[A] 盒里有没有任何比例字段: (无)
[B] value=0 == value=40 ?  true
[B] value=0 == value=100?  true
[C] canvas 侧填充比例 0.4 / paint 侧填充比例 0.4
```

要点：

- **`Box.prog` 是千分比（0..1000），追加在盒 JSON 末尾（`on` 之后）。**
  千分不是百分：`value:1, total:3` 要表达成 `333`；只给 `33` 会让绘制层再舍入一次，
  两侧就必然对不齐。
- **`total` 不写按 100。** 最直觉的写法（只写 `value: 60`）必须就是 60%。
  写成按 0 处理的话，最直觉的写法反而画空槽——MUT-2 专钉这条。
- **`total <= 0` 给 0**（除零保护，`total: 0` 表达「没有内容」）；**`value > total` 钳 1000**。
- **非 `ProgressBar` 恒 0，含 `Slider`。** 滑块可交互，值归 state 不归声明；
  现在给它算 prog 等于宣布「声明值就是滑块的真相」。
- **两侧绘制只做 `w * prog / 1000`。** 谁都不许自己再算比例——一算，「盒表与像素同源」就成巧合。
- **`prog` 不进状态串**：它是常量不是状态，进 state 等于让宿主每次点击回填一个不变的值。
- 布局不受影响（22e 钉：三态下 `x/y/w/h` 逐字节相同）。

**这一族还没做**：`Slider` 的拖动（要命中测试支持拖动 + 新动词）· `ProgressBar.tone`
（`tone_of` 至今只对 Button 生效）· canvas 侧的**像素级**判据（现在只有 22g 源码审计，
弱判据；要补得在 headless Chrome 里读 canvas 像素回传，属「两侧渲染一致性」那件事）·
`Button.loading` · `Tabs.active`（要先让 Tabs 有「段」实体）· `visible_when` 数据驱动可见性。

**本段数字**：`moon test` 161/161 · `cmd/api` 64/64 · `check_api` 22 段 RESULT OK ·
`check_paint` 17 项红 0（新增 5 项 ProgressBar 像素断言）· 11 屏 96 盒 0 拒绝 ·
`gate.py` 8 道全绿 · 变异 8/8 CAUGHT · `c=1.0`（9/9）· `H=0.3626 healthy`（`p` 口径本轮纠正为
「通过率」，与历史不可比）。

**两处判据纪律（新增）**：

- **E74**：变异检验每条变异前必须重建产物。非 `.mbt` 的变异不触发重建，跨变异会读到上一条的
  残留产物并制造**假 CAUGHT**——MUT-7 批量跑 CAUGHT、单独跑 MISS 就是这么来的。
  判据形状：同一条变异「批量跑」与「单独跑」结论必须一致。
- **E73**：度量项定义以 `度量.py` 的 `LABELS`/`sign` 为准。`p` 是「通过率」不是「首轮走红率」，
  方向相反，历史上因此把 H 低估了约 0.075。

## M2-O `tone4` 真参与绘制（API 1.17.0）

`Badge` 与 `ProgressBar` 的 `tone` 字段从 M0 起就在 schema 里，闸门还管得很严
（`tone: Danger2` / `tone: danger` 都整行拒，报错列出可选值），但**五种写法盒表逐字节相同**、
`tone` 产物恒空串、两侧颜色写死（Badge `#ef4444`、ProgressBar 主色）。

这是「收了却没人执行」的第五例，也是最隐蔽的一例：产物字段就叫 `tone`，与 Button 的产物同名，
看盒表的人会以为它早就通了——而 `tone_of` 第一行是 `kind != "Button" → ""`。

要点：

- **产物 `tone` 是颜色角色，不是声明枚举**。角色集 = `variant4 ∪ tone4` =
  `primary/secondary/ghost/neutral/warning/danger`（6 个）。两套枚举值域不同
  （`variant4` 有 Secondary/Ghost 无 Neutral/Warning，`tone4` 反过来），
  **合并成一个词表正是这一层的意义**：绘制层拿到的是「警示色」，不是「用户写了 Warning」。
- **来源按组件分开**：`Button` 读 `variant`；`ProgressBar`/`Badge` 读 `tone`；其余组件空串。
- **越域不校验**：`Button { tone: … }` → `E1a`（组件无此字段），`Badge { variant: … }` → 同样 `E1a`。
  闸门已拒的写法，在 `tone_of` 里再判一次就是永不执行的空话（与 M2-H 删 `to_lower()` 同理）。
- **缺省等于改动前的像素**：`ProgressBar` 缺省 `primary`（原来是蓝）、`Badge` 缺省 `danger`
  （原来是 `#ef4444`）。两个缺省写进 schema 的 `default`，并由门禁 **23e** 断言
  「盒表缺省 == schema default」——否则 `default` 只是注释（`gen_schema.py` 不读它，
  `generatedSha256` 一字未变可以作证）。
- **ProgressBar 的槽恒灰**：灰的意思是「未填充」，不是「中性」。`tone: Neutral` 若把整条刷灰，
  进度就看不见了。只有填充段吃 tone。
- `tone` 不进状态串、不影响布局。

**这一族还没做**：`Button.loading` · `Tabs.active` · `Dialog.on_close` · canvas 侧的**像素级**判据（现在只有
23i/23j 源码审计 + 23f 色表一致，都是弱判据）· `tone × en` 的派生色（禁用态现在统一灰化、不看 tone）·
全局主题 / palette 注入。

**本段数字**：`moon test` 165/165 · `cmd/api` 68/68 · `check_tests` 165/68 · `check_api` 23 段 RESULT OK ·
`check_paint` 25 项红 0（新增 8 项 tone 像素断言）· 11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 ·
变异 **10/10 CAUGHT** · `c=1.0`（25/25）· `H=0.3626 healthy`。

**顺带关掉的两个闸门缺口**（都不在计划里，是施工时撞出来的）：

- `tools/check_tests.py` 的 `DEFAULT_MIN_TESTS` 停在 **148**，而多轮记录声称 161——
  148 ≤ 165，门禁一直绿，等于**删 13 个用例也不会红**。已改 165。
- schema 的 `default` 原来**只是文档**：`gen_schema.py` 不生成它、运行时也没人读。
  现在由 23e 盯住（**E75**）。

判据纪律新增两条：**E75**（`default` 必须有门禁断言） · **E76**（颜色角色由绘制层独占，
声明枚举不得进绘制层）。

## M2-P `Slider.value` 真参与绘制（API 1.18.0）

`Slider` 的 `value`/`min`/`max` 从 M0 起就在 schema 里，但**连初始值都没画**：
`value:0` 与 `value:100` 的盒**逐字节相同**，两侧都把拇指写死在 `x + w/2`，
`min:0 max:1000 value:500` 与 `value:50` 盒也相同。用户写 `value: 80`，滑块仍在正中间。

这是「收了却没人执行」的**第六例**，也是 M2-N 亲手留下的：M2-N 定「非 ProgressBar 恒 0，
含 Slider——它可交互，值归 state 不归声明」。理由对（拖动确实该归 state），但它掩盖了
「首帧总得有个位置，而那个位置只能是声明值」。

要点：

- **`Box.frac : Int` 千分比**，追加在 `prog` 之后（盒 21 字段）。`frac = (v-min)*1000/(max-min)`，
  两端先钳死、再对正数 half-up；`max <= min` → 0；缺省 `min=0 / max=100 / value=0`。
- **不与 `prog` 合并**：`prog` 归 `total`（进度），`frac` 归 `min/max`（位置）；注入面也不同
  （Slider 吃 state 的 `value` 段，ProgressBar 不吃）。合并省一个字段，代价是「谁决定这个数」变模糊。
- **`frac` 取注入后的字段**：`with_values` 的判断从 `n.kind == "TextField"` 扩到
  `|| n.kind == "Slider"`（4 行）。这不是新机制——M2-C 给 TextField 就是这么做的；
  不扩也能过 A40–A43，但门禁 24i 会红，而那条判据是为「拖动段不用再改布局」立的。
- **缺省 `frac=0` 而不是 500**：M2-O 立的「缺省必须等于改动前像素」有个前提——改动前那个像素
  得有意义。没写 `value` 的滑块没有位置可言，落在左端（`value==min`）才是语义。语料零 Slider
  （96 盒实测全 0），所以不动任何已有屏幕。
- **不动 `init_state`**：声明值不折进 `value` 段（零契约破坏，`with_values(…, [])` 回落声明值
  已经正确）。折出留给拖动段。

**本段撞出的一处真裂缝**：`paint_layout.py` 的 ProgressBar 原来用 `round()`——Python 是
**银行家舍入**、JS `Math.round` 是 `.5` 进位；Pillow 侧 `w` 已乘 `SCALE=2`，`82*250/1000 = 20.5`
→ 差 1 像素。语料宽度全偶数，25 项像素断言一直绿。已改整数 half-up `(w*prog+500)//1000`，
并造 `Column{width:41}` + `ProgressBar{value:25}` 的分歧点用例（E79）。

**这一族还没做**：`Button.loading` ·
`Tabs.active` · `Dialog.on_close` · canvas 侧的**像素级**判据（`frac` 现在只有 24j 源码审计）·
`tone × en` 派生色 · 全局主题/palette。

**本段数字**：`moon test` 169/169 · `cmd/api` 72/72 · `check_tests` 169/72 · `check_api` 24 段 RESULT OK ·
`check_paint` 35 项红 0（新增 8 项 Slider 像素 + 2 项跨语言舍入）· 11 屏 96 盒 0 拒绝且 `frac` 全 0 ·
`gate.py` 8 道全绿 · 变异 **11/11 CAUGHT** · `c=1.0`（10/10）· `H=0.3626 healthy`。

判据纪律新增一条：**E79**（跨语言像素宽度必须用整数算术，不得依赖任一侧的 `round()`）。
先红纪律本段第一次做到干净：新增判据 22 条、先红 4 条、**4 条全是真的**；但同一纪律没覆盖到
变异脚本（首跑 8/10，两条假 MISS 都是脚本的错——变异体不构成语义变更 / 判据通道绑错）。

### M2-Q `Slider` 拖动：`drag` 段 → 比例反解 + `step` 吸附（API 1.19.0）

**一段话**：宿主在 `pointermove` 时写 `drag=s:720`（盒内千分比），库把它翻成刻度值
（`min/max` 反解 → `step` 吸附 → 钳位）写回节点 `value`；`frac_of` 重算出吸附后的位置。
抬手删段即结束。`UiState` 加第八段 `drag`（`id:整数`，与 `scroll` 完整同构）。

**为什么切在比例上**：绝对坐标要先有几何才折得出值，而几何在布局后、状态解析在布局前
（E80）。宿主只做除法（它有盒表），库只做语义（它有 `min`/`max`/`step`）。

**吸附必须可见**：`step:5` + 72% → 70 → `frac=700`。输入与产物不相等是正确行为（E81）。
若期望「输入 720 得 720」，等于要求库不吸附——`step` 又变成收了没人执行的字段。

**实现**：`input.mbt` 新增 `with_drag(nodes, drags)`，排在 `with_values` 之后（drag 覆盖 value）；
`event.mbt` 的 `parse_state`/`encode_state` 加 `drag` 段（段序 `…value→drag→unknown`，
`0` **不省**，与 `scroll` 相反是因为「拖到最左」本身就是信息）；`dispatch`/`input` 两条链
都串上 `with_drag`；`schema` 给 `Slider.step` 补 `default: 1`；`api-contract.json` 到 34 条
`dispatchRules` + 8 条 `inputRules`。

**本段数字**：`moon test` **178/178** · `cmd/api` 72/72 · `check_tests` 178/72 ·
`check_api` **129 项** RESULT OK（新增 25a–25k 十一条）· `check_paint` **37 项**红 0
（新增 `sl_snap` 两项）· 11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 · 变异 **8/8 CAUGHT（首跑全中）** ·
`c=1.0`（47/47）· `H=0.3626 healthy`（第四次同值，H 不感知功能增长）。

**两处检验器缺陷**：① 22f/24f 硬写版本号，bump 后红而代码正确（M2-P 只修了 21f 并把坏味道
写进注释）；② 25h 第一版判不出解析期钳位（目标实现与兜底实现都满足同一断言，MUT-8 会 MISS）。
另删 `with_drag` 的 `cand < lo` 不可执行分支，覆盖率 46/49 → 47/47。

判据纪律新增四条：**E80**（坐标折算分两段：宿主给比例、库给语义）· **E81**（吸附必须可见，
最终 `frac` 允许 ≠ 输入比例）· **E82**（版本号只能有一个可写来源）· **E83**（判据必须能区分
目标实现与兜底实现）。
### M2-R `ListTile` 的两行与尾随：`sub`/`tr` 进盒 + 高度 48/64 由布局核定（API 1.20.0）

**一段话**：`ListTile.subtitle` 与 `ListTile.trailing` 从「声明期收了、全链没人读」变成真渲染——
副行 12 号次级灰画在标题下一行、尾随右对齐；有副行的 tile 高 48 → 64。盒表新增 `sub`/`tr`
（`label` 之后，盒 23 字段），契约 `boxes` 模板同步。

**起点是一张审计表，不是需求**：切段前跑 `.csiv/exp_m2r_audit.mjs`，对 21 个组件的每个字段各取
两个**都不等于对方**的显式值，比盒表是否**逐字节相同**。判法是强判据——两侧绘制是盒表的纯函数，
盒表相同即「该字段不动布局也不动绘制」。结果 **VISION 41 / BLIND 24 / SKIP 10**，`ListTile.subtitle`、
`ListTile.trailing` 正在 BLIND 里（全表 `.csiv/audit_m2r.json`，后续每段从里面挑一条清）。
审计本身先错了两次：只跟「不写」比会把「变体值等于缺省值」判成 BLIND；base 结构让字段无从显现
（Row 两子等高、Column 子占满宽、ScrollView 不固定高）。

**七条口径**：盒字段名 `sub`/`tr`（绘制语汇不是声明语汇）· 键序 `label→sub→tr→src` ·
**高度只由 `sizeof` 决定**，绘制层不许自己加高 · **不写 ≡ 写空串**（逐字节同盒）·
`trailing` 不改几何、右锚用整数估算宽 `len*12` 且两侧同式 · 副行/尾随不进状态串 ·
版本 1.20.0。

**实现**：`layout.mbt` 的 `Box` 加两字段、`emit` 填值、`sizeof` 的 `ListTile` 分支改条件 64/48、
`layout_json` 补两个键、5 处盒字面量复制补字段；`scroll.mbt` 两处复制同步。两侧绘制各自新增
`MUTED_INK` 并重写 `ListTile` 分支——顺带修掉一处**一直存在但没人看**的不一致：文字左边距
canvas 用 `8*S`、Pillow 用 `2*SCALE`（差 6px），此前没有任何断言看 `ListTile` 文字位置。

**本段数字**：`moon test` **186/186**（双后端）· `cmd/api` 72/72 · `check_tests` 186/72 ·
`check_api` **139 项** RESULT OK（新增 26a–26j 十条）· `check_paint` **40 项**红 0
（新增 `lt_two`/`lt_one` 三条，`ink_band` 扫整条文字带）· 11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 ·
变异 **8/8 CAUGHT**（首跑 7/8）· `c=1.0`（7/7）· `H=0.3626 healthy`。

**先红只有 1 条真红**：A59 `48 != 64` 是真断言红；A61/A62/A64 是不变量用例；A66 首跑报 `Error`，
真因是**测试自己多行折行漏了一个字符串闭合引号**（用 3..40 字长度阶梯排除了「与长度相关」）。
`Error` 与「断言红」必须分开看。

**两处缺陷（都已记账并关闭）**：① MUT-6 MISS——「副行是次级灰」的断言首版 `tol=40` + 带 30..44，
带区串进尾随笔画、墨色字的抗锯齿边缘又被数成次级灰；改 36..50 + `tol=6` 后 CAUGHT。
② `paint_layout.py` 的尾随 `tx` 把**已是像素坐标**的 `w` 又乘一次 `SCALE`，尾随被画到画布外
（画布宽 1280、`tx`≈1280）——补第三条断言（右 60px 内有灰）后才红：**先红的是断言，不是缺陷**。

判据纪律新增两条：**E84**（新增可视字段必须三处齐全：盒字段 / Pillow 像素 / canvas 绘制源码）·
**E85**（占位必须由布局核决定，判法要用命中测试，不是只断言 `h`）。

### M2-S `Text.weight` / `Text.color`（API 1.21.0）

**起点实验**（`exp_m2s.mjs`，跑在 1.20.0 上）：`weight:400`/`700`、`color:Rgb(214, 48, 49)`/
`Named("error")`/`Named("on_surface_variant")` 五种写法 `rejected=0`、盒表与 base **逐字节相同**、
两侧源码剥注释后**零处**读这两个字段。闸门收、解析器存、布局核不读、绘制不画——
「收了没人读」的第六例。语料里 12 处 `weight`、6 处 `color` 一直被整条丢掉。

**一个决定口径的事实**：`color` 在 `node.fields` 里是**未解引原文**（`Rgb(214, 48, 49)` 就是一串文本），
所以语义色只能在**库侧**解析，绘制层认不出这三种写法。

**七条口径**：盒字段名 `wt`/`ink`（插在 `size` 之后）· **`wt=0` 是「没写」的哨兵**，
绘制层 `w = wt==0 ? 400 : wt`（缺省填 400 会给全部 96 盒多插 `wt:400`，像素回归全失效，E86）·
`ink` 存规范化 `#rrggbb`，`Named` 库侧折成具体值、绘制层不许持有声明名（E87）·
显式 `ink` 覆盖 `tone` · **只有两档渲染**（`>=600` 算粗，两侧都没有可变字重字体，写「9 档」是空诺，同 D27）·
`wt`/`ink` 不进状态串 · 版本 1.21.0。

**实现**：`Box` 加 `wt`/`ink`；新增 `wt_of` / `ink_of` / `ink_of_raw` / `named_ink` / `hex2` /
`first_quoted` / `rgb_ink` / `str_starts`；`emit` 填两行；`layout_json` 插两段；5 处盒字面量补字段
（`layout.mbt` 3 + `scroll.mbt` 2）。**踩坑**：`raw.trim()` 返 `StringView` 需 `.to_owned()`、
`String` 无 `char_at`（用 `has_prefix`）、`split` 返 `Iter[StringView]`；
`layout_json` 插段吃掉上一字段的闭引号 → `"ink":"#d63031,"sel":false` 让 `JSON.parse` 崩在
position 219，靠 `.csiv/peek_m2s.cjs` 打印原始串定位。

**本段数字**：`moon test` **204/204**（双后端）· `cmd/api` 72/72 · `check_tests` 204/72 ·
`check_api` **149 项** RESULT OK（新增 27a–27j 十条）· `check_paint` **43 项**红 0
（`tx_red` / `tx_plain` / `tx_bold` 三条：红字带红 ≥30 / 无 `color` 同带红 ≤2 / 加粗笔画 ≥ 常规 ×1.15）·
11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 · 变异 **10/10 CAUGHT**（首跑 8/9）·
`c=0.9623`（51/53）· `H=0.3521 healthy`。

**先红这次是真的**：A68/A69 在实现前跑出真断言红（`assert_true` 假）：写 `color`/`weight` 的屏与
不写的屏**不可能**逐字节相同。188 tests / 2 红。

**MUT-7 又一次 MISS，又是通道问题**：`b.wt * 0`（拿到字重但永远常规）。① 靶门绑在 `check_paint`，
而它只渲 Pillow 替身、不执行 `lumen_canvas.js`；② 27i 原判据「源码出现过 `b.wt`」对 `b.wt * 0` 仍真。
修法：27i 加 `wtPass`（`case 'Text'` 块体内 `b.wt` 必须原样作 `text()` 末参，`/,\s*b\.wt\)/`）、
靶门改 `check_api` → 10/10。新增 **MUT-10**：`hex2` 钳位上下限写反，由 `moon test` 的 A85 抓。

**覆盖率第一版 0.806 是假低**：删掉 `named_ink` 里四条没人用的映射与重复钳位的 `hex_digit`
（不可达代码不该存在）→ 0.8679；再补 A80–A85 六条**畸形 `color`**（空串 / `Named` 无引号 /
三位色值 / 通道不足 / 非整数 / 越界钳位）→ **0.9623**。剩 2 行是 coverage 行号映射噪声
（同一 `match` 两臂被 A72 与 A81 钉住）：**行计数与断言冲突时以断言为准**。
A81 还教了一件事：`color: Named`（无引号）**闸门就会拒**，造不出这种声明 → 降为函数级断言
`ink_of_raw("Named") == ""`。**声明级非法用函数级用例，值级畸形才用声明级用例**。

判据纪律新增三条：**E86**（补字段不许动既有盒，未写必须有哨兵）·
**E87**（语义色在库侧解析，绘制层只吃具体值）·
**E88**（变异必须挂在真的执行到被改代码的那道门上）。

### M2-T `Image.fit` / `Image.radius`（API 1.22.0）

**起点实验**（`exp_m2t.mjs`，跑在 1.21.0 上，200×120 框八组）：`fit: Cover/Contain/Fill`、
`radius: 0/16/64`、两者同写——全部 `rejected=0`、盒表与 base **逐字节相同**、盒里 25 字段
无 `fit`/`radius`、几何一律 200×120、两侧源码剥注释后 `fit:false radius:false`。
**「闸门认、链路不认」的第七例**。语料实证：`fit: Cover` 出现 3 处（`02`/`03`/`08` 屏的 hero 与
avatar）、`radius` 3 处（12/16/48），而绘制层一律固定 10px 圆角——写的和看到的，两回事。

**八条口径**：盒字段 `fit`/`radius` 插在 `src` 之后（`Box` 25 → **27 字段**）·
`fit` 存规范化小写 `cover`/`contain`/`fill`，**空串=没写**，缺省表现=铺满（与改前像素一致，不动 96 盒基线，
E86）· **`radius` 的哨兵是 `-1` 而不是 `0`**——`0` 是合法值（直角），拿 0 当哨兵则「没写」与「要直角」
不可区分（**E89**：哨兵必须落在合法域之外；对照 `weight` 合法域 100..900 所以 `wt=0` 可以用）·
两者都不改几何（布局核不读，与 E85 是分工）· 绘制只有**两档可见差异**（contain 缩进居中 / 其余铺满），
**`cover` 与 `fill` 逐像素相同**，不承诺可区分（纯色占位块没有宽高比，同 D27），但盒里可辨 ·
圆角钳到 `min(w,h)/2` 是绘制层边界纠正，盒里保留声明值（同 drag 两段式）· 不进状态串 ·
版本 1.22.0、`dispatchRules` 36 → **37 条**。

**实现**：`Box` 加两字段；新增 `fit_of`（`Image` 才读）/ `radius_of`（`int_field(...,"radius",-1)`）；
`emit` 补两行；`layout_json` 在 `src` 后插两段；5 处盒字面量补字段（`layout.mbt` 3 + `scroll.mbt` 2）。
两侧绘制重写：canvas `case 'Image'` 两档 + `Math.min(r0*S, Math.min(iw,ih)/2)` 钳位；
Pillow `Image` 分支 `_fit`/`_r0`/`_rd` 钳位 + contain 居中。

**本段数字**：`moon test` **215/215**（双后端）· `cmd/api` 72/72 · `check_tests` 215/72 ·
`check_api` **159 项 / 28 段** RESULT OK（新增 28a–28j 十条）· `check_paint` **47 项**红 0 ·
11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 · 变异 **10/10 CAUGHT**（首跑 9/10）·
`c=1.0`（16/16）· `H=0.3626 healthy`。

**先红是真的**：A86/A87 在实现前跑出真断言红（`false is not true`）：写 `fit`/`radius` 的盒与
不写的盒**不可能**逐字节相同。206 tests / 2 红。

**A93 首跑 `Error`，被删**：想用 `ListTile` 带 `fit` 测「非 Image 恒哨兵」，但 `fit` 在 `ListTile` 上
**解析层就拒**，这种声明造不出来（与 M2-S A81 同型）。改由 `check_api` **28f 遍历真实 96 盒**断言
「所有非 Image 盒 `fit=="" && radius==-1`」——更宽、且不依赖非法声明。

**MUT-5 首跑 MISS，是「无效变异」**：变异体是 Pillow 侧圆角不钳位（`radius:128` 在 40 框上溢出），
门禁全绿。真因：**PIL 的 `rounded_rectangle` 自己把 radius 钳到半边**，不钳位画出来的像素与钳位
**完全相同**——行为没变，任何断言都看不见。这不是判据松（E83），也不是门没跑到（E88），是第三种：
**底层库把变异兜住了**。处置：迁到 canvas 侧（`rr()` 自绘弧不钳位会画出 128 半径的弧），
靶门改 `check_api`，28i 增 `jsClamp` → 全量 10/10。Pillow 侧钳位代码保留（正确的边界处理），
注释写明「不可观测，不在这儿装判据」——**不假装有判据**。

**像素判据踩了一个陷阱**：`check_paint` 的 `near()` 用 `NEAR_TOL=26`，而 `MUTED=(229,231,235)` 与
`WHITE=(255,255,255)` **正好差 26**——用 `near()` 写「角上留白还是填充」，两者会被判成同一个，
四条断言全部形同虚设还全绿。本段四条一律**精确比较**，背景取 `PAGE=(248,250,252)`。
**容差不是越大越安全**：容差一旦 ≥ 两个目标色的真实距离，判据就退化成「永远过」。

判据纪律新增两条：**E89**（哨兵必须落在合法域之外）· **E90**（变异必须先证明「行为确实变了」；
底层库兜住的变异是无效变异，既不算 CAUGHT 也不算 MISS）。

### M2-U `Row`/`Column` 的 `align` 两轴都生效（API 1.23.0）

**起点实验**（`exp_m2u.mjs`，跑在 1.22.0 上）：`Row` 300×120 + 两个 60×40 子、`spacing: 0`
→ 整排 120、余 180。`CenterLeft` / `Center` / `CenterRight` 三者给出**完全相同的盒表**
（a=(0,40)、b=(60,40)）——只有交叉轴（竖直居中）落地，**主轴（水平）被整条丢弃**。
`Column` 300×300 同理：`Center` / `CenterRight` 只动 x，`a.y` 恒 0（该是 110/220）。
`Top`/`Bottom` 这种单词被闸门拒（值域是九宫格 9 个组合）。

**这比「完全不生效」难发现**：画面**确实变了**（竖直居中了），人以为字段在起作用。
`align` 是九宫格，九宫格天生两轴，只落一个轴等于**一半语义被静默丢弃**。

**口径**：不写新的枚举解析函数——`cross_x` / `cross_y` 本身就是「取某一轴的成分」，
主轴只是**换一个轴问同一个函数**（两轴共用一套词表，永不分裂）。
主轴偏移：`total = Σ子尺寸 + spacing*(n-1)`（n<=1 不含 spacing）、
`free = max(内容区 - total, 0)`（**先夹 0**，溢出时 offset 恒 0，绝不产生负偏移）、
`off = free * k / 2`（整数除法）。偏移基准是**内容区**（扣 padding 与 title 高），不是整个盒子。
交叉轴一个字符不动（正交）。版本 1.23.0、盒仍 **27 字段**（只改 x/y 取值不改形状）、
`dispatchRules` 37 → **38 条**。

**这是语义修正，必须动盒表**（不适用 E86）。逐盒 diff：只有 3 屏 7 个字段变——
`03_detail` price 16→102 / buy 138→224（贴右）、`05_dialog` cancel 44→64 / ok 176→196、
`08_profile` s1 24→30 / s2 118→124 / s3 226→232（居中）；
`02` hdr 与 `03` title_row（`CenterLeft` → 主轴 0）与 `07_error`（内容撑满、`free=0`）**逐字节不变**。

**本段数字**：`moon test` **231/231**（双后端）· `cmd/api` 72/72 · `check_tests` 223/72 ·
`check_api` **180 项 / 30 段** RESULT OK（新增 29a–29k 十一条）· `check_paint` 47 项红 0（本段不动绘制）·
11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 · 变异 **10/10 CAUGHT**（首跑 9/10）· `c=1.0`（14/14）·
`H=0.3626 healthy`。

**先红是真的**：A98/A99/A100/A104/A105 五条真断言红（`false is not true` / `0 != 90` / `20 != 110`）。
A101/A102/A103 是**不变量用例**（防过度修正），实现前就绿，注释里写明理由。

**三处判据写错**：① A105 原设计用「带 `title` 的 `Card`」不可达——`title` 在 `Card`/`Dialog`/`ListTile`、
`align` 在 `Row`/`Column`，两者无交集 → 改测 `padding`（110 vs 130 可分辨）；
② 29c 把 `Row` 的 x 与 `Column` 的 y 拼成「组合」→ 改为「`Row` 的 `(x,y)` 必须是 9 个不同点」；
③ 29g 反向判据连错两次（先比不写、再比 `Center`）→ 最后比 `TopLeft` 的 `(x,w,h)`
（主轴同为 0、交叉轴不同）。**反向判据要先问「这两个声明的哪个成分是相同的」。**

**MUT-9 首跑 MISS = E90 第二次命中，形态更糟**：变异只改了 `free` 的**条件**没改返回体，
`h > ch` 时返回值完全相同——**行为没变**。M2-T 那次是 PIL 兜住（外部原因），这次是**脚本自己写漏**。
处置：变异体同时改条件与返回体 + 补 `check_api` **29k**（`padding: 20` 时 `a.y` 必须 110，
按整盒算得 130）→ 10/10 CAUGHT。**E90 必须是脚本动作，不是口号。**

判据纪律新增一条：**E91**（判据不许钉「全局版本号」与「全局计数」，只钉「我引入的东西还在」
+ 版本 `>=`）。28j 原文 `apiVersion === '1.22.0' && dispatchRules.length === 37`，
本段一升级就误红，而 M2-T 的规则一条没删——**这种判据是绿着死的**。

### M2-V 语义色板与「未知名不再静默」（API 1.24.0）

**这一段修的是我们自己造的缺陷**。M2-S（1.21.0）做 `Text.color` 时，`named_ink` 里本来有六条映射，
为了让变更覆盖率从 0.806 到 0.9623，删掉了「语料还没用到」的四条
（`primary`/`on_surface`/`outline`/`surface`），注释写的是**「永不执行的分支就是永远没被检验的代码」**。

这句话对，但用错了地方：那四条是**可达但没人测**，不是不可达。删掉后
`Named("primary")` 过闸门、进 `node.fields`、不生效、**不报错**——
于是在 1.23.0 的全量审计里，`Text.color` 这个「已经做完、有 18 条用例」的字段**仍判 BLIND**。
本项目第八例「闸门认、链路不认」，与前七例的区别是：**前七例是漏做，这一例是做过又拆掉**。

**口径：能过闸门的名字 ≡ 真能解析的名字。** E87 原来只要求「色值只有一份」，本段加严成
「**名字的可见集合**也只有一份」——两份一旦分开，漂移方向**永远**是「闸门更松」，
因为加名字时只改闸门那一处不会报错、也不会让任何用例红。

落成三段，各管一件事：

```moonbit
pub fn palette() -> Array[(String, String)]      // 12 条，唯一来源
fn named_ink(name) -> String                     // 遍历 palette()，找不到 ""
pub fn is_named_color(name) -> Bool              // 遍历 palette()，check.mbt 调它
```

12 个名字：`primary` `on_primary` `secondary` `surface` `on_surface` `surface_variant`
`on_surface_variant` `outline` `error` `on_error` `danger` `warning`。
**值与两侧绘制层既有常量逐条对齐**（起点实测 canvas 与 Pillow 都含全部 12 个色值，没有新造色）：
`primary=#2563eb`(`PRIMARY`)、`on_surface=#111827`(`INK`)、`secondary=#4f46e5`(`SEL`)、
`surface_variant=#eef2ff`(`SECOND_BG`)、`on_surface_variant=#6b7280`(`MUTED_INK`)、
`outline=#cbd5e1`(`LINE`)、`error`/`danger=#dc2626`(`DANGER`)、`warning=#f59e0b`(`TONE.warning`)。
`danger` 与 `error` 同值但两个名字都收（语料用 `error`、判据用 `danger`）。

**未知名从「静默」改为「拒绝」**：`Named("nope")` → `check_file` 拒（**E1b**，诊断既含「色板」
也含那个名字）；`Named` 无引号 / `Named()` 空名 → 也拒。`ink_of_raw` 的函数级回落仍是 `""`（不猜）——
函数级是「拿到字符串怎么解析」，声明级是「这个声明合不合法」，两层职责不同。

**语义升级两处，必须写明**：① `A73` 从「`Named("nope")` 回落空串」改为「被闸门拒」；
② `check_api` **27d** 只测「合法但解不出的引号色值」（`"red"`、`"#12345"` 仍为空串）。
判「是升级还是放松」的标准：改前那条断言，如果实现里永不修 `named_ink`，它会**一直绿**——
一条永远绿的断言，守的是「缺陷别好」。

**盒表逐字节不变**：`layout_*.json` 12 个文件一个字节没动。纯语义加严，不适用 E86 的重打基线；
反过来它也是一个自检——**色板扩展不许改变任何几何**，变了就说明有别的耦合。

**本段数字**：`moon test` **231/231**（双后端）· `cmd/api` 72/72 · `check_tests` 231/72 ·
`check_api` **180 项 / 30 段** RESULT OK（新增 30a–30i 九条）· `check_paint` 47 项红 0（本段不动绘制）·
11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 · 变异 **11/11 CAUGHT** · `c=1.0`（14/14）·
merged 覆盖 1262/1395 = 0.9047 · `H=0.3438 healthy`。

**审计复测（E92 的机器判据）**：

| 版本 | BLIND | VISION | SKIP |
| --- | --- | --- | --- |
| 1.23.0 | 18 | 47 | 10 |
| 1.24.0 | **15** | **50** | 10 |

`Text.color` 转 VISION，`Divider.color` 与 `Icon.color` 一并转。

**E92 两次现身**：① 起点缺陷本身就是「用删功能补覆盖率」；② 首轮覆盖率 `c=0.9286`（13/14），
唯一缺口 `check.mbt:194`（`Named()` 空名的诊断）——因为空名只在 `check_api` 的 30e 里测过，
覆盖率只统计 `moon test`。删掉那行诊断也能到 1.0，但那等于把「写了空名字也没反馈」变成永久行为。
动作是**补用例 A113**（补后 14/14）。判据：**覆盖率缺口优先用用例补；只许删「永远执行不到的代码」；
c 上升的同时 BLIND 不许增加。**

**变异首跑 11/11，但一条红因是错的**：MUT-9（`is_named_color` 恒 false）的第一红是
`01_login: js 与 native 不一致（js 9 盒 / native 10 盒）`——变异只重建 js 产物，
落盘 json 还是旧版，这条红**与变异内容无关**（任何改盒表的变异都会撞上）。
先试「连 native 一起重建」仍红（`check_api` 比的是落盘 json，要跑 `regen_layouts`），
最后**显式排除噪声**：只认目标判据红行，噪声单列计数。重跑后每条第一红都落在靶子上。
**噪声混进证据比没有证据更糟——它会让一条 MISS 看起来像 CAUGHT。**

**MUT-5/MUT-6/MUT-11 只有 `check_api` 抓到、`moon test` 全绿**：门要挂在真能看见它的地方（E83）。
反过来说，只写 wbtest 不写 check_api，这三条会全部假存活。

**E91 又中招三处**：`m2k_wbtest.mbt:24` / `m2l_wbtest.mbt:18` 的 `lumen_version() == "1.23.0"`、
`check_api` 29i 的 `apiVersion === '1.23.0' && dispatchRules.length === 38`。
三条红**没有一条指向本段的风险**。修法里还有一个坑：把等值改成 `>=` 时**不能拿字符串比**——
`'1.9.0' >= '1.24.0'` 在字典序下是 `true`，钉死至少会红，字典序会**假绿** → 补 `s30Ge()` 三段数字比较。
**同一个纪律沉淀一段又踩两次，说明「写进文档」不等于「有人会读」**，真正的解法是机器判据（30i 的做法）。

### M2-W `Dialog.mask` 整屏遮罩（API 1.25.0）

规格卡：`docs/规格卡-M2-W-mask.md`；判据：`docs/准出判据.md` 的 **E93**。

**一句话**：`Dialog.mask` 以前是「闸门全对、链路一个字都没有」——盒表 27 字段里没有 `mask`，
两侧绘制层一处都没接。本段把它接到像素上，并且第一次把「绘制顺序」写进契约。

#### 起点实测（`exp_m2w.cjs` / `exp_m2w2.cjs`，1.24.0）

| 写法 | `rejected` | Dialog 盒键数 | 盒表 |
|---|---|---|---|
| 不写 | 0 | 27 | 基准 |
| `mask: true` | 0 | 27 | **与基准逐字节相同** |
| `mask: false` | 0 | 27 | 同上 |
| `closable: true` | 0 | 27 | 同上 |
| `Text { mask: true }` | 1 | — | `E1a: Text 无字段 mask` |
| `Dialog { mask: 1 }` | 1 | — | `E1b: mask 需要 true/false` |

**闸门完备，链路全缺**。第九例「闸门认、链路不认」，也是唯一一例修的时候 `check.mbt` 零改动。

#### 口径

- 盒字段 `mask : Bool`，接在 `frac` 之后（第 **28** 字段），只有 `Dialog` 有值、其余恒 `false`。
- `false` 既是「没写」也是正确语义（缺省不该带遮罩）→ **不需要哨兵**（E89 不适用，与 `radius:-1` 不同）。
- **不改几何**（E86）：四坐标与不写时逐盒相同，布局核不读它。
- 遮罩参数：色 `(17,24,39)`、alpha `0.45`，两侧同值。
  0.45 不是审美——白底混完 `(144,148,156)`，差 **104** > `NEAR_TOL=26`，像素判据能精确判。
- **E93**：按 `parent` 链可达性分两趟，不许把「盒表先序」当契约。
  无遮罩时 `maskSplit` 返回 `null`，走原来的单趟（既有 96 盒像素不变）。
- 限制成文：同屏多遮罩只铺一次不叠 alpha；遮罩不参与命中测试。

#### 判据

| 位置 | 条目 |
|---|---|
| `m2w_wbtest.mbt`（lib，**新**） | A114 进盒 / A115 缺省与 false 等价 / A116 不改几何 / A117 非 Dialog 拒 `E1a` / A118 语料非 Dialog 恒 false / A119 语料 `confirm` 带遮罩 |
| `cmd/api/m2w_wbtest.mbt`（**新**） | A120 穿过边界 / A121 `dispatch` 不改遮罩 / A122 闸门边界不动 / **A123 kind 守卫（绕过闸门直接喂 `Node`）** / **A124 非法值折回不遮罩** |
| `check_api` 第 31 段 | 31a 进盒 / 31b 缺省与 false / 31c 不改几何 / 31d 非 Dialog 拒 / 31e 非 bool 拒 / 31f 语料唯一 / 31g E93 源码审计 / 31h 两侧常量同值 / **31i 分趟行为** / 31j 无遮罩返回 null |
| `check_paint` | P48 遮罩盖住 Dialog 外背景（差 ≥60）/ P49 没溢进 Dialog 内部 / P50 对照组底色 / **P51 depth=2 后代浮在遮罩上** |

`check_paint` 的遮罩判据**必须成对**：同一份声明只翻 `mask` 一个布尔，其余一字不改，
「变暗」才只可能来自遮罩（控制变量）。

#### 两次踩坑

**一、加第 28 个字段撞红 5 条老用例（E91 又中）**

```
m2p A42  count_of(g, "\"frac\":0}") == 4
m2p A43  count_of(b, "\"frac\":900}") == 1
m2l A25  contains("\"tone\":\"\",\"en\":true,\"on\":true,\"prog\":0,\"frac\":0}")
m2k A23  / A24  同上两向
```

五条红的形状一样：把「盒的最后几个字段」拼成字符串去比。靶子是「某个字段的值」，
实际钉的是「盒的尾巴长什么样」。改成 `box_field(out, id, "on")` 与
`m2w_field_count(json, field, value)`（后者认「值后必须是 `,` 或 `}`」，
`"frac":9000` 不会被 `"frac":900` 命中）。

`check_api` 的 22f/24f/29i/30h 同型（`n === 27`、正则要求 `frac` 收尾），改成契约驱动：
`ctrFields` / `shapeOk`（每盒键序列 == 契约 `array<{...}>`）/ `fieldBefore`（只问相对顺序）。
**从此加字段只改契约一处。** E91 反例清单扩到 12 处。

**二、变异首轮 7/10，3 条 MISS，修法不是放宽判据而是补判据**

| 变异 | 首轮 | 真因 | 修法 |
|---|---|---|---|
| MUT-2 删 `mask_of` 的 kind 守卫 | MISS | 语料里没有「非 Dialog 写 mask」的样本（闸门早拒） | A123/A124 直接构造 `Node` 绕过闸门 |
| MUT-5 `under()` 只判直接父 | MISS | 31g 是正则，看不见语义 | 导出 `maskSplit`，31i 用 depth=2 后代断分组 |
| MUT-10 `maskSplit` 只看自己 | MISS | 同上 | 同上 |

修后 **10/10 CAUGHT**。中间还纠了一次自己的错：MUT-5 第一版变异体把
`p = a.parent;` 换成 `ids.has(a.parent)` —— 那实际变成「走两步」，语义没变所以不红。
按 **E90**（变异必须先证明行为变了）改成整段替换为 `ids.has(b.parent || "")` 才红。
**变异体写错比判据写错更容易骗过自己**。

#### 判据区分力（独立实验，不写仓库）

`.csiv/exp_m2w_mask_reverse.py` 手工合成两个反例：

| | Dialog 外 | Dialog 内 | P48 | P49 |
|---|---|---|---|---|
| 不遮罩（基准） | (248,250,252) | (255,255,255) | — | — |
| 正确实现 | (144,148,156) | (255,255,255) | 绿 | 绿 |
| 反例A 就地只盖自己 | (248,250,252) | (255,255,255) | **红** | 绿 |
| 反例B 铺在最后 | (17,24,39) | (17,24,39) | 绿 | **红** |

#### 既有语料第一次「画面真的变了」

`05_dialog` 的 `confirm` 本来就写 `mask: true`（`corpus.mbt:56`）。接通后
`canvas_live.png` 里这一屏**肉眼可见地变暗**——前 27 个字段每次落地都要求
「语料盒子逐字节不变」（E86），这是第一次例外，因为 `mask` 改变的是
「谁压着谁」，不是「把已有的盒画得更准」。

#### 度量

覆盖率 merged **1268/1400 = 0.9057**（M2-V 1262/1395）；变更覆盖率 **c=1.0（5/5）**；
审计 **BLIND 15→14**（`Dialog.mask` 转 VISION）、VISION 50→51；
`moon test` **242** + `cmd/api` **75**；`check_api` **188 项 / 31 段**；
`check_paint` **51 项**；`gate.py` 8 道全绿；变异 **10/10**；**H=0.3434 healthy**；
台账 **94 条 / 89 闭**。

### M2-X `Dialog.closable` 的叉 + 命中顺序 = 绘制顺序（API 1.26.0）

规格卡：`docs/规格卡-M2-X-close.md`；判据：`docs/准出判据.md` 的 **E94**。

**一句话**：`Dialog.closable` 以前和 `Dialog.mask` 同病（闸门全对、链路全无）。
本段不但把它接到像素上，还先修了一个**不是本段造成**的缺陷——命中顺序用 `depth` 近似，
导致「对话框明明在不透明地盖着，点上去却触发了它后面的卡片」。

#### 起点实测一：第十例（`exp_m2x.cjs`，1.25.0）

| 写法 | `rejected` | 盒表 |
|---|---|---|
| 不写 | 0 | 基准（6 盒 / 28 键） |
| `closable: true` | 0 | **与基准逐字节相同** |
| `closable: false` | 0 | 同上 |
| `closable: true` + `on_close` | 0 | 同上 |
| `on_close: close_me`（裸词）/ `"close_me"`（引号） | 0 / 0 | 同上（两种词法都收，都没人读） |
| `closable: 1` | 1 | `E1b` |
| `Text { closable: true }` | 1 | `E1a` |

canvas 源码审计：`closable` **0 次**、`fillText("×")` **0 次**（唯一的 `×` 是
`figcaption` 里的 `${W}×${H}` 乘号，一处巧合，很容易误判成「已经画了」）。

#### 起点实测二：命中顺序不是「本段的坑」，是既有缺陷

叉该落在标题行右端——那个位置正压在 `05_dialog` 的 `row1` 上。拿 11 屏 6px 网格
（33720 点）比较 `hit_test` 与「盒表顺序最后一个包含点的盒」：

| 屏 | 分歧点 | 占比 |
|---|---|---|
| 其余 10 屏 | 0 | 0 |
| `05_dialog` | **542** | **1.61%** |

2px 细化后 **5232 个点**，只有两种形状：`confirm ← row1` 3704、`confirm ← row2` 1528。

根因：`confirm` 是 `root` 的直接子（depth 1），却盖在 `bg` 的后代 `row1`/`row2`（depth 2）上面。
`depth` 只描述声明树层级，覆盖层一出现，它和「谁盖住谁」必然分裂。

**用户体验一句话**：对话框明明是块不透明的东西，点上去却触发了它后面的卡片。
而它当时全绿——像素对、用例绿、审计绿，**没有任何判据在代数序**。

#### 口径

- **E94**：`hit_test` 只许按盒表顺序取最后一个包含点的盒，不许比 `depth`。
- 推论一：合成盒必须排在它所覆盖的盒**之后**（`05_dialog` 的 `acts`/`ok` 也压标题行右端）。
- 推论二：合成盒 `parent` 必须指真祖先、`depth = 父.depth + 1`
  （`hit_path` 上界是 `chain.length() <= depth`，少一会在回溯时提前停）。
- 叉是**盒**（`id = <Dialog id>__close`、`kind = "Close"`、`24×24`、`label = "×"`、
  `size = 16`、`radius = -1`）：命中/冒泡/状态覆盖只认盒，画个点不到的叉正是要消灭的形态。
- 在 `emit` 容器分支末尾 `out.push`，**不进 `kids_of`/`sizeof`** → Dialog 四坐标一字节不变（E86 成立）。
- **不加第 29 个字段**：动作从 Dialog 节点的 `on_close` 读，`dispatch` 手里就有 `nodes`。
  `handler` 报叉自己的 id、`action` 报动作串——分开才问得清「叉被点了但没关」与「对话框自己接了点击」。
- id 冲突（用户已声明 `<id>__close`）不合成：同 id 两盒会让 `hit_path` 回溯打转。
- 限制成文：遮罩不参与命中；`Close` 不参与 `enabled`（恒可点）；同屏多 closable 各有一个叉。
- 语料 `05_dialog` 的 `on_close` 由 `close_confirm` 改 `hide:confirm`——
  原值不在 `apply_step` 动词表里，点下去只会 `handled=false`（**动作语法是冒号，且裸词不能含冒号**，
  想写动作必须加引号）。

#### 判据

| 位置 | 条目 |
|---|---|
| `m2x_wbtest.mbt`（lib，**新**） | A125 出且只出一个 / A126 不写与 false 都不出 / A127 落位且不改几何 / A128 排最后 / A129 id 冲突不合成 / A130 无标题也在框内 / A135 覆盖层赢 / A136 语料点 (30,20) 给 confirm / A138 无覆盖层屏逐点不变 / **A141 窄 Dialog 钳位** |
| `cmd/api/m2x_wbtest.mbt`（**新**） | A131 点叉取 `on_close` / A132 点叉把对话框关掉 / A133 有叉没 `on_close` / A134 两种词法等价（裸词带冒号必 `E0`）/ A139 穿边界 / A140 覆盖区命中给对话框 |
| `check_api` 第 32 段 | 32a 进盒 / 32b 两侧分支 / 32c 契约含 E94 与三条限制 / 32d 05_dialog 9 盒且几何不变 / 32e 点叉关掉 / **32f 2145 点采样分歧 0** / 32g 叉只在 05_dialog / 32h 叉排最后 / 32i 点遮罩空白不关 / 32j id 冲突让开 / **32k `hit_test` 源码无比 depth** / 32l 语义域（`radius=-1`、`fit`/`tone`/`ink` 空）/ **32m canvas 真画了叉** / **32n `vis=false` 不画** |
| `check_paint` | P52 叉区域有锚色 `MUTED_INK` 像素（46 个）/ P53 对照组无墨（0）/ P54 点叉后原位换人 / P55 不越出右边界 |

P52–P55 与 M2-W 的 P48–P51 同法：**同一份声明只翻一个布尔**（`closable`），其余一字不改。

#### 三次踩坑

**一、变异首轮 9/10，MUT-8 MISS——补判据，不是改数字**

| 变异 | 首轮 | 真因 |
|---|---|---|
| MUT-8 删掉 canvas 的 `fillText("×")` | **MISS** | 32b 只审「分支与常量在不在」（删的是调用行，两者都还在）；`check_paint` 只画 Pillow；用例只测盒字段 |

补两条：**32m** 把 `drawBox` 拎出来喂一个记账用假 ctx（Proxy 记录所有调用），断言
`fillText("×")` 被调用且当时 `fillStyle = '#6b7280'`、`font` 含 `32px`；
**32n** 喂 `vis: false`，断言 **0 次** ctx 调用。补完复跑 MUT-8 → CAUGHT，**10/10**。

这条 MISS 比十条 CAUGHT 值钱：它证明变异检验真在找漏洞，而不是在给自己盖章。

**二、加一个盒撞红 7 条无关断言（E91 第 19 处反例，一次清零）**

盒数 96→97，`check_api` 的 18e/19e/20f/21e/22d/23g/24g 同时红。
它们没有一条在问「盒子总数」，它们在问「语料有没有被污染」。
修法不是把 96 改成 97（下次还要改，且改完就成了自证），而是在第 4 段循环里累加
来自 `layout_*.json` 的 `nativeBoxes`（**独立来源**），7 处 `=== 96` → `=== nativeBoxes`。
语义条件一个字不动。**E91 反例清单 19 处 → 0。**

**三、撞红与纠错 5 处（MoonBit 与语法的坑）**

1. `Array.find` 在 MoonBit **不存在** → 手写循环。
2. `for extra in [[], [...]]` 数组字面量推断失败 → 先声明 `let none : Array[(String,String)] = []`。
3. A135 一开始红：Stack 里 Dialog 自动高度 78 垂直居中到 `y=161`，与 `row1`（16..64）不重叠
   → 给 `height: 400` 撑满。**构造覆盖层用例时要确认它真的盖住了目标，否则在测空气。**
4. 动作语法是冒号不是括号：写成 `hide(d)` 导致 `handled=false`。
5. A132 数错了层：`count_of` 把回包**顶层**的 `"id":"d__close"`（谁被点了）也数进去 → 只数 boxes 段。

另外 28f 抓到一次跨字段越界：合成盒的 `radius` 我写了 `0`，而 28f 的语义是
「非 Image 盒不许带 radius」——**单看 Close 自己是合法的，只有跨字段判据会露头**。

#### 度量

覆盖率 merged **1281/1411 = 0.9079**（M2-W 1268/1400）；变更覆盖率 **c=1.0（16/16）**
（首测 `15/16`，唯一未覆盖是窄 Dialog 钳位，按 E92 补 A141 而不是删代码）；
审计 **BLIND 14→13**（`Dialog.closable` 转 VISION）、VISION 51→52、
SKIP 10 不变（`Dialog.on_close` 是交互路字段，审计永远判 SKIP，它的消费由 32e/A131 守）；
`moon test` **258** + `cmd/api` **81**；`check_api` **202 项 / 32 段**；
`check_paint` **55 项**；11 屏 **97 盒**；`gate.py` 8 道全绿；变异 **10/10**；
**H=0.3434 healthy**；台账 **98 条 / 93 闭**（本段新增 4 条，全部当段关闭）。

---

### M2-Y `Card.radius` + `Card.elevation`（API 1.27.0）

**目标**：把 `Card` 的两块外观参数接到链路上——圆角读声明值，浮起高度真的画出阴影。

**起点实测（第十一例，`.csiv/exp_m2y.cjs`）**：七种写法（不写 / `radius` 0·24·64 /
`elevation` 0·12·24）与不写**盒表逐字节相同**；`Card` 盒 `radius` 恒 `-1`、
`elevation` 无字段承接；两侧源码 `elevation`/`shadow` 各 **0 次**。

**顺手测出的一件计划外的事**：`corpus()` 的 11 屏里**一个 `Card` 都没有**。
于是两侧的 `case 'Card'` 从 M0 起**没有被任何一条像素判据画过**——
`check_paint` 画的是自建长图，`canvas_live.png` 画的是语料，两处都没有 Card。
这意味着：只接盒字段，这两个字段能通过全部门禁而**屏幕上一个像素都不变**。

#### 口径

| | `Card.radius` | `Card.elevation` |
| --- | --- | --- |
| 盒字段 | 复用 `radius`（零新增） | 新增 `elev`（第 29 个） |
| 哨兵 | `-1` = 没写（默认 12） | `-1` = 没写（无阴影） |
| `0` | 合法：直角 | 合法：显式贴平 |
| 理由 | 圆角是同一个纯绘制属性、用户拼写都是 `radius` | `elevation: 0` 是有意义的显式值，哨兵必须落在域外（E89） |

**为什么 `Close` 不加 `act` 而 `Card` 要加 `elev`**：`on_close` 已在节点上、
`dispatch` 手里就有 `nodes`（搬进盒是冗余传播）；`elevation` 要给**绘制层**读，
而绘制层看不到 `nodes`（不补字段就做不到）。同时把契约第 42 条「不加第 29 字段」
收窄成「不额外加一个 `act` 字段」——原句把一条关于冗余的结论写成了关于序号的禁令。

**绘表**（两端各自翻译「高度」，契约第 44 条）：

```
blur   = elev * 0.9  * S   ↔  Pillow 高斯半径 elev * 0.45 * S
offsetY= elev * 0.35 * S   ↔  矩形整体下移 round(elev * 0.35 * S)
alpha  = min(0.30, 0.06 + elev * 0.010)   （两侧同值）
圆角    = radius >= 0 ? radius : 12
```

三条限制：阴影**不参与命中**、**不参与布局**（不撑大盒、不新增盒）、
**不做**多层/内阴影/彩色阴影。

一条实现事实（MUT-7 逼出来的）：**阴影必须在盒之前铺**，否则被盒的不透明填充盖成「一层灰」。

#### 新判据 E95

两端机理不同（浏览器 `shadowBlur` vs 高斯模糊贴黑图），同一份 `elevation: 8` 的像素
**必然不同**。若照「两侧同表」写「逐像素相同」，这条判据从写下那天就红、永远修不好，
最后被放宽成「看着差不多」——等于没有判据但占住了位置。

E95：**只判存在性 / 单调性 / 边界性，禁止判等值**。仍然判等值的是纯几何那一半
（`radius` → `arcTo` 半径，33i）。E95 不是「跨端就放宽」，是「跨端**且机理不同**才换判法」。

#### 实现落点

| 文件 | 改动 |
| --- | --- |
| `layout.mbt` | `Box` 加 `elev`（第 29 字段，带哨兵理由的注释）；`radius_of` 扩到 `Image`+`Card`；新增 `elev_of`；emit 构造 + JSON 序列化 + 3 处复制点；`Close` 合成盒 `elev: -1` |
| `scroll.mbt` | 2 处复制点补 `elev` |
| `cmd/api/api.mbt` | `API_VERSION = "1.27.0"` |
| `assets/render/lumen_canvas.js` | `case 'Card'` 读 `radius`/`elev`，`elev>0` 时 `save`+shadow+`restore` |
| `tools/paint_layout.py` | `card_radius()`、`card_shadow()`（高斯模糊 + alpha 缩放 + `alpha_composite`），`paint_box` 里在 `draw_box` **之前**调用 |
| `schema/api-contract.json` | 1.27.0 / 盒 29 字段 / `dispatchRules` 42→44（E95 + 三条限制）/ 第 42 条措辞收窄 |
| `tools/check_api.mjs` | 28f 改三张白名单；第 33 段 33a–33j（10 条，含两条假 `ctx` 行为判据） |
| `tools/check_paint.py` | P56–P62（7 条） |
| `tools/check_tests.py` | 258→267、81→84 |

**语料零改动**（11 屏仍 97 盒）。规格卡原计划「`03_detail` 加 `elevation: 3`」实测
要么新增盒、要么改父链，两条都动既有盒 → 按 E86 撤下，真样本由自建屏给。

#### 用例

- lib `m2y_wbtest.mbt`：A142 `radius` 进盒 / A143 不写仍哨兵 / A144 `elev` 三态可分 /
  A145 非 Card 写 `elevation` 拒 `E1a` / A146 两字段都不改几何 /
  A147 `elev` 不参与布局 / A148 Card 与 Image 的 `radius` 互不干扰 /
  A149 非 Card 恒 `-1` / **A153 绕过闸门直喂 `Node` 也不吃 `elevation`**。
- `cmd/api/m2y_wbtest.mbt`：A150 三态穿过边界 / A151 `Card.radius` 穿出去 /
  A152 阴影不参与命中。

#### 变异 10 条：首轮 6 CAUGHT / 4 MISS

| # | 首轮 | 真因 | 处置 |
| --- | --- | --- | --- |
| MUT-3 | MISS | 语料没 Card + 闸门拦住非 Card → 用例全绿 | 补 **A153**（绕过闸门），同 A123 口径 |
| MUT-6 | MISS | P61 取样离边缘 18px，只剩「有没有阴影」 | 改到**贴身 6px**：比值 10.85 vs **1.18** |
| MUT-7 | MISS | **等价变异**：阴影画在盒前、盒把它盖掉，「溢进盒内」不可观测 | 换成「阴影画在盒之后」→ CAUGHT（盒内 255→203） |
| MUT-10 | MISS | P57 的积分同时被 blur 驱动，任一常数仍单调 | 补 **P62** 峰值：e24 52 / e4 17（常数时 31/31） |

MUT-5 还逼出一次判据改造：33g 原本只测 `elev=12`，改成**成对** `12/4` 判 `21.6/7.2`。

**修后 10/10 CAUGHT。**

#### 撞红与纠错 6 处

1. **盒复制点实为 5 处**（`layout.mbt` 3 + `scroll.mbt` 2），我只 grep 了前者，
   靠 `moon test` 的 `Record fields elev are undefined` 才发现。
2. **PowerShell 的 `-replace` 带 `` `r`n `` 对 LF 文件静默失效**——不报错、不提示、返回原文。
   改用 Python 幂等脚本（按 `\r?\n` 匹配）。
3. 幂等脚本又把 `layout.mbt` 插出连续两行 `elev: b.elev,`，手动收掉。
4. `check_api` 33 段 `yBox(extra, id)` 的 `id` 没给默认值 → `find(id === undefined)` 恒 false
   → 段开头 `TypeError`。
5. P62 峰值取样把**标题墨**算进去（e24 / e4 都是 223 = `INK` 的均值差）→ 只看盒外两条带。
6. P61 取样位置（见 MUT-6）。

#### 度量

`moon test` **267** + `cmd/api` **84**（默认包集 270）；`check_api` **214 项 / 33 段**；
`check_paint` **62 项**；11 屏 **97 盒**（29 字段）；`gate.py` 8 道全绿；变异 **10/10**；
覆盖率 merged **1286/1416 = 0.9082**（新增 5 行可测代码全被覆盖）；
变更覆盖率 **c=1.0**（6/6 measurable）；审计 **BLIND 13→11**（两字段同时转 VISION）、
VISION 52→54、SKIP 10 不变；**H=0.3445 healthy**；
台账 **103 条 / 98 闭**（本段新增 5 条，全部当段关闭）。

---

### M2-Z `Tabs.count` / `Tabs.active`：第 30/31 字段 + `E3` 跨字段（API 1.28.0）

**起点是第十二例，而且是语料零覆盖的一例。** `.csiv/exp_m2z.cjs` 八种写法
（不写 / `active` 0·2·5 / `count` 2·4·6 / `count:4+active:2`）盒表**逐字节相同**；
两侧源码里 `active`/`count` 各出现 **0 次**。更彻底的是：**11 屏 97 盒里
`kind == "Tabs"` 的 0 个**——`09_tabs` 那屏是 `Row` + 三个 `Ghost Button` 手搭的，
靠 `selected: true` + `on_tap: "select:...;show:...;hide:..."` 自己实现互斥。
`Tabs` 组件从来没被真实界面用过。

**顺带撞出一个真闸门缺口**（本段最重要的发现，不是新增功能配套）：

```
Tabs { count: 2, active: 5 }  →  rej = 0     ← 两个值各自在域内，逐字段校验全放过
```

旧闸门**只有逐字段一层，没有跨字段层**。

#### 字段

| 盒字段 | 来源 | 缺省 |
| --- | --- | --- |
| `tabs`（第 30） | `Tabs.count` | 非 Tabs / 没写 → `-1` |
| `tab`（第 31） | `Tabs.active` | 非 Tabs / 没写 `count` → `-1`；写了 `count` 没写 `active` → **`0`** |

哨兵 `-1` 不取 `0`：`count` 最小合法值 1、`active: 0` 是合法值（亮第一格），
用 `0` 会把「`count:1 active:0`」和「什么都没写」混成一件事（E89）。
缺省全部在布局核 `tabs_of`/`tab_of` 里定，绘制层不做兜底（E87）。

#### 绘制

```
L(i) = x + (w * i) / n     R(i) = x + (w * (i+1)) / n      ← 边界式（E97）
```

1. 基线恒画（`MUTED`、`2*S`、`y+h-2*S`）——不写 `count` 时只有这一条，
   与 1.27.0 **逐像素相同**（E86）；
2. `count-1` 条竖分隔（`MUTED`、宽 `S`、`y+8*S` → `y+h-4*S`），**格宽 `< 4*S` 抽掉**；
3. `tab` 那格底部主色条（整格宽 × `2*S`）**盖在基线上**。

抽稀实测：96 宽 × 16 格 = 6px 照画 15 条；× 32 格 = 3px **画 0 条**。

#### 错误码家族加了 `E3`（跨字段）

| 码 | 层级 | 触发 | 处置 |
| --- | --- | --- | --- |
| `E1a` | 单字段·类型 | 类型不符 | 整行拒 |
| `E1b` | 单字段·值域 | 超 `lo..hi` | 整行拒 |
| `E1c` | 单字段·枚举 | 不在枚举表 | 整行拒 |
| `E2` | 结构 | parent 缺 / 环 | 整行拒 |
| **`E3`（新）** | **跨字段** | `active >= count`；有 `active` 无 `count` | 整行拒、计入 fatal |

**只在两值都过单字段校验时判**（`check_value` 返 `None` 才记录），
否则 `count: 99, active: 5` 会同时报 `E1b` + `E3`，噪声。

`Tabs.active` 的 `hi` 同时从 32 收到 **31**——合法值必须 `active < count`
而 `count <= 32`，`active: 32` **永远取不到**。

#### 两端实测逐项相同

| 形态 | 指示条 x / 宽 | 分隔线条数 |
| --- | --- | --- |
| 不写 | 无 | 0 |
| `count:4 active:0` | 0 / 180 | 3 |
| `count:4 active:3` | 540 / 180 | 3 |
| `count:1` | 0 / 720（整条） | 0 |
| `count:4`（不写 active） | 0 / 180 | 3 |
| `count:2 active:1` | 360 / 360 | 1 |

8 个 `count`（2/3/4/6/7/12/16/32）最后一格右边界**全部 `== 720`**，累计不符 0。

#### 变异 13/13 CAUGHT

| 变异 | 应该红的判据 | 实测 |
| --- | --- | --- |
| MUT-1 `tab` 恒 -1 | A158 / P64 | CAUGHT |
| MUT-2 `tabs` 恒 -1 | A155 / 34a | CAUGHT |
| MUT-3 不画基线 | P63 | CAUGHT |
| MUT-4 **两端改累加式** | 34k 位置 + P69 | 首轮 **MISS** → 补判据后 CAUGHT |
| MUT-5 抽稀阈值 `2*S` | 34h / P68 | CAUGHT |
| MUT-6 指示条不盖基线 | P67 | CAUGHT |
| MUT-7 `E3` 判 `>` 而非 `>=` | A159 | CAUGHT |
| MUT-8 删「有 active 无 count」规则 | A160 | CAUGHT |
| MUT-9 分隔线宽 `2*S` | P65 | CAUGHT |
| MUT-10 指示条不取格宽取固定 | 34d / P66 | CAUGHT |
| MUT-11 `hi` 回 32 | 34f | CAUGHT |
| MUT-12 `Tabs` 无 count 也设 `tab=0` | A161 | CAUGHT |
| MUT-13 **Pillow 侧累加式** | P69 | CAUGHT |

MUT-4 首轮 MISS 的两个叠加原因值得记：①变异只改分隔线，而 34e 判的是指示条；
②34b 只数线条数量——`720/n` 整除时累加式的位置**完全正确**。
修法：MUT-4 连指示条一起换，并新增 **34k**（`count ∈ {3,6,7,12}` 逐条比分隔线最左列
与 `x + trunc(w*i/n)`）与 **P69** 同款位置判，另加 MUT-13 守 Pillow 侧。

#### 撞红与纠错 7 处

1. **变异脚本 5 条静默不匹配**：`read()` 用 `newline=''` 保留 CRLF，多行锚点写的是 `\n`
   → MUT-1..5 白跑一轮，`skip` 不计入汇总、退出码仍 0（看起来跑过了）。
   修：read 归一 LF / write 恢复原行尾，汇总分 CAUGHT/MISS/其它。
2. **34d 期望 90、实测 180**：`drawKind` 收到的 `w` 已是像素，期望值按逻辑宽度算。
3. **MUT-4 首轮 MISS**（见上）。
4. **审计把 `Tabs.active` 判 REJECT**：基线 `Tabs { id: "k" }` 无 `count`，
   `active` 变体被新 `E3` 拒；补 `count: 3` 仍红（`twoInts` 给 3/32，`32 >= 3`），
   补到 `count: 32` 才 VISION——顺带逼出 `hi = 32` 取不到这个既有缺陷。
5. `K()` helper 用法错写成 `` `Tabs ${K('k')}, count: 3` ``（`count` 跑到字段表外）。
6. `_build` 被 `cov_m2v.py` 的 `moon clean` 删掉，`check_api` `ENOENT`，重建后重跑。
7. **验收页 ⑦ 只画 0 条线**（应为 15 条）：`Column { width: 96, padding: 20 }`
   → 内容宽只有 56，`56/16 = 3.5px` 也被抽稀。修：`tabsScreen` 的 `width`
   改成**内容宽**，外层 `+40` 补回 padding。

#### 度量

`moon test` **281**（`cmd/api` **87**）；`check_api` **224 项 / 34 段**；
`check_paint` **69 项**（P63–P69）；`gate.py` 8 道全绿；变异 **13/13**；
覆盖率 merged **1305/1434 = 0.9100**（首次破 0.91，新增 19 行全被覆盖）；
变更覆盖率 **c=1.0**（19/19 measurable）；审计 **BLIND 11→9**、VISION 54→56、
SKIP 10、REJECT 0；**H=0.3469 healthy**；台账 **110 条 / 105 闭**（本段 7 条全当段关闭）。

#### 欠账

`Tabs` 是叶子、**无 `labels` 字段**，本段只做「等分 + 分隔 + 指示条」，
**槽位里没有文字**。加 `labels: KStr` + 把 `09_tabs` 从 `Row`+3`Button` 改写成真 `Tabs`
一起排 **M2-AA**。`on_change: KBind` 仍未接（点击切格属事件侧）。
`count` 上界 32 是拍的（同 `elev` 的 24）。

### M2-AA `Tabs` 从叶子变容器：段 = 真子节点（API 1.29.0）

#### 起点实测（`exp_maa.cjs`，1.28.0）：第十三例，第一次落在结构层

`Tabs` 挂 2 个子：`check` `rej=0`、`render` `rej=0`，**盒表里两个子盒根本不存在**（只有 `root`+`bar`）。
同样的 2 子挂 `Row` 下是四盒（`t1@12,12 120x44`、`t2@132,12 120x44`）。
`Tabs` 单盒几何在不写 / `count:3` / `count:3,active:1` 三种写法下都是 `336×40`；
点 `(280,30)` `hit=false`；写 `on_change` 不执行。
11 屏语料 97 盒里 `kind=Tabs` **0 个**（`09_tabs` 是 `Row`+3`Ghost Button` 手搭的）。

**与前十十二例的区别**：那些是「字段被收下、搬不过盒表」，这一例是**节点被收下、连盒都不生成**。
字段缺失时盒表还在、能数出差别；节点被丢掉时每一步都在报成功——`rej=0`、`rej=0`、盒表看着也正常。

#### 推演：为什么只能是容器

段要有文字 → 文字要位置 → `Box.label` 只装一段一个位置 → N 段文字=N 个盒 →
盒表与节点一一对应 → N 个盒=N 个节点 → 节点只能是 `Tabs` 的子 → **`Tabs` 必须是容器**。

两条捷径否掉：①段名拼一条塞 `label`、绘制层按 `\|` 切（两侧各写一遍切分，违反 E87，位置靠猜字宽）；
②给 `Tabs` 派生无节点的合成盒（盒数 ≠ 节点数，E 系列判据集体失效）。

#### 契约（1.28.0 → 1.29.0）

| 项 | 1.29.0 |
| :--- | :--- |
| `containers` | 加 `Tabs`（7 个） |
| `Tabs.count` | 可选；**有子时**写了必须等于子数（不等 → `E3`）；**无子时保留旧语义**（画 N 个空槽）→ 1.28.0 像素零回归 |
| `Tabs.active` | 收窄为**初值**：布局核派生第 active 段 `sel=true`，`state=selected` 可覆盖 |
| `Box.tabs` | 段数（子数优先，无子回落 `count`） |
| `Box.tab` | active 解析值 |
| 盒字段 | **31，一个都没加**（E86 的正面应用，35i 钉住） |

#### 布局口径

- 段位**边界式等分**：`L(i) = cx + trunc(cw*i/n)`、`R(i) = cx + trunc(cw*(i+1)/n)`。
  内宽 336：3 段 `L=12/124/236/348` 宽 112；5 段 `L=12/79/146/213/280/348` 宽 `67,67,67,67,68`。
- 父高**恒 40**（`sizeof` 的 h 分支最前面直接返回）：容器化不等于「高度交给子」，
  否则子高从 40 推、40 从子高推，循环依赖。
- 段高 **36 = 40 − 4**：底部 4px 给父盒基线 2px + 指示条 2px。不留这 4px，指示条会被段底色盖掉。
- 选中初值 `tab_sel_of`：我在父 kids 里的索引 == 父的 `tab`。
- `mark_selected` 的 `touched`：只有本组被 state 碰过才用 `hit`，否则保留初值（零回归可证明）。

#### 绘制：拆两层，并且只有一个入口

- canvas：`case 'Tabs'` 只留白底 + 底部 2px 基线；新增 `overlayTabs(ctx, boxes)` 画后置层
  （段位置**只认子盒**，不重算等分，E87；`k.w * S < 4 * S` 抽稀；带 `clip` 时包一层 `ctx.clip`）；
  新增 **`paintAll(ctx, boxes)`** 作宿主唯一入口（`CLIP_INDEX` 建表 → 逐盒 `drawBox` → `overlayTabs` → 清表），
  避免「某处漏调 overlayTabs」。导出 6 个：`mount / drawBox / paintAll / overlayTabs / bench / maskSplit`。
- Pillow：`k == "Tabs"` 只留白底 + 基线；`_tabs_marks` + `paint_tabs_overlay`（带 clip 走透明层 + crop + paste）；
  `render()` 末尾对全量盒逐个 overlay 一次。
- `drawSel(ctx, b, underTabs)`：段被指示条标出，就不再画底部那条 4px 选中条。
- 语料：`09_tabs` 改写真 `Tabs { active: 0 }` + 3 个 `Button { parent_id: "tabs", variant: Ghost }`，
  **删掉 `tab_a` 的 `selected: true`**（改由 `active` 派生，单一真源）。

#### 新判据

- **E98**：容器化的组件，段必须是真子节点（不许拼串、不许合成盒）。
- **E99**：声明里的「第几个」只是初值，`sel` 由布局核派生，`state` 只覆盖被触碰的组。

#### 判据与几何（实测）

- `check_api` 第 35 段 35a–35m（13 条）：挂 3 子盒表有 3 段 / 336÷5 边界式（`12,79,146,213,280`，宽 `67,67,67,67,68`）/
  父高恒 40、段高 36 / active 派生 sel（0→s0、2→s2、缺省→s0）/ touched（本组听 state、别处保留初值）/
  `count`≠子数 `E3` / `active`≥子数 `E3` / 无子旧语义（`tabs=4 tab=1` 无段盒）/ Box 仍 31 字段 /
  `tabs`=子数、`tab`=active / canvas 指示条压在 sel 段（`x=248 w=224` 只一笔）/ 分隔线贴段边界 `[248,472]` /
  段宽抽稀（96 宽：8 段 7 条、32 段 0 条）。
- `check_paint` P70–P76（76 项）：段=真盒且边界式等分 `[112,112,112]`、`x=[12,124,236]` / 段高 36 /
  分隔线贴段边界 / 首帧指示条在第一段**不靠 state**（`24,247`）/ 点 `tab_b` 后搬到第二段（`248,471`）/
  指示条没被段底色盖掉（主色 896 ≥ 336）/ 三段文字都到像素。

#### 变异 13/13 CAUGHT

`tabs_of` 不认子 / `tab_sel_of` 恒 false / 不判索引 / 段高占满父高 / 等分改累加式 / 去掉 `sizeof` 的 `Tabs→40` /
`E3` 不判 `count`≠子数 / `E3` 不判 `active`≥子数 / `mark_selected` 硬覆盖初值 /
canvas 指示条永远画第一段 / canvas 指示条铺满父盒 / Pillow 只画第一条分隔线 / Pillow 指示条永远第一段。

其中 **MUT-10/11 首轮双双 MISS**（`check_paint` 只渲 Pillow，canvas 侧一条像素判据都没有）→
补 35k/35l/35m 三条**调用记账**判据后转 CAUGHT，但**记账不是像素**，记 **D79（open）**。

#### 撞红与纠错 8 处

1. **D77**：M2-Z 的 `E3` 第一条「有 `active` 无 `count` → 拒」拿跨行事实做单行判定，
   `09_tabs` 一改真 `Tabs` 就把逐行闸门打成 **101/102**。撤掉该条，`active` 只跟有效槽位数比；
   A159 改写成「不拒（1.29.0 撤销，D77）」并钉住 `tabs==-1 && tab==-1`。
2. **D78**：起点缺陷本体（`Tabs` 收子不下盒表），修法即本段主体。
3. `band_ink` 判据自己错：按「暗像素 `sum<330`」数三段文字全数出 0——Ghost 段 label 是
   `PRIMARY(37,99,235)`（`sum=371`）、活跃段是 `SEL(79,70,229)`（`sum=378`）。改判 `p[2]-p[0] > 80`。
4. **D79**：见上，MUT-10/11 MISS。
5. `build_viewer` 双后端不一致（`09_tabs` 报 5 个字段）：根因是 `moon test rc=2` 时 js 产物未重建。
6. 34g 扩成五态（越界拒 / 无 `count` 不拒 / 合法 / `count`≠子数拒 / `active`≥子数拒）。
7. 15d 断言改真源：`state` 不再带 `selected`，但 `boxes.filter(b => b.sel)` 仍必须 `tab_a`——
   证明 `sel` 来自 `Tabs.active` 而不是 state。
8. 覆盖率反查 `c=57/58`：唯一没走到的行是 `check.mbt` 里 `active >= kids` 的 `diags.push`——
   判据写了、测试没走。按 E92 补 **A174**（`rejected==1`、`diags[0].code=="E3"`、`nodes.length()==4`），
   补完 `c=58/58`、`moon test` 290 → **291**。

#### 度量

`moon test` **291**（`cmd/api` **87**）；`check_api` **238 项 / 35 段**；
`check_paint` **76 项**（P70–P76 七项）；`gate.py` 8 道全绿；变异 **13/13**；
覆盖率 merged **1351/1481 = 0.9122**；变更覆盖率 **c=1.0**（58/58）；
**H=0.3478 healthy**（`e=0.0104` 仍被 D76 污染，涨的 0.0009 全来自 `τ` 0.2848→0.2529）；
台账 **115 条 / 107 闭 / 8 开**（本段 4 条：D77/D78 已关，D79/D80 留开）。

#### 欠账

- **D79**：canvas 的 `overlayTabs` 只有调用记账、没有像素判据。
- **D80**：窄段（< ~24px）无降级策略——96 宽 32 段时分隔线抽稀到 0，但段自身的 Ghost 描边糊成一片、
  `label` 溢出。阈值 / 降级形态 / 两端一致性三件事都还没定，单开一段做。
- **`on_change` 仍未接**：切段靠每段 `on_tap: "select:…;show:…;hide:…"` 手写三动作。
- **`E1d`（非容器不许挂子）未落地**：`Button` 仍可挂子且闸门不拦（D32，已拍板不动）。
- **`count` 上界 32 仍是拍的**；**`Tabs` 在 `ScrollView` 里滚出视口的裁剪无样本**。

---

### M2-AB `Tabs` 的段点得动 + `E1d` 非容器不许挂子（API 1.30.0）

M2-AA 把段从「不存在的盒」变成「真盒」，但**画出来 ≠ 点得动**。本段做完行为那一半，
外加一条**会拒掉旧写法**的结构规则。

#### 起点：七组实测（`.csiv/exp_mab.cjs`，1.29.0）

先纠一处口径错：`lumen_dispatch` 是 **4 参** `(source, state, x, y)`，M2-AA 的 `exp_maa.cjs`
写成了 5 参，所以上一段「点 `(280,30)` → `hit=false`」那格不可信（M2-AA 的「`Tabs` 不下盒表」
结论不受影响，由盒表直接证明）。重测：

| 测什么 | 1.29.0 实测 |
| :--- | :--- |
| 真 `Tabs` + 3 段，点第 2 段 | `hit=true id=t1 kind=Button handler="" handled=false` —— **点段什么也不发生** |
| 点段底部 `(180,46)` | 仍命中段（段高 36 覆盖到 y=48） |
| 点父盒底部 4px `(180,50)` | `hit=true id=bar kind=Tabs handled=false` —— 父盒无点击语义 |
| 段上写 `on_tap:"select:t1"` | `handled=true state="selected=t1"` —— 能切，但**每段要手抄自己的 id** |
| `Tabs{on_change:"hide:t2"}` + 段无 `on_tap` | `handled=false`、盒数仍 5 —— **`on_change` 完全不执行** |
| 对照 `Checkbox{on_change:"disable:go"}` | `handled=true state="checked=cb;disabled=go"` —— M2-M 那层是好的 |

`E1d` 影响面：`Button`/`Text`/`ListTile`/`Slider` 挂子全部 `rej=0`、**零诊断**、子不进盒表；
两级 `Button→Text→Text` 是 `rej=0 deferred=0 mounted=4` 而盒表只有 2 盒——**「挂上了」有两个意思**。
11 屏语料父子对全部合法（非容器作父 0 处）→ `E1d` 不破现有语料。

#### 决断

1. **段点击 = 控件本体育义**：判据是「命中盒的父是 `Tabs`」，不是「段上写了动作」。
   与 M2-L 对 `Checkbox` 同构（让宿主抄自己的 id，抄错静默不生效）。
   **不新增 `tabto:` 动词**——`select:<段 id>` 已能表达，第二个入口必然分叉（M2-I 收口过）。
2. **`Tabs.on_change` 在切段之后执行**，看得到变化后的世界；来源规则**「开关读自己、段读父」**
   （段是数据、不带声明，同 E98）。
3. **`E1d`**：父**存在**但非容器 → 整行拒 + 报行号；父**不存在** → 仍 `E2` 软失败（软硬不许合并）。
   **一趟就够**，不需要迭代到不动点（D83）。
4. **顺序写死一处**：`blocker` → 本体育义 → `on_change` → `find_handler`/`on_tap`；
   `on_change` 失败**不回滚**本体（A178）。
5. **D32 收口**：`Button` 可挂子这条实测真相是「挂了等于没挂」，由 `E1d` 关掉，台账同步关闭。

#### 契约 1.29.0 → 1.30.0

新增错误码 `E1d`（与 `E1a/E1b/E1c/E3` 同级）；段点击自选中；`Tabs.on_change` 接线；
`dispatchRules` 47 → **49**；**盒字段仍 31**（E86，36j/35i 双钉）；`dispatchShape` 不变
（`handler` 仍是段 id）。这是**唯一会让人升级后编译报错**的版本。

#### 用例 A175–A184（十条）

| 用例 | 钉什么 | 起点 |
| :--- | :--- | :--- |
| A175 | 点段自动选中（本体育义） | 红（`handled=false`） |
| A176 | `Tabs.on_change` 在切段后执行（盒 5→4） | 红 |
| A177 | 段的 `on_tap` 与切段并存 | 红（只跑了 `on_tap`） |
| A178 | `on_change` 失败不回滚切段 | 红 |
| A179 | `disabled` 的段点了不切 | **绿**（负向守卫，起点就该绿） |
| A180 | `E1d`：`Button` 挂 `Text` → `rejected=1`/`line=3`/`nodes=2`/`mounted=2` | 红（`0 != 1`） |
| A181 | 7 容器各挂一子零拒 + 父不存在仍 `E2` | **绿**（防过度） |
| A182 | `E1d` 连带：`Button→Text→Text` 两行都拒 | 红（`0 != 2`） |
| A183 | 顺序可分辨：`on_change:"select:t2"` 点 s1 → 亮 s2 | 绿（回归锁，AB-5 一来就红） |
| A184 | `Tabs` 下挂 `Checkbox`：翻转与切段**两义并存** | 绿（把无判据的语义定下来） |

#### 变异 15 条：**15/15 CAUGHT**

`AB-1`…`AB-15`（见 `.csiv/mut_ab.py`）。首轮 3 条 SURVIVED / RED-OTHER，**全是真问题**：

- **AB-5** 的初版改法是等价变异（`st` 与 `st_after_toggle` 在「点段不是 toggle」时相同）→ 改成刻画反序语义；
- **AB-9** 的初版把 `E1d` 收窄到 `Text`，恰好覆盖所有用例 → 换成 `Button`；
- **AB-14**（去掉 `!toggled`）暴露**两处不可达守卫**，删掉后补 A184 把「`Tabs` 下挂 `Checkbox`」定下来。

#### 度量

`moon test` **301**（`cmd/api` **87**）；`check_api` **248 项 / 36 段**；`check_paint` 76 项红 0
（本段未改绘制，一条没加——理由见规格卡 §8.9：`check_paint` 只跑 Pillow 单盒，没有「点击前后」的链）；
`gate.py` 8 道全绿；变异 **15/15**；覆盖率 merged **1370/1500 = 0.9133**；变更覆盖率 **c=1.0（24/24）**；
**H=0.3485 healthy**（`e=0.0099` 仍被 D76 污染，涨的 0.0007 全来自 `τ` 0.2529→0.2438）；
台账 **120 条 / 111 闭 / 9 开**。

#### 欠账

- **D79**：canvas 侧仍只有调用记账、没有像素判据。
- **D80**：窄段（< ~24px）无降级策略。
- **D81**：`lumen_check` 调用面不回 `nodes`，「拒完树里剩几个」JS 侧不可观测（加字段要升版）。
- **D85**：`Tabs.on_change` 在 11 屏语料 **0 使用**——面板显隐必须按段分支，静态动作串无条件语义。
- **`count` 上界 32 仍是拍的**；`Tabs` 在 `ScrollView` 里的裁剪无样本；段的 `label` 不截断。

---

### M2-AC `Tabs` 窄段的可见降级（API 1.31.0）

M2-AB 让段点得动，M2-AC 让段**在窄栏里不糊**。本段没有 API 面变化
（字段 31 / 规则 49 / 无新错误码），只有绘制层的三条降级规则。

#### 起点：把 D80 的归因证伪（D86）

D80 原话把「分隔线抽稀」和「label 溢出」写在一句里。`.csiv/exp_mac.py` 八档实测把两件事拆开：

| 屏 | 段宽 | 分隔线 | 段内非白占比 | 蓝跨度/段宽 |
| :--- | ---: | ---: | :--- | :--- |
| 96 / 3 | 32 | 2 | 0.20~0.38 | 64/32 |
| 96 / 8 | 12 | 7 | 0.34~0.63 | 24/12 |
| 96 / 16 | 6 | 15 | 0.43~0.93 | 12/6 |
| 96 / 32 | 3 | **0** | **0.65~0.99** | 6/3 |
| 360 / 3 | 120 | 2 | 0.08~0.21 | 240/120 |
| 360 / 8 | 45 | 7 | 0.15~0.32 | 90/45 |
| 360 / 16 | 22~23 | 15 | 0.25~0.46 | 44/22 |
| 360 / 32 | 11~12 | 31 | 0.35~0.66 | 22/11 |

- **蓝跨度恒为段宽的 2 倍**，八档无一例外：label 居中绘制且不裁，两端各溢出一半字宽。
- **非白占比单调升到 0.99**：3px 格里没有一个干净像素 = 视觉上的糊片。
- **分隔线抽稀（`<4px` 跳过）本来就对**：96/32 的 0 条不是病灶。

⇒ 病灶是 **label 溢出 + 描边过粗**。按这个归因做，不按 D80 的原话做。

#### 三条降级规则（只作用于「父是 `Tabs` 的 `Button`」）

| 规则 | 阈值 | 为什么 |
| :--- | :--- | :--- |
| **画字** | `textW <= 段宽 - 8` | 8 = 两侧各 4px 呼吸位；`textW` 由**字宽表**给（全角 14 / 半角 8），**不用**各端字体度量（D88） |
| **画圆角描边** | `段宽 >= 8` | 圆角 8 的描边在更窄格里左右压在一起 = 整格染主色 |
| **画选中环** | `段宽 >= 12` | 3px 环 × 2 > 段宽；选中仍由父盒底部指示条表达（E99 的真源） |

**不截断、不缩放、不加省略号**：截断画半个字（比溢出更像乱码）、缩放造第 N 种字号（E87 破裂）、
省略号需要「保留哪几个字」的规则而那条规则没有判据。**只有两种形态：画整条 / 一个字都不画。**

#### 判定表跨端逐组一致（P82）

两侧各一份 `tabs_fit` / `tabsFit`，`check_paint` 对同一组 `(w, textW)` **15 组**逐组比对，
**并另比 8 个真实 label 的 `textW` 两侧是否相等**。它不判像素，但精确判「两份判定表有没有分叉」
——MAC-6/7/9 三条变异**只有它抓得住**（阈值差 4px 时画面完全一样）。

`FIT_CASES` 里 `(12,6)`、`(20,14)`、`(32,14)` 三组是专为「余量卡在 4~8 之间」准备的：
第一版 12 组时 MAC-7（`w-4`）是绿的。

**D88 之后加了「输入」那一半**：只比函数的话，两侧各自用字体度量（`textlength` / `measureText`）
会让同一个 32px 段一侧画字、另一侧不画，而「判定 15 组全等」对此完全无感。
现在读数一行同时报两段：`判定 15/15 · 字宽 8/8`。

#### 判据 P77–P83（7 项，`check_paint` 76 → 83）

| 判据 | 判什么 | 起点 |
| :--- | :--- | :--- |
| P77 | 360/3（120px）仍画字 | 绿（存在性守卫） |
| P78 | 96/16（6px）中部蓝 = 0 | 红 `[92,92,94,94]` |
| P79 | 360/3 字形跨度 ≤ 段宽-6 | 绿 |
| P80 | 96/8（12px）=0 与 360/8（45px）>0 | 红 `703` |
| P81 | 96/32 无主色且选中段无 SEL；96/16 也无主色 | 红 `[204,276,276,283]` |
| P82 | 判定表 15 组 + 字宽 8 组跨端一致 | 红（编译红：两侧都没这函数） |
| P83 | `09_tabs` 零回归 | 绿（负向守卫） |

#### 变异 12 条：**11/12 CAUGHT**

唯一 SURVIVED 是 **MAC-8**（canvas `edge` 恒 `true`）——canvas 侧没有任何像素判据，
与 D79 同一缺口，合并记 **D87**。

| 变异 | 改什么 | 结果 |
| :--- | :--- | :--- |
| MAC-1 | Pillow `tabs_fit` 恒 `True` | CAUGHT（P78/P80/P81） |
| MAC-2 | Pillow `tabs_fit` 恒 `False` | CAUGHT（P77/P80 + **M2-AA 的 P76**） |
| MAC-3 | Pillow `_edge` 恒 `True` | CAUGHT（P81 主色 220） |
| MAC-4 | Pillow `_put` 绕过 `_fits` | CAUGHT（P78/P80/P81） |
| MAC-5 | Pillow 选中环不降级 | CAUGHT（P81 非白 0.16） |
| MAC-6 | canvas `tabsFit` 恒 `true` | CAUGHT（P82 6/15） |
| MAC-7 | canvas 阈值 `w-4` | CAUGHT（P82 12/15） |
| MAC-8 | canvas `edge` 恒 `true` | **SURVIVED → D87** |
| MAC-9 | Pillow `TAB_PAD 8→16` | CAUGHT（P82 13/15） |
| MAC-10 | Pillow `TAB_EDGE_MIN 8→4` | CAUGHT（P81，补 6px 档后） |
| MAC-11 | canvas 半角系数 `0.55→0.72` | CAUGHT（P82 判定 15/15 · **字宽 4/8**） |
| MAC-12 | Pillow 半角按全角算 | CAUGHT（同上） |

MAC-11/12 是 D88 的回归锁：**判定函数不动、只让输入两侧不等**。

三次「判据不够」的自我纠错：

- **MAC-5 无人抓** → P81 补「96/32 选中段无 SEL」；
- **MAC-10 首轮 SURVIVED**（`TAB_EDGE_MIN 8→4`）→ P81 只看了 3px 档，补 6px 档；
  判据只覆盖一个档位 = 只钉住阈值的一半；
- **MAC-7 首轮绿** → `FIT_CASES` 缺边界组，12 → 15 组。

#### 度量

`moon test` **301**（本段 **0 条新用例**——没有 API 面变化，先红全在像素侧）；
`check_api` **248 项 / 36 段**（不加段）；`check_paint` **83 项红 0**；`gate.py` 8 道全绿；
变异 **11/12**；覆盖率**不适用**（MoonBit 生产代码 0 行变更，`c=1.0` 是承继值，不冒充新证据）；
**H=0.3484 healthy**（`τ=0.5622`，56 样本；`e=0.0096`）；台账 **123 条 / 113 闭 / 10 开**。

#### 欠账

- **D87**（新）：canvas 侧窄段降级无像素判据（MAC-8 实证）。已由 D88 部分缓解
  （输入那一半被 P82 锁住），**像素那一半仍缺**——下一段做 canvas 像素判据链。
- **D79**：canvas `overlayTabs` 仍只有调用记账。
- **D81**：`lumen_check` 不回 `nodes`。
- **D85**：`Tabs.on_change` 语料 0 使用。
- **窄段触摸热区**（3px 段点不中）未做：命中是几何，动它要改布局核。
- `count` 上界 32 仍是拍的；`Tabs` 在 `ScrollView` 里滚出视口的裁剪仍无样本。

### M2-AD canvas 侧的真像素判据链（API 不升版，仍 1.31.0）

M2-AC 收口时留下一条账（D87）：`check_paint` 的 83 条判据**全部**跑在
`paint_layout.py` 产出的 PNG 上，`lumen_canvas.js` 从未被栅格化过。
它的后果用一次变异就量出来了——MAC-8（canvas `edge` 恒 `true`）在 12 条里**唯一 SURVIVED**。

本段不开新 API、不动库（字段 31 / 规则 49 / 无新错误码 / `API_VERSION` 仍 `1.31.0`），
只做一件事：**让浏览器真正画出来的像素变成可判的量**。同 M2-D 先例：只加判据，不改被观察对象。

#### 为什么截图不行

三条看起来更省事的路，逐条否掉：

| 路 | 否决理由 |
| :--- | :--- |
| 截 `<canvas>` 成 PNG 再读 | DPR、字体 hinting、写盘时序三重不确定；而且会造出「截图对但屏幕错」这种无法判的中间态 |
| `live.html` 整页截图后按盒表裁 | 11 屏全景里目标盒被缩放/滚动遮挡，边界像素不可信 |
| 只判判定表（M2-AC 的路） | MAC-8 已实证盲区：判定对了不等于照判定画 |

改用**页内 `getImageData`**：读的就是绘制缓冲本身，坐标就是绘制坐标，没有中间环节。

起点实验 `.csiv/exp_mad.py` 三次迭代才跑通，三个坑都值得记：

1. `mount(screens, gridId, statsId)` 的第三参必须是**已存在的元素 id**——传 `'none'` 时
   `getElementById` 返回 null，抛错并中断后续脚本，`#px` 就永远停在 `PENDING`。
2. `lumen_canvas.js` 顶部 `const S = 2`，`canvas.width = 逻辑宽 × 2`。首版直接把逻辑坐标
   当像素取，八档读数全错。取像素必须 `sc = cv.width / maxX`。
3. SEL 判色要按真实常量 `#4f46e5` = (79,70,229) ±40。首版用粗略区间把主色蓝也判成 SEL。

另外两件事被证实可用：`file://` 下 `getImageData` **不 taint**（页面只画矢量）；
`--headless=new --dump-dom --virtual-time-budget=20000` 能拿到脚本执行后的 DOM。

#### 八档 + 真语料读数（1.31.0）

| 屏 | 段宽 | 中部蓝 | 字形区蓝 | 主色 | 选中色 | 非白 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 360 / 3 | 120 | 345/401/394 | 345/401/394 | 358/844/845 | 2957/40/47 | 0.21/0.08/0.08 |
| 360 / 8 | 45 | 291/325/317 | 345/401/394 | 358/544/545 | 1457/40/49 | 0.32/0.16/0.16 |
| 360 / 16 | 22~23 | 0 | 0 | 114/185/181 | 979/15/15 | 0.36/0.12/0.13 |
| 360 / 32 | 11 | 0 | 0 | 194/141/141 | 6/4/4 | 0.17/0.20/0.20 |
| 96 / 3 | 32 | 194/229/211 | 345/401/394 | 358/492/493 | 1197/40/47 | 0.39/0.21/0.21 |
| 96 / 8 | 12 | 0 | 0 | 58/137/137 | 770/7/7 | 0.51/0.19/0.19 |
| 96 / 16 | 6 | 0 | 0 | 0 | 0 | 0/0.13/0.13 |
| 96 / 32 | 3 | 0 | 0 | 0 | 0 | 0 |
| 09_tabs | 112 | 514/643/769 | — | 414/961/1090 | 2850/103/135 | 0.23/0.11/0.12 |

读这张表的四个要点：

- **字**：`360/16`（22px）已经没有字了（`textW 28 > 22-8`），`360/32`（11px）也没有；
  `96/3`（32px）有——判定由内容宽度驱动，与屏宽无关，八档一致（E102 子规则 1）。
- **描边**：`360/32`（11px ≥ 8）**仍画**，`96/32`（3px < 8）**不画**。这不是矛盾，
  是阈值 8 的两侧——P88 的价值恰在于它要求这两档在两侧**同时**这样，而不是只对一侧。
- **环**：`96/16`（6px < 12）与 `96/32`（3px）都无环；`96/8`（12px ≥ 12）有环（770）。
- **非白**：`96/32` 的三个段全 0——3px 格里一个非白像素都没有，只剩父盒的指示条。

#### 判据 P84–P89（6 项，`check_paint` 83 → 89）

| 判据 | 判什么 | 起点 |
| :--- | :--- | :--- |
| P84 | 360/3 三段中部蓝 ≥ 10（宽段必须画字） | 红（`canvas_px` 不存在） |
| P85 | 96/16 每段字形区蓝 = 0（窄段不带字） | 红（同上） |
| P86 | 96/32 主色 < 20 且非白 < 0.5；**反向** 96/8 未选中段主色 ≥ 20 | 红（同上） |
| P87 | 96/32、96/16 选中段选中色 < 30；**反向** 96/8 选中色 ≥ 30 | 红（同上） |
| P88 | **八档 × {字, 标} 与 Pillow 逐档同构** | 红（同上） |
| P89 | 09_tabs 三段中部蓝 > 20 且含选中环（零回归） | 红（同上） |

六条**起点全红**，红在「`tools/canvas_px.py` 不存在」。这与 M2-AC 的 P82「编译红」同类：
本段修的是**判据缺位**而非行为缺陷——行为在 M2-AC 已对，所以不可能有「行为红」。
规格卡 §4 已预先声明这一点，不把观测红冒充成行为红。

真正证明判据有效的是变异，不是起点颜色。

#### 采集工具的契约

`tools/canvas_px.py` 返回 `{ok, screens, why}`，**任何一步失败都显式 `ok=false` 并点名**：

| 失败 | why |
| :--- | :--- |
| 找不到 chrome | `chrome-missing：找不到 Chrome/Chromium` |
| 脚本抛错 / `mount` 第三参错 | `探针页没跑完（#px 仍是 PENDING）` |
| chrome 崩 / 不认 `--headless=new` | `dump-dom 里没有 #px（chrome rc=…）` |
| 统计串解析不了 | `统计 JSON 解析失败：…` |
| 九屏少了几块 | `缺屏：…` |

判据把它读成「不可测」退 3——不许读成通过，也不许读成「像素有问题」（那是把工具故障记成产品缺陷）。
现在这条「不可测」与「真错」在**机器读的层面**还分不开，记 **D89**。

#### 变异 14 条：**14/14 CAUGHT**

原 12 条全保留（证明新判据没有把旧的抓法挤掉），另加两条**打观测工具本身**。

| 变异 | 改什么 | 结果 |
| :--- | :--- | :--- |
| MAC-1 | Pillow 判定表恒真 | CAUGHT（P78/P80/P81） |
| MAC-2 | Pillow 判定表恒假 | CAUGHT（P77/P80 + P76） |
| MAC-3 | Pillow 描边不降级 | CAUGHT（P81 主色 220） |
| MAC-4 | Pillow 字绕过判定 | CAUGHT（P78/P80/P81） |
| MAC-5 | Pillow 环不降级 | CAUGHT（P81 非白 0.16 + **P88 断开**） |
| MAC-6 | canvas 判定恒真 | CAUGHT（P82 6/15 + **P86 96/32 主色 118**） |
| MAC-7 | canvas 阈值 `w-4` | CAUGHT（P82 12/15） |
| MAC-8 | canvas 描边不降级 | **SURVIVED → CAUGHT**（P86 `[152,152,152,152]` + P88 断开） |
| MAC-9 | Pillow 呼吸位 8→16 | CAUGHT（P82 13/15 + P88 断开） |
| MAC-10 | Pillow 描边阈值 8→4 | CAUGHT（P81 + P88 断开） |
| MAC-11 | canvas 半角系数 0.55→0.72 | CAUGHT（P82 字宽 4/8） |
| MAC-12 | Pillow 半角按全角算 | CAUGHT（P82 字宽 4/8 + P88 断开） |
| MAC-13 | 采集：蓝判据 `>80` → `>800` | CAUGHT（P84 `['s0',0]` + P88 断开） |
| MAC-14 | 采集：探针页漏挂真语料 | CAUGHT（P89 空） |

**MAC-8 是本段的正主**：它在 M2-AC 里 SURVIVED、在 D87 里被如实记账，现在红在两处——
P86「96/32 主色 152」（3px 格里出现了主色，因为 1px 描边两侧压在一起）与 P88（八档同构断开）。
判据补上之前，这条缺陷**在任何门禁上都是绿的**。

MAC-13/14 是这一段的额外收获：**观测手段本身也要能被证伪**。
如果工具坏了仍然全绿，那绿就是「没测」的伪装——这条写成了 E103 子规则 3。

#### 度量

`moon test` **301**（本段 0 条新用例——无 API 面变化）；`check_api` **248 项 / 36 段**（不加段）；
`check_paint` **89 项红 0**；`gate.py` 8 道全绿；变异 **14/14**；
覆盖率**不适用**（MoonBit 生产代码 0 行变更，`c=1.0` 是承继值，不冒充新证据）；
**H=0.3487 healthy**（`τ=0.5622`，56 样本；`e=0.0094`）；台账 **125 条 / 114 闭 / 11 开**；
设计过程台账 **3 条**（`--check` 退 0）。

#### 欠账

- **D87 关闭**（本段）：canvas 侧窄段降级无像素判据 → P84–P89 + MAC-8 CAUGHT。
- **D89**（新，minor）：chrome 缺失时「不可测」与「像素真错」在机器读的层面分不开，
  变异/门禁会把工具故障读成 CAUGHT。
- **D90**（新，minor）：canvas 只剩 Tabs 段有像素判据，其余 30 个 kind 仍无。
  现在不能声称「canvas 绘制层有像素判据」，只能说「canvas 侧的 Tabs 段有」。
- **D79 仍开**：`overlayTabs` 只有调用记账（本段覆盖的是 `paintAll` 的内联绘制，不是覆盖层）。
- **D81 / D85** 不变；窄段触摸热区未做；`count` 上界 32 仍是拍的。

### M2-AE 把「不可测」从「失败」里分出来（API 不升版，仍 1.31.0）

M2-AD 收口时留下一条账（D89）：`check_paint` 在「chrome 不在」和「像素真错」两种情况下
**都**输出 `[FAIL]` 且都退 3。语义没错（判据 12③：不可测不许记通过），但下游全是二值消费者：

- `tools/gate.py` 只看 rc → 没有 chrome 的机器上门禁**永久红**，红变常态之后真回归没人看；
- `.csiv/mut_mad.py` 只数 `[FAIL]` 行 → chrome 突然不可用时，14 条变异**全部** CAUGHT，
  而这 14 个 CAUGHT 全是假的——真 CAUGHT 与工具故障不可区分。

本段不开新 API、不动库（字段 31 / 规则 49 / 无新错误码 / `API_VERSION` 仍 `1.31.0`），
也只加**一道**门禁，`check_paint` 项数**仍是 89**：改的是输出协议，不是判据内容。

#### 三态：PASS / FAIL / SKIP

| 态 | 含义 | 计红？ | 退出码 |
| :--- | :--- | :--- | :--- |
| `PASS` | 观测到了，而且对 | 否 | — |
| `FAIL` | 观测到了，而且不对 | **是** | 3 |
| `SKIP` | **这一次没能观测**（工具没起来 / 缺屏 / 解析失败） | 否 | 3 |

三条不许：`SKIP` 不许算通过（有 skip 仍退 3）；`SKIP` 不许计进红（红只表示「观测到错」）；
不许把两者挤进同一个 `[FAIL]` 桶（那样曲线同时失真）。

协议**向后兼容**：老的 `TOTAL <n> 项，红 <k>` 原样留着，只在后面追加 `，skip <s>`；
解析端遇到没有 `skip` 字段的旧行必须当 0，不许抛错——门禁自己不能因格式升级崩在旧日志上。
判据行在不可测时打 `[SKIP] <名>（原因）`，于是「`[FAIL]` 行数 = 红数」这个老关系仍然成立。

强制不可测的开关是环境变量 `LUMEN_CHROME`：

| 取值 | 行为 |
| :--- | :--- |
| 不设 / 空 | 按内置候选列表找（`Program Files` 两个路径 + `shutil.which`） |
| `none` / `off` / `0` | **强制判为不可测**（走 `chrome-missing` 分支） |
| 其它非空 | 当作可执行文件路径（CI 上 chrome 常在别处） |

这条开关是整段的关键：正常机器上「不可测」分支永远走不到，它就是一段没跑过的代码——
而它恰好是唯一能防住「工具坏了却显示全绿」的东西。

#### 第 9 道门禁 `tools/check_skip.py`（S1–S5）

| 判据 | 判什么 | 起点 |
| :--- | :--- | :--- |
| S1 | `LUMEN_CHROME=none` 跑 `check_paint`：rc=3、`[SKIP]`×6、`[FAIL]`×0、`skip 6` | 红（`parse_total` 不存在，崩栈） |
| S2 | `canvas_px.collect()` ok=True 且九屏齐（约 2s，不重复跑 `check_paint`） | 绿（守卫） |
| S3 | `parse_total` 切出 `(n, 红, skip)`；`status_of` 把 `skip>0` 报 `skip` 而非 `fail` | 红（同上） |
| S4 | `mut_mad.verdict_of`：skip>0 → `UNCLEAR`；有 fail → `CAUGHT`；全绿 → `SURVIVED`；无 TOTAL → `BUILD-ERR` | 红（函数不存在） |
| S5 | 老格式尾行（无 `skip` 字段）解析为 skip=0，不抛错 | 红（同上） |

S2 不重跑 `check_paint` 的理由：正常环境「skip=0」这件事由 gate 第 8 道承担——
它 PASS 就蕴含 skip=0（skip>0 会退 3），再跑一次 80 秒只是重复。

#### 变异：打协议本身（`.csiv/mut_mae.py`，6/6 CAUGHT）

| 变异 | 改什么 | 应该红在哪 |
| :--- | :--- | :--- |
| MAE-1 | `_chrome()` 忽略 `LUMEN_CHROME`（注入被绕过） | S1（rc=0、`[SKIP]`=0） |
| MAE-2 | `[SKIP]` 行改打成 `[FAIL]`（三态塌成两态） | S1（`[FAIL]`=6） |
| MAE-3 | 收尾 `return 0 if not bad`（skip 退 0） | S1（rc=0） |
| MAE-4 | `TOTAL` 不输出 `skip s` | S1（skip=缺） |
| MAE-5 | `gate.status_of` 不判 skip | S3（状态 fail 而非 skip） |
| MAE-6 | `verdict_of` 丢掉 UNCLEAR 分支 | S4（看不见被读成 SURVIVED） |

六条都是「在正常机器上本来不会走到」的代码——变异检验在这里的作用不是找实现漏洞，
而是**证明那条冷分支真的被钉住了**。

#### 本段不做

- 不动 `check_api` / `check_tests` / `check_pages` 的协议（它们没有不可测态，硬加就是造态）；
- 不改 12 个历史段的变异记录（它们跑在没有 skip 字段的格式上，靠 S5 兼容）；
- 不把 skip 铺到 Pillow 侧判据（那边没有网络/浏览器依赖，观测不到就是真坏）；
- 不加 `--strict-skip` 开关（多一个开关就多一种「绿得不一样」）；
- 不把 `SKIP` 写进台账（它是运行态，不是缺陷）。
### M2-AF 发现阶段只认显式字段（API 不升版，仍 1.31.0）

M2-AE 收口时列的第一优先级是 D76。它看起来只是「一条记录标错了」，实际暴露的是
**度量里唯一没有被守卫的输入**：`e`（逃逸率）占 H 权重 **0.2778**，而它的全部输入是台账里的
`found_phase` 一个字符串字段——此前没有任何一条门禁看过它。

现状：126 条里 `pre-release` 106、`post-release` **1**、空 19。那唯一 1 条（台账 #88，
M2-S 的 `named_ink` 缺陷）`stage=VERIFY`，`detail` 自己写着「M2-U 收官后在 API 1.23.0 上
重跑全量审计」——它是**开发期自查**发现的，而项目从未发布。一个字段值写错，`H` 被压低 0.013。

本段不动库、不动 API（盒字段 31 / 规则 49 / 无新错误码 / `API_VERSION` 仍 `1.31.0`），
也不碰任何渲染代码：改的是**这本账**，以及看账的那道门。

#### 两件事必须分开

| 事 | 性质 | 处置 |
| :--- | :--- | :--- |
| #88 被标成 `post-release` | **错标**（有据：`stage=VERIFY`、detail 自述发现时刻、无 release 记录） | 修，且单向 + 留痕 |
| 19 条 `found_phase` 为空 | **当时没记**（M0-A…M2-W 早期没有 `CSIV_FOUND_AT` 纪律） | **不填**，锁进常量 |

不填那 19 条的理由（这是本段最重要的决断）：

1. 唯一依据是「项目全局看还没上线」，那是**用全局事实推断个体事实**；
2. 填上去覆盖率立刻从 84.9% 变成 100%，缺口从视野里消失——而被抹掉的正是「当时没记」这件事本身；
3. 将来真发布并出现 `post-release` 时，这批假 `pre` 会让 `e` **结构性偏低**，
   而 `e` 低的假象恰恰是它存在的意义的反面。

所以处置是**锁死**而不是抹平：缺口允许存在，但规模（19）与时间起点（`2026-12-27T03:00:00Z`）
必须可测，且起点之后新增条目缺 `found_phase` 一律红。豁免值自带删除条件——
那 19 条哪天补上，常量必须改成实际条数。

#### 第 10 道门禁 `tools/check_phase.py`（T1–T5）

| 判据 | 判什么 | 先红时 |
| :--- | :--- | :--- |
| T1 | 无发布记录时 `post-release` 条数必须为 0 | **红**（实 1 条，点名 `#88`） |
| T2 | `found_phase` 取值只有 `pre-release` / `post-release` / 空；`pre`、`post`、`RELEASE` 等别名不得混入 | 绿（守卫） |
| T3 | 台账复算的 `e` 必须与 `metrics.json` 末条一致（±1e-4）——复算即观测，不许两套口径 | 绿（守卫；纠错后立刻变红，正是它该干的） |
| T4 | 可判覆盖率 ≥ 0.80；且 < 0.80 时 `e` 必须为 `null`（不拿抽样噪声驱动 H） | 绿 |
| T5 | 未标条目必须**全部**早于起点、条数 = 登记值 19，且起点之后一条都不许缺 | 绿 |

T3 的红是**过程性的**：改完台账、还没重新度量时它必然红。这一条把「改了数据忘了重算」
从「事后发现」变成「当场拦下」——M2-AE 的 D91 就是同一类毛病（改了一处忘了同步另一处）。

#### 受限期错工具 `tools/fix_phase.py`

纠错与「伪造历史」在字节层面长得一样，区别只有两点：**方向受限**与**留痕**。

- 只允许 `post-release → pre-release`；反向直接拒（那是把开发期缺陷改写成线上事故，
  会让 `e` 虚高、`H` 虚低，看起来「更严格」，实则造假）；
- `--evidence` 必须是该条 `detail` 里的子串（≥8 字）——写不出可核对的证据，就不是错标而是偏好；
- 写回时把 `from` / `to` / `why` / `evidence` / `at` 一起记进 `phase_fix`，**不改 `at`、不改 `found_at`**；
- `--match` 必须唯一命中（本段的第一次调用就撞上了：`D76` 那条账的 summary 里也引用了 D56 的措辞，
  命中 2 条被拒——工具第一次干活就先防住了自己）。

#### 变异：打判据本身（`.csiv/mut_maf.py`，6/6 CAUGHT）

样本驱动，不碰真台账（`check_phase` / `fix_phase` 都认 `LUMEN_ISSUES` / `LUMEN_METRICS`）：
A=一条 post + 相符的 e、B=一个别名、C=台账与 metrics 分叉、D=19 条但 1 条在起点后、
R=该条本就是 pre（供反向测试）。

| 变异 | 改什么 | 应该红在哪 |
| :--- | :--- | :--- |
| MAF-1 | T1 恒真 | 样本 A 被放过 |
| MAF-2 | T2 恒真 | 样本 B 被放过 |
| MAF-3 | T3 容差放到 1.0 | 样本 C 被放过 |
| MAF-4 | T5 只数条数、不查时间 | 样本 D 被放过 |
| MAF-5 | fix 允许反向 | 反向 pre→post 被接受 |
| MAF-6 | fix 不核证据 | 假证据被接受 |

MAF-5 第一版设计被否：用样本 A（`#88` 是 `post-release`）测反向，会被 `cur != a.src`
这道守卫先挡住 → 变异「存活」，但那是**纵深防御**起了作用，不是判据无效。
补了样本 R（该条本来就是 `pre-release`）才真正测到 `ALLOWED` 那一道。这与 MAE-1 是同一类教训：
**变异设计错了，会得出「判据没用」的假结论。**

#### 读数（改完立即复核）

| 量 | M2-AE | M2-AF |
| :--- | ---: | ---: |
| `e` | 0.0093 | **0.0** |
| `tagged/total` | 107/126 | 107/126（未变） |
| `H` | 0.3488 | **0.3617** |
| 门禁 | 9 道 | **10 道** |

`H` 上升 0.0129 **完全来自一条错标的消除**，不来自质量变好；`e` 从今往后仍以 8% 为阈，
不因「现在是 0」而放宽。**跨 D76 前后的 H 不可直接比较。**

#### 本段不做

- 不填那 19 条历史缺口（理由见上）；
- 不改技能侧 `度量.py` 的 `misplacedTimeInFoundAt` 命名（它把「有时间戳、没阶段」叫成 misplaced，
  措辞与实际不符；记项目账 D92，本项目输出统一用 `unphased`）；
- 不引入 `git tag` 检查来判「是否发布」——门禁不该因仓库状态而变红，改用台账里的 `release_evidence`；
- 不把 `e` 的阈值调松（`e=0` 之后阈值仍是 8%）；
- 不动 M2-AE 的三态协议（`check_phase` 沿用 `红 k，skip 0` 形态，本段没有不可测源）。

### M2-AG canvas 侧逐 kind 真像素判据（API 不升版，仍 1.31.0）

M2-AF 收口后第七节定的下一优先级是 D90：「canvas 绘制层只有 Tabs 段有像素判据」。
本段先做**审计**，因为 D90 的原话经不起核对。

#### 起点审计：30 个 kind 是错的

`.csiv/audit_kind.py`（只读，读 `assets/render/screens.js`）跑真语料：11 屏、**97 盒、13 个 kind**
（`Text 23 / ListTile 18 / Button 13 / Column 12 / Row 8 / Image 5 / TextField 5 / Divider 5 /
Stack 3 / ScrollView 2 / Dialog 1 / Close 1 / Tabs 1`）。

`ProgressBar` / `Slider` / `Card` / `Checkbox` / `Switch` / `Badge` **零样本**
（`elev` 全 `-1`、`prog`/`frac` 0 处、`mask` 只有 1 处）。所以「30 个 kind」是把
schema 里的 kind 全算了一遍，不是语料覆盖。

可做面因此是 9 个：`Image / ListTile / Divider / Dialog(mask)` 首批，
`Text / Button / TextField / ScrollView` 留后续（各自卡在不同前提，见末节）。

#### 起点实验：先看一眼原始读数

`.csiv/exp_kind.py` 把 11 屏真语料画进 canvas，用 `getImageData` 逐 kind 取局部统计。
第一版就抓到两个假数：

| 盒 | 情况 | 按盒矩形取样 | 真相 |
| :--- | :--- | :--- | :--- |
| `f5` | 半出视口 | `row2=0.029` | 半盒被稀释，`cov=0.583` |
| `f6` | 全出视口（`vis=false`） | `row2=0.037`、`ink=None` | 采到了画布底部别的盒，`cov=0` |

`clip` 之外没有像素。这是 D16「命中矩形要按 clip 求交」的同一件事，只是这次错在**观测侧**。
若不做这一步，这两个假数会直接变成判据阈值（`row2 < 0.04` 之类），判据从此失效。

#### 正式采集 `tools/canvas_kind.py`

与 `canvas_px.py` 分工：后者造 8 档窄段专供 Tabs（P84–P89），前者把真语料原样画一遍供逐 kind。
每个盒回报 `cov` = **（盒矩形 ∩ 祖先 `clip` 链 ∩ 画布）面积 / 盒面积**，判据只认 `cov ≥ 0.9`。
失败显式（找不到 chrome / `#px` 仍是 PENDING / JSON 解析失败 / 缺屏 → `ok=false` + 原因）。

#### 八条判据（P90–P97，`check_paint` 89 → 97 项）

| 编号 | 判据 | 实测 | 阈值 | 反向 |
| :--- | :--- | :--- | :--- | :--- |
| P90 | Image 圆角裁角 | `r=48` 四角 0.000 | ≤0.02 | `r=-1` 四角 0.335 ≥0.25 |
| P91 | Image 圆角单调 | -1:0.335 / -1:0.335 / 12:0.165 / 16:0.010 / 48:0.000 | 单调不增、首尾差 ≥0.25 | — |
| P92 | Image 本体铺满 | 5 处 `center=1.0`、中心 `[183,187,195]` | ≥0.95、±20 | — |
| P93 | Divider 画成线 | 5 处 `ink=1.0` | ≥0.95 | ListTile `ink` max 0.051 ≤0.15 |
| P94 | 遮罩压暗盒外 | 05_dialog 盒外 152.3 | ≤180 | 其余 10 屏 233–252 ≥230 |
| P95 | 遮罩下对话框仍亮 | 内−外 72.3 | ≥60 | — |
| P96 | ListTile 两行 | 有 `sub` 5 盒 `row2` 0.007–0.011 | ≥0.005、`row1` ≥0.03 | — |
| P97 | ListTile 单行 | 无 `sub` 9 盒 `row2` 全 0 | <0.003、`row1` ≥0.02 | — |

三条口径纪律：

1. **成对**：每条都有正向与反向。只判「画了东西」证明不了「画对了」。
2. **阈值取实测**，不取直觉；余量最小的那条要记在案（`07_error` 整屏亮度 233 对 230，余量 3）。
3. **样本不适用 ≠ 判据放宽**：`05_dialog` 的 `ListTile` 在遮罩下底色被换，`row1/row2` 不可判，
   不进 P96/P97 的样本集——这是「这个屏上没有可判的量」。

#### 变异：8/8 CAUGHT（`.csiv/mut_mag.py`）

| 变异 | 改什么 | 红在哪 |
| :--- | :--- | :--- |
| MAG-1 | Image 圆角拉直（`rr(..., 0, ...)`） | P90（`r=48` 四角变 1.0）、P91 |
| MAG-2 | 占位块不铺（只剩 IMG 字） | P92（中心色变白）、P90/P91（反向四角归零） |
| MAG-3 | Divider 不画 | P93（5 处 `ink=0`） |
| MAG-4 | 遮罩不铺（只分趟不压暗） | P94（盒外变 255）、P95（内−外 = −30.3） |
| MAG-5 | 副行不画 | P96（5 盒 `row2` 全 0） |
| MAG-6 | 无 `sub` 也当下半行 | P97（`row2` 0.036–0.074） |
| MAG-7 | **采集**：`cov` 恒 1 | P97（`f5` 的 0.029 与 `f6` 的 None 被纳入） |
| MAG-8 | **采集**：`centerAvg` 恒白 | P92 |

MAG-7/8 不测实现，测「读数可信吗」。判据全绿而观测工具坏了，比没有判据更危险——
它把「看不见」变成「看见了，很好」（M2-AE 的 D89 就是这个形状）。

#### 读数

| 量 | M2-AF | M2-AG |
| :--- | ---: | ---: |
| `check_paint` | 89 项 | **97 项** |
| `check_skip` 不可测基线 | 6 | **14**（6 + 8，两个源独立生效） |
| 门禁 | 10 道 | 10 道（不变，P90–P97 属 `check_paint`） |
| 台账 | 127 / 118 闭 / 9 开 | **128 / 119 闭 / 9 开**（关 D90、开 D93） |
| `H` | 0.3617 | 0.3617（`p` 仍 1.0、`e` 仍 0.0） |

#### 本段不做

- **零样本 kind 的判据**（ProgressBar/Slider/Card/Checkbox/Switch/Badge）：自造语料造判据，
  等于用自己写的样本证明自己写的画法——M2-AD 已证明这条会养出「判定表对了、画没照画」的空判据；
- **`Text` 的 canvas 判据**：需要「同一串字在两侧的墨量比」，而字宽输入两侧分叉（M2-AC 的 major 还开着）；
- **`TextField` 的掩码点**：`ink` 0.05–0.097 差异太弱，点数依赖字宽与光标位置（都不进盒表）；
- **`ScrollView` 的滚动条**：真语料偏移恒 0，滚动条不出现，零样本；
- **`Image` 的 `fit: contain`**：5 处全是 `cover` 或无 `fit`。

四条残余记 **D93**，detail 里逐条写明「触发条件」（`.csiv/iss_mag_1.md`）。

### M2-AH 字宽从「判定输入」到「像素事实」（API 不升版，仍 1.31.0）

M2-AC 收口时台账里留了一条 `major`：「字宽由各端字体度量给」。本段开头核对发现它**已经修了但没人关**
——两侧都按字宽表算、P82 也绿。按规则做定向破坏（把 canvas 的 `Math.floor(p*0.55+0.5)` 改成 `0.72`
→ `[FAIL] 字宽 4/8`，还原 → 8/8）后才关。

关它的时候顺手问了一句更基础的话：**P82 钉的是「两侧算出来的 `tw` 相等」，没有一条判据钉「这个数够宽」。**
`tabsFit` 的语义 `textW ≤ w − 8`，要保证不溢出，前提是 `textW ≥ 实际 advance`。

#### 判决：一个系数不可能覆盖 i / m / W

`.csiv/exp_adv.py` 对 95 个可打印 ASCII × 8 个字号量两端 advance：

| 类 | `k`（em） | | 类 | `k`（em） |
| :--- | ---: | :--- | :--- | ---: |
| 全角/中文 | 1.0000 | | 数字 | 0.615 |
| `@` | 1.063 | | 空格 | 0.333 |
| `W` | 1.018 | | `i` / `l` / `.` / `,` | 0.25–0.286 |
| `m` | 0.955 | | `%` | 0.924 |

同字号下 `i` 0.286em、`m` 0.955em、`W` 1.018em——**跨 3.5 倍**。按 0.55 算 `m` 低估 30%
（判装得下、画出来溢出）；按 0.94 算 `l` 高估 3.4 倍（装得下不画）。所以「再拍一个大一点的小数」方向就是错的。

改成逐字符表 `tools/char_adv.json`（95 项 + `_fallback {cjk:1.0, other:0.62}`，
`k` 取 `max(advC, advP)/size` 向上 0.001），两侧同一张：Python 读文件、canvas **内联**
（不 `fetch`：`file://` 下受 CORS 限制，绘制层不该有 IO）。`tw = ceil(Σk·px − 1e-9)`。

#### 34 个真 label 上新旧对照：6 条变了

| 屏/id | label | 旧 | 新 | Δ | advC |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `08_profile/s3` | 获赞 1.2k | 68 | 62 | −6 | 59.55 |
| `09_tabs/pa_a` | 全部订单 12 笔 | 102 | 97 | −5 | 94.71 |
| `08_profile/s1` | 关注 12 | 52 | 50 | −2 | 48.56 |
| `08_profile/s2` | 粉丝 340 | 60 | 59 | −1 | 56.77 |
| `03_detail/price` | ¥ 189 | 60 | **62** | +2 | **60.82** |
| `03_detail/name` | 手冲咖啡壶 500ml | 166 | **169** | +3 | **168.52** |

四条变窄（旧系数把 `1`、空格、`¥` 高估了），两条**变宽**——正是「声明不够」的那两条：
旧系数下 `tw < advC`。它们当前都不溢出（盒 220 / 110），但**盒宽落在 166..168 时判定会放行溢出**。

#### 观测侧先做对：`inkW` 的三次口径

`ink` 是面积占比，看不出「画宽了」还是「画窄了」；新增 `inkW` = 墨迹横向跨度。

| 口径 | 结果 | 为什么不行 |
| :--- | :--- | :--- |
| 按盒矩形取样 | 13 个 Button 全 `inkW=120=盒宽`、ratio 3.75 | 四角白底 + 圆角描边被数成墨迹 |
| 按 `b.radius` 内缩 | 仍 116 | Button 圆角是**绘制层写死的 8**，盒字段 `radius` 是 `-1`，内缩退化成 2 |
| 纵向中间带 20%–80% | 5 实心正常，8 描边型仍 = 盒宽 | 描边的竖直段就在中间带里 |
| 中间带 + Button 横向内缩 3 | **13/13 落 0.844–0.891** | 采纳 |

假读数比没读数危险：`ratio 3.75` 会让人把 P98 阈值从 `+2` 调到 `+80`，等于废掉这条判据。

#### 判据 P98–P101（`check_paint` 97 → 101）

| 编号 | 判据 | 实测 | 阈值 | 吃 chrome？ |
| :--- | :--- | ---: | ---: | :--- |
| P98 | 墨迹不超声明 `inkW ≤ tw + 2` | 最大 `inkW−tw` = **0.00** | +2 | 是 |
| P99 | 声明不虚高 `inkW ≥ tw × 0.70` | 最小 **0.769** | 0.70 | 是 |
| P100 | 两侧字宽表逐项同源 | **95/95** | 恒等 + 条目数 95 | **否** |
| P101 | 声明覆盖两端 `tw ≥ advC` 且 `≥ advP` | 最小 **1.000 / 1.000** | 1.000 | 是 |

这是一对**夹逼**：P98 从上面压（不许超）、P99 从下面托（不许虚高到不画）、
P101 钉输入（必须盖住两端实测）、P100 钉同源。**只留一条都不够**：只留 P98 时把 `tw` 抬 3 倍照样过。

P99 最小那两条（`01_login/echo_label` 0.769、`11_form/echo_label`）是 Pillow 侧回显盒、
字被盒裁过，按「样本不适用」记，**不动阈值**——降阈值会让另外 32 条一起变松。

P100 名字前缀故意用 `M2-AC `：它只比两份文件、不吃 chrome，**不能进 skip 基线**，
否则把本来可判的量记成「没看」。`check_skip` 基线 14 → **17**（+3，不含 P100）。

#### 变异：4/4 CAUGHT（`.csiv/mut_mah.py`）

| 变异 | 改什么 | 红在哪 |
| :--- | :--- | :--- |
| MAH-1 | 表全 `k ×0.8` | P98（超 5 条）+ P101（6/6）+ P100 + P82 |
| MAH-2 | 表全 `k ×1.5` | P99（0.68）+ P100 + **P88**（八档跨端分叉）+ P82 |
| MAH-3 | **只改 canvas 一侧** `m:0.955→0.5` | P100 点名 `['m']` |
| MAH-4 | `spanOf` 恒返盒宽（**打观测工具**） | P98（超 30 条） |

MAH-3 是这一族最要紧的：只改一侧，没有 P100 就穿过去了。

#### 读数

| 量 | M2-AG | M2-AH |
| :--- | ---: | ---: |
| `check_paint` | 97 项 | **101 项** |
| `check_skip` 不可测基线 | 14 | **17**（+3） |
| 变异 | `mut_mag` 8/8 | `mut_mah` **4/4** |
| 门禁 | 10 道 | 10 道（不变） |
| 台账 | 128 / 119 闭 / 9 开 | **130 / 122 闭 / 8 开**（关 M2-AC 的 major + D93，开 D94） |
| `H` | 0.3617 | 0.3617（`p` 分母 97→101、`e` 仍 0.0） |

#### 本段不做

- **`wt ≥ 600` 的第二张表**：真语料无 bold，自造样本没意义（`--revisit-if` 已写进设计过程台账）；
- **`TextField` / `ScrollView` 的 canvas 判据**：转 D94，理由不变（`ink` 差异与抗锯齿同量级、偏移恒 0）；
- **`fetch` 表**：绘制层不做 IO，1.7 KB 的表直接内联；
- **改 P99 阈值**：两条回显盒不适用的样本，不该让另外 32 条一起变松。

### M2-AI `Button.loading` 从「声明」到「真参与」（API 1.32.0）

M2-J 的规格卡 §106 里有一句话：「`loading: true` 的按钮现在仍然可点、仍然执行」。
它在台账里躺了 6 个阶段，不是没人知道，是**没有任何判据能发现它**：
`moon test` 全绿（`loading` 不进任何断言）、`check_paint` 全绿（盒表 31 字段里没有它）、
`check_api` 全绿（`blocked` 只认 `en`）。闸门越严，越容易让人以为它已经在工作。

#### 起点：写与不写，逐字段相同

`.csiv/exp_mai.mjs`（口径：`lumen_dispatch(src, lumen_render(src).state, cx, cy)`
——**必须先取初态再递回**，传空串会绕过 `disabled` 段，读出一个假的「禁用也能点」）：

| 源 | 盒字段 | `busy` 与 `idle` 键序列 | `hasLoadingKey` | 点击 `busy` |
| :--- | ---: | :--- | :--- | :--- |
| `loading: true` | 31 | **完全相同** | **false** | `blocked=false handled=true handler=busy state` 真变了 |
| 不写 | 31 | 同上 | false | 同上 |
| `enabled: false` | 31 | — | false | `blocked=true handled=false`（这条一直是对的） |

#### 判决：四条，每条都否掉了一个更省事的做法

| 决断 | 弃案与原因 |
| :--- | :--- |
| **`ld` 进盒表**（第 32 字段，末尾追加） | 只拦不画：按钮写着「支付 ¥ 189」却点不动——用户看到的是坏按钮。绘制层拿不到 `nodes`，不进盒这条链就还是断的。放 `en` 旁边：盒字段顺序是契约的一部分，插中间会让按位置取字段的旧宿主整体错位 |
| **拦截走 `en` 的同一出口** | `Dispatch` 加 `why: "disabled"\|"loading"`：宿主对两者只有一个正确动作（什么都别做），多一个字段零收益、多一条要两侧对齐的契约 |
| **`ld` 不进 `UiState`** | 可被 `setloading:` 关掉：`loading` 是页面数据不是交互结果，要关掉得新增动词 + 一轮契约。这是 `ld` 与 `en` 的关键差别：`en` 会被 `disabled` 段覆盖，`ld` 没有 |
| **`enabled: false` 优先于 `loading`** | 两者同时为真画弧：一个从没发起过提交的按钮显示「正在提交」是谎话，而且它永远不会结束 |

画面：不画 label，改画一条 3/4 弧（白/主色、线宽 2、`r = min(w,h)/2 - 12`、
12 点起顺时针 270°、**缺口在左上**）。**几何一个像素不动**——`sizeof` 不读 `loading`。

#### 判据口径被实验改过两次

第一版按「环带占比」量（`core` = `d<0.36R` 非底色、`quad` = 环带 `0.30R–0.55R` 四象限）**失败**：
`cancel` 是有字的 Ghost 按钮，字的笔画伸进环带，`quad` 读到 0.19–0.30，正反向分不开。

`.csiv/exp_mai2.py`（312×44、蓝底、`r=10`、线宽 2、@2x）定标四种图：

| 图 | 上左 | 上右 | 下左 | 下右 | `span` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| text（只有字） | 0.0 | 0.0 | 0.0 | 0.0 | **67.5** |
| arc3（3/4 弧） | **0.00** | 0.38 | 0.369 | 0.38 | **20.5** |
| arc_full（整圈） | 0.369 | 0.38 | 0.369 | 0.38 | 20.5 |
| bare（空） | 0 | 0 | 0 | 0 | 0.0 |

关键在环带收窄并**排除 `|dy| < 8.5`**：字的纵向墨迹只到 `|dy| ≤ 8`，贡献恒为 0，
四片只可能被弧点亮。于是：

- `span`（中间带 20%–80%、`ins=3` 的非底色横向跨度）：有字 ≥ 26、3/4 弧 20.5、空 0
  → **`SPAN_ARC_MAX=24.0`、`SPAN_TXT_MIN=26.0`**，中间是一条 1.5 px 的空带；
- `quad`（环带 `d ∈ [8.5,12]`、`|dy| ≥ 8.5`、四片）：3/4 弧 → 左上 `≤0.06` + 其余三片 `≥0.15`。

「加容差把第一版救活」没做：加容差 = 改需求，口径错了要换口径。

#### 判据 P102–P107（`check_paint` 101 → 107）

| 编号 | 判据 | 实测 | 吃 chrome？ |
| :--- | :--- | ---: | :--- |
| P102 | `loading` 按钮**不画字** | `pay span=20.5`、反向 `cancel 56.0` | 否 |
| P103 | 环上三高一低、**缺在左上** | `[0.00, 0.38, 0.369, 0.38]` | 否 |
| P104 | 反向：**整圈**会红（左上必须空） | 四片 `[0.369, 0.38, 0.369, 0.38]` | 否 |
| P105 | `enabled: false` 压过 `loading`（专图三按钮） | `a=20.5` / `b=27.5` / `c=27.5`，`b==c` | 否 |
| P106 | 几何不变（四坐标逐字节相同） | `312×44 vs 312×44` | 否 |
| P107 | canvas 侧同构（`inkW` + `quad`） | `pay inkW=22 quad=[0,0.641,0.583,0.533]` | **是** |

协议面在 `check_api` 第 37 段（`248 → 255` 项）：37a 全 12 屏带 `ld` 且真语料**恰一个** `true`、
37b 三态 + 非 `Button` 写 `loading` 被 `E1a` 拒、37c 拦截四件套、37d/37f 反向不误拦、
37e 真语料 `pay` 被拦且 `note` 仍在。

#### 变异：6/6 CAUGHT（`.csiv/mut_mai.py`）

| 变异 | 改什么 | 红在哪 |
| :--- | :--- | :--- |
| MAI-1 | `loading_of` 恒 `false`（派生删掉） | P102/P103 + 37a |
| MAI-2 | `loading_of` 恒 `true`（谁都是提交中） | 一大片：所有 Button 点不动（P105 + 37a + 一批点击类判据） |
| MAI-3 | 拦截退回 `!b.en` | **只有 37c**（拦截是协议面的事，paint 看不见它） |
| MAI-4 | 弧画成整圈（`end 180→270`） | P103 + P105 |
| MAI-5 | 不画弧、照旧画 label | P102 + P103 + P105 |
| MAI-6 | canvas 不画弧 | P107 |

MAI-3 的判读口径因此改了一次：第一轮判 UNCLEAR，因为脚本要求「paint 必须红」——
**要求一个看不见这件事的面去红，等于承认协议面没有判据**。

#### 顺带登记 D96：产物同步靠手工

`assets/render/lumen_api.js` 是 `cmd/api/api.js` 的拷贝，**没有任何脚本负责这一步**。
MAI-1 第一轮就是这样被判 UNCLEAR 的：判据没红，因为缺陷根本没进被测的那份代码
（`lumen_api.js` 里 `loading_of` 还是旧逻辑）。补上拷贝后同一条变异 CAUGHT，paint 红 7 条。
「判据全绿而被测代码是旧的」与 D89 是同一个形状，按 major 登记；本段只把拷贝写进
`mut_mai.rebuild()`，**没有动 gate**（改十道的顺序与预算属于下一段）。

#### 读数

| 量 | M2-AH | M2-AI |
| :--- | ---: | ---: |
| API 版本 | 1.31.0 | **1.32.0**（纯加法：+1 键、`Dispatch` 无新字段、`dispatchRules` 仍 49） |
| 盒字段 | 31 | **32**（末尾 `ld`） |
| 语料屏数 / 盒数 | 11 / 97 | **12 / 102**（`12_loading` 5 盒） |
| `moon test` | 305 | 305（新增 S25/S25b/S25c/S25d 与既有断言增量改） |
| `check_api` | 248 项 | **255 项**（36 → 37 段） |
| `check_paint` | 101 项 | **107 项** |
| `check_skip` 基线 | 17 | **18**（只有 P107 吃 chrome） |
| 变异 | `mut_mah` 4/4 | `mut_mai` **6/6** |
| 门禁 | 10 道 | 10 道（不变） |
| 台账 | 130 / 122 闭 / 8 开 | **131 / 123 闭 / 8 开**（关 D95，开 D96） |

#### 本段不做

- **`setloading:` 动作**：`loading` 是页面数据，能被交互关掉就要新增动词 + 一轮契约（`--revisit-if` 已写进设计过程台账）；
- **`Dispatch.why`**：宿主对两种不可点只有一个正确动作；
- **把 `lumen_api.js` 的拷贝塞进 gate**：改十道的顺序与预算属于下一段（D96 留口）；
- **`12_loading` 写 `enabled: false`**：18e/21e 的零污染基线靠它，且 37b/P105 的专图已单独覆盖「两者同时为真」。

### M2-AJ 副本新鲜度判据（API 不升版，仍 1.32.0）

本段不碰 MoonBit 一行代码，只回答一个此前没人问过的问题：**`check_api` 读的那份 JS，
和 `check_paint` 读的那份，是不是同一份？**

#### 起点读数

| 命令 | 读数 |
| :--- | :--- |
| `python tools\sync_api.py --check`（新脚本，构建前后各一次） | `RESULT OK fresh 561110cb… 10082732B`，rc=0 |
| 副本追加 18 字节后 `python tools\check_paint.py` | `TOTAL 107 项，红 0，skip 0`，rc=**0** |
| 同一状态下 `node tools\check_api.mjs` | `RESULT OK`，rc=**0** |
| 同一状态下 `python tools\sync_api.py --check` | `RESULT FAIL stale src=561110cb… / dst=7869d525…`，rc=3 |

即：坏状态在场时，两条主力判据链一起说绿。D96 记的就是这件事。

#### 三个态与两个消费方

- `sync_api.py`：`--apply` 写、`--check` 读（默认）、`--json` 给机器；结论 `fresh(0) / stale(3) / no-build(4)`。
- `check_paint` 的 **`P0`**（前置，不进 `checks`，项数仍 107）：stale 时打 `[FAIL] P0 …` 与
  `TOTAL 107 项 未执行（P0 前置红）` 后退 3；no-build 时打 `[SKIP] P0 …（本轮没看，不是通过）`，107 项照跑。
- `check_api` 第 38 段 **`38a`**：`PASS 38a 两面同一份代码（assets 副本 == _build 产物：…）` /
  `FAIL 38a 两面不同源：status=stale …`。
- `gate.build_js_artifact()` 与 `mut_mai.rebuild()` 的 `shutil.copy2` 改为调 `sync_api --apply`——
  拷贝实现只剩一处。

#### 变异（`.csiv/mut_maj.py`）

被测对象是判据链自己，所以口径从「改生产代码」换成**注入坏/良状态**：
DAJ-1 同长度改字节 / DAJ-2 副本不存在 / DAJ-3 尾部多 18 字节 / DAJ-4 构建产物缺失 /
DAJ-5 内容同而 mtime 不同 / DAJ-6 内容不同而 mtime 相同 —— **6/6 判据给出正确结论**。
另登记 **LIM-1/LIM-2**（把 `probe` 的比较逻辑改坏 → `P0` 变 PASS）：那是可信基，不是得分。

#### 门禁与读数

`gate.py` 十道全绿（`moon test` 305 / `check_api` **256 项 38 段** / `check_paint` **107 项** 红 0 skip 0 /
`check_skip` 5 / `check_phase` 5）。契约零变化，故不升版。

#### 本段不做

- **把副本纳入 git**：10 MB 构建物，判据已能发现「副本旧了」，入库解决的是另一个问题；
- **给 `canvas_kind.py` / 页面再加同样的判据**：它们读的是同一份副本，`P0` 已覆盖（规则 13①）；
- **让 `check_api` 在 `_build` 缺失时优雅退出**：那是既有行为，改了会让「跑了但没真跑」变得可能；
- **改 `check_skip.py` 里 `TOTAL 107` 的字面量**：那是 `parse_total` 的单元用例字符串，与真实项数无关。

### M2-AK TextField 的占位符与边框（API 不升版，仍 1.32.0）

D94 的前半。本段不碰 MoonBit 一行，只回答一个问题：**输入框里那个灰字，到底画出来了没有、画得对不对？**

#### 起点读数

`tools/canvas_kind.py` 原先不采 TextField（D94 记为「卡在占位符边框取样」）。读绘制端
（`assets/render/lumen_canvas.js:302-308`）发现卡点在**采样区**而不是可判量：边框贴边、字内缩 12，
原来的「非底色横向跨度」把两者框在一起。不内缩实测：

| screen | id | label | ph | inkW | inkWi | adv | inkWi÷adv | dark |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| 01_login | phone | 手机号（11 位） | true | 312 | 109.5 | 119.5 | 0.916 | 164.7 |
| 01_login | pwd | 密码（至少 8 位） | true | 312 | 120.5 | 130.85 | 0.921 | 164.7 |
| 11_form | mail | a@lumen.dev | false | 312 | 104.5 | 104.95 | 0.996 | 26.7 |
| 11_form | bio | 一句话简介（最多 10 字） | true | 312 | 178 | 188.23 | 0.946 | 164.7 |
| 11_form | phone | 手机号 | true | 312 | 48 | 48 | 1.000 | 164.7 |

`inkW` 全部 = 312 = 盒宽：那一档量到的是框。`inkWi`（内缩 5）才是字。`dark` 两组差 138。

#### 仪器改动

`canvas_kind.py`：`KINDS` 加 `TextField`；新增 `darkMin(b, ins)`（中间带 + 内缩区的最暗像素亮度）；
TextField 分支报 `inkWi` / `ph` / `dark` / `edgeL` / `edgeR`。观测器不抄 `'#9ca3af'` 与 `INK` 两个常量。

#### 判据

- **P108** `inkWi ≤ adv+2` 且 `≥ 0.85·adv`；反向 `inkW ≥ w-2`（证明边框贴边）。
- **P109** 左右竖边 `edge ≥ 0.3`；`dark` 在 ph=true 时 ∈ `[140, 220]`（双边）、ph=false 时 ≤ 100；差 ≥ 40。

下界 0.85 不是拍脑袋：全角括号的 advance 含两侧 bearing，墨迹必然窄一截（实测最松 0.916）。

#### 变异（`.csiv/mut_mak.py`）

改**绘制端**（与 M2-AJ 的 `mut_maj.py` 相反，那是测判据链自己）：DAK-1 不画框 / DAK-2 不画字 /
DAK-3 灰改墨 / DAK-4 墨改灰 / DAK-5 放大 1.6 / DAK-6 缩小 0.6 → 六例按预期红；
DAK-7 字起点 12→16（合法几何变更）→ 不误红。另登记 LIM-1（1px 空心字：颜色分层测不出可读性）。

#### 门禁与读数

`check_paint` **109** 项（107 → 109，P0 前置不占项；`skip` 基线 **18 → 20**，P108/P109 也吃 canvas 采集）；
`check_api` 256 项 / 38 段；`moon test` 305；`gate.py` 十道全绿。契约零变化，故不升版。

#### 本段不做

- **ScrollView**（D94 后半）：偏移恒 0 时它与 Column 像素上无从区分；需语料带 scrolled 屏 + 盒表带 `scroll` 字段，
  两条都是契约变更。已另开台账条目（带 `--revisit-if`）；
- **掩码点**：由 Pillow 侧 13a–13c 与 `check_api` 承担，canvas 侧不重复判；
- **caret**：绘制端明确不画（焦点归宿主），判据不该要求一个被有意省略的东西；
- **值编辑**：空态→输入态已有 `login_initial/typed`、`form_initial/typed` 四张专图。

### M2-AL 图表语义编译：把 flint 的思想落到盒表（API 1.33.0）

学自微软 flint-chart（README / 演示站 / 论文 arXiv 2607.20775）。本段回答一个问题：
**图表能不能像其它组件一样，被一种「不靠肉眼」的判据证伪？**

#### 起点读数（先证明缺口在场）

- `probe/lumen-moon/` 没有任何 chart 文件；`assets/render/lumen_canvas.js` 22 个 `case` 里没有图表；
- `check_paint` **109 项**里没有一条与图表有关；
- 语料 12 屏 102 个盒里没有图表元素；`check.mbt:252` 的封闭集是 10 个组件，`Chart` 走 `E1c`；
- 字宽只有保守上界（`layout.mbt:852 intrinsic_text_w`：字数 × 字号），没有逐字符 advance。

#### 核心决断

flint 的链路是 `语义 → 视觉配置 → 后端语法 → 像素`，**在后端语法处交棒**——
它保证「看起来对」，代价是交棒之后没有可判对象。本项目把终点前移一格：

```
flint:  语义 → 视觉配置 → 后端语法 → 像素     (交棒在此)
M2-AL:  语义 → 盒表 → 像素 → 判据            (盒表是唯一真相 / ADR-008)
```

于是图表的每一根柱都是一个**矩形**：既有盒里的算术（`h = floor(plotH·val/vmax)`），
又有屏幕上的像素（`inkH`），两条互不抄袭的路径互相反证。交换条件是「几何必须自己算完」。

三条边界（规格卡 §2）：

- 图表**不进 12 屏语料**（语料是 Lumen 源，图表是数据 spec；解析器与错误码都不同）；
- 图表**不是第 11 个 DSL kind**（`lumen_render` 写 `Chart` 仍被 `E1c` 拒，否则会长成第二个组件体系）；
- 八类元素共用一个 kind + `role`（盒表第 33 字段），不拆八个 kind。

#### 语义规则（编译器，`chart.mbt`）

| 规则 | 内容 |
| :--- | :--- |
| R1 解析 | `x` / `y` 按逗号切、去引号；`y` 必须是整数串 |
| R2 上界 | `vmax = min{1,2,5}×10^k ≥ max(y)`（`nice_ceil`，`v<=0 → 10`） |
| R3 刻度 | 6 条等距（含 0 与 vmax），`y_i = plotTop + plotH·(1 - i/5)` 逐点取整 |
| R4 布局 | `pad_t=26 / pad_b=30 / pad_l=44 / pad_r=12`，画布 360 宽，height ∈ [120, 640]（缺省 220） |
| R5 柱 | `h = floor(plotH·val/vmax)`，**零基线**：柱底恒等于 plot 底；`val=0` 仍产盒（`h=0`） |
| R6 标签 | 槽等分 `slot = plot_w/n`；`step = ceil(最宽标签/ slot)`，只留 `i % step == 0` 的标签 |
| R7 命名 | `c_plot / c_grid_i / c_ly_i / c_axisY / c_axisX / c_bar_i / c_lx_i / c_title` |
| R8 拒绝 | 五种非法（缺 y / 长度不等 / 非整数 / kind 非 Bar / 空数据）→ `boxes=[]` + 一条 `E4` |

#### 仪器改动

- `layout.mbt`：`Box` 加两字段 `role: String`（第 33）、`val: Int`（第 34）；`layout_json` 在 `ld` 后追加；
  7 处 `Box` 字面量补字段（5 处 in `layout.mbt`、2 处 in `scroll.mbt`，均透传）。
- `chart.mbt`（新，约 400 行）：`ch_*` 解析族 + `nice_ceil` + `ch_box`（34 字段全给）+ `chart_boxes`。
- `cmd/api/api.mbt`：`API_VERSION = "1.33.0"`，新增 `lumen_chart(spec) -> String`；`moon.pkg` 的 exports 加名字
  （**否则 js 产物里没有 `globalThis.lumen_chart`，采集直接少一屏**）。
- `canvas_kind.py`：`KINDS` 加 `Chart`；新增 `barSpan`（柱的纵向墨迹跨度）、`bleedOf`（标签溢出盒边）、
  每盒报 `avg`（盒内平均亮度）；per 项补 `x` / `y`（原来越位判据根本没有逻辑坐标）。
- `check_paint.py`：`CHART_SPEC`（8 点，含一个 0 值）+ P110–P114 + `skip` 前缀。
- `check_api.mjs`：`ctrFields` 的唯一来源是契约里的 `array<{...}>`，所以 `role`/`val` 必须写进模板——
  只加散文说明不够（实测：模板没改时 `22f/24f/29i/30h` 四条一起红）。

#### 判据（P110–P114，各防一种假绿）

- **P110** 像素 `inkH ≈ h`（±1.5）+ 盒 `h/plotH ≈ val/vmax`（±0.02）+ 非零柱明显比网格深（`avg` 差 > 20）；
- **P111** 横轴覆盖率 ≥ 0.9 + 每根非零柱 `|bot − plot底| ≤ 1.5`（柱脚漂移时柱高仍可能对）；
- **P112** 6 条网格、间距 ∈ `plotH/5 ± 1`、每条覆盖率 ≥ 0.9；
- **P113** 标签盒区间两两不相交 + `inkWi ≤ w+2` + 盒左右各 6px 内无非底色像素；
- **P114** 索引等步长、首索引 0、盒数 = `ceil(n/step)`、`槽宽×步长 ≥ 标签宽`。

盒层那一半在 `check_api` §39（39a–39l）：`vmax` 是 nice 值、`h = floor(...)`、网格等距、抽稀步长、
E4 五种整份拒、`Chart` 不进 DSL、34 字段、**12 屏语料 `role` 全空 / `val` 全 0**（纯加法的证据）。

#### 变异（`.csiv/mut_mal.py`）

改绘制端 6 例：DAL-1 柱顶抬高 20% / DAL-2 柱脚下移 6 / DAL-3 网格 y 量化到 8px / DAL-4 标签字号 10→14 /
DAL-5 柱色改网格色 / DAL-6 柱圆角 2→0（合法，应仍绿）→ **6/6 符合预期**。
登记 LIM-1（缺省 spec `step=1`，抽稀的非平凡证据只在盒层）、LIM-2（绘制端只有一个 y 来源）、
LIM-3（柱顶超过 4px 时 `barSpan` 的基准点落进柱体，读数退化但判据仍红）。

第一轮 DAL-4／DAL-5 是 **MISS**（判据太松，不是变异写错）：`spanOf` 只在盒内量（出盒在盒内不存在）、
「墨与底色的差」不区分墨是什么色。两条都补在**观测端**：新增 `bleedOf` 与 `avg` 亮度层次。

#### 门禁与读数

`check_paint` **114** 项（109 → 114；`skip` 基线 **20 → 25**）；`check_api` **268** 项（256 → 268，+§39 12 条）；
`moon test` **318**（305 → 318）；契约 **1.33.0** / 34 字段 / 9 导出 / 9 错误码 / 12 屏 / 49 规则；
`sync_api` 副本 `79d4f603a2786105` / 10101135B。

实测读数（`.csiv/_probe_al.json`）：`plot 304×164 vmax=100`；`h=[19,50,45,73,85,62,0,32]`；
`inkH=[20,51,46,74,86,63,1,33]`（恒 +1）；`bot` 全部 190.5（plot 底 190）；
网格 6 条间距 `{32,33}`（plotH/5 = 32）；标签 8 个最大宽 20、槽 38 → `step=1`。

#### 本段不做

- **Line / Area / Pie**：`kind` 枚举先只开 `Bar`。多条线要处理「重叠谁在上」，是另一个判据族；
- **主题 / 颜色配置**：色板仍是绘制端的常量，判据只判「层次」（柱比网格深），不判具体色值；
- **交互**（hover / 点击柱）：`lumen_chart` 没有 state 入参，盒里也没有 `handler`——图表不可点这条在契约里
  由 `dispatchRules` 仍 49 条守着；
- **Pillow 侧图表后端**：本段只做 canvas 侧像素与盒层算术，Pillow 侧仍是柱子之外的图形；
- **真实数据源**：spec 是字符串，读文件 / 读库不在本段。

### M2-AM 图表的多样本采集与抽稀的像素证据（API 不升版，仍 1.33.0）

关台账 #136。M2-AL 留下的那句话是：「抽稀有两层证据、没有一层完整」——
盒层 `check_api` 39f 用 12 点 spec 验了 `step = 2` 的算术，像素层 P114 的样本却是
8 个两字标签（槽 38 > 标签 20）→ `step = 1`，**只验了「一个都不抽」的平凡情形**。

#### 起点读数

- `tools/canvas_kind.py`：`collect(chart_spec=<str>)`，探针页里 `const CHART_SPEC = %s`——只装一个样本；
- 缺省样本 `slot = 304/8 = 38`、`lw = 2×10 = 20` → `step = ceil(20/38) = 1`；
- P114 因此只判「盒数 = `ceil(8/1)` = 8」与「步长 1」，两条在 `step=1` 下都平凡成立；
- 抽稀的像素后果（屏幕上真的只剩 6 个标签、这 6 个各自对准自己那根柱）无人验。

#### 核心决断

抽稀是图表编译里**唯一会改变元素数量**的规则，所以它的坏法与其它规则不同：
不是「位置偏了」，而是「该少的没少」或「少的不是该少的那些」。
后者在数量上完全隐形——6 个标签、都不溢出、互不相交、数量正好 `ceil(12/2)`，
**每一个条件都成立**，而六个标签全对着隔壁的柱（MAM-2 实测）。所以判据必须多一层**映射**。

四条决断（规格卡 §2）：

| # | 决断 | 弃案 |
| :--- | :--- | :--- |
| D1 | `chart_spec` 接受 str 或 list：单值仍 `CHART`，多值 `CHART` / `CHART2` / … | 把缺省样本换成 12 点——P110–P114 的读数会全部作废 |
| D2 | 第二屏 12 点、混 2/3 字标签（槽 25、最宽 30 → `step = 2`、6 个标签） | 用更长标签做 `step = 3`——12 点只剩 4 个标签，样本太薄 |
| D3 | 新判据 P115 判三件事，落成五个分项 a–e | 只判「标签少了」——那在盒层已是 39f，像素层再判一遍没有新信息 |
| D4 | 变异改**编译器**（`chart.mbt`）而非绘制端 | 绘制端没有「抽稀」这个概念，它只画盒表给的盒——在那里做不出这个坏法 |

#### 采集改动（`tools/canvas_kind.py`）

- `_norm_specs()`：str → 单元素 list，list → 过滤空值；探针页生成 `const CHART_SPECS = [...]`，
  逐项 `screens.push({tag: 'CHART' + (i ? i + 1 : '')})`——**第一屏仍叫 `CHART`**，P110–P114 一行不改；
- `collect()` 的屏数底线从 `11` 抬到 `11 + n_chart`：原来 `< 11` 是宽松底线（12 语料少一屏也会过），
  多图表时它会让「少一屏」被放过。**期望值必须跟着样本数走**。

#### P115（第二屏 `CHART2`）

| 分项 | 判据 | 防的坏法 |
| :--- | :--- | :--- |
| a | `bar` 盒数 = 12 | 抽稀顺手把柱也抽了 |
| b | `labelX` 盒数 = 6 = `ceil(12/2)` | 没抽 / 抽多 / 抽少 |
| c | 墨在自己盒里（`inkWi ≤ w+2` 且 `bl = br = 0`） | 槽变窄而字号没变 → 墨溢出 |
| d | 相邻标签区间不相交 | 抽了但抽得不够 |
| e | 第 k 个标签的 x 中心 = 第 `k·step` 根柱的 x 中心（±2） | **索引错位**——a–d 全绿也会中的那一种 |

e 是本段全部：它是「抽稀抽对了没有」在像素层唯一可判、且不能由数量推出的事。

#### 变异（`.csiv/mut_mam.py`，改 `chart.mbt`）

| 用例 | 改法 | 读数 | 结论 |
| :--- | :--- | :--- | :--- |
| MAM-1 | `} else if lw <= slot {` → `} else if true {`（`step` 恒 1） | 柱 12/12、标签 12/6、出盒 12、相交 1、错位 11 | 只红 P115 |
| MAM-2 | `cx` 整体再加一个 `slot`（互不相交、每个对到隔壁柱） | 柱 12/12、标签 6/6、出盒 0、相交 0、错位 6（偏移恒 24.5） | 只红 P115 |
| MAM-3 | 柱宽 `slot*6/10` → `slot*5/10`（合法） | 六条全绿（偏移恒 0.0） | 不误红 |

每例都要 `moon build --target js --release` + `sync_api.py --apply`（改 `.mbt` 不重建就是对着旧副本判绿，
M2-AJ 的 D96 已把这条钉成 P0 前置），末尾复验 `sync_api --check` 报 `fresh`。

MAM-1 同时红 b/c/d 是**同向连带**：12 个 30px 标签排在 25px 槽里必然交叠，
「数量不对」必然伴随「盒内有别人的墨」。根因一个，三条分项从三个角度拍到同一件事。
MAM-2 特意取「整体平移」而非「把标签序号当柱序号用」：后者让 6 个标签挤在前半、同样连带 d，
分不清是哪条抓到的；整体平移只动 e，**这一条才是「e 真的在盯对齐」的证据**。

三条 LIM：

- LIM-1 P115 只判结果、不复算 `step`（重算就是在判据里复制被测实现，`step` 由 39f 与 P114 钉）；
- LIM-2 `12` 与 `6` 是样本性质，写在同处并互相推出（`ceil(12/2)`），改样本必须同时改两项；
- LIM-3 MAM-2 的平移在盒表里完全合法（`x` 变、`w` 不变、不越界），盒层没有任何判据能抓到它——
  **索引错位是盒层不可见、像素层可见**的一类坏法。

#### 实测读数（`.csiv/_probe_am.json`）

| 屏 | `plot` | 柱 | 标签 | 中线 x | 对柱偏移 |
| :--- | :--- | ---: | ---: | :--- | :--- |
| `CHART` | 304×164，`vmax=100` | 8（含 1 个 0 值） | 8（槽 38、最宽 20 → `step=1`） | — | — |
| `CHART2` | 304×164，`vmax=100` | 12 | 6（槽 25、最宽 30 → `step=2`） | 56 / 106 / 156 / 206 / 256 / 306 | 恒 0.5 |

那 0.5 不是噪声，是 `slot / 2` **整数截断**的代价：标签中心取 `+12`（真值 12.5），
柱盒 `44 + 25i + (25−15)/2` 加半个柱宽 7.5 得 12.5。MAM-3 把柱宽改成 10 之后
`(25−10)/2 = 7`（真值 7.5 被截）＋ 5 = 12，恰与标签相同，偏移变 `0.0`——
**这个随柱宽奇偶摆动的小数，就是「容差不能定 0」的实证**。

#### 本段不做

- `step ≥ 3` 的样本（D2：12 点里只剩 4 个标签，太薄）；
- 多屏之间的主题一致性（图表只有一种色板，无对照可判）；
- `Line` / `Area`：下一段的事——多条线要处理「谁压谁」，是另一个判据族；
- 绘制端的字号读 `b.size`：`labelX` 现在写死 10px，这本身是个小缺口（MAM-3 原设计因此不可达），
  但它属于「声明了没人读」那一族（E108），留给后续段。

### M2-AN Markdown 与 Mermaid 进 Lumen：两个「源文本 → 盒表」编译器（API 1.34.0）

M2-AL/AM 证明了一件事：只要把语义**编译成一个可判的盒表**，像素层就能对着盒表量。
那套办法对结构化的 `chart_spec` 好使，对自由文本呢？Markdown 与 Mermaid 就是自由文本里
最常被塞进 UI 的两门语言——它们没有 JSON 那样的字段可缺，只有「这段算不算一个块」这种
没有权威答案的问题。

#### 起点读数

- 项目里没有任何文本解析代码：`parse.mbt` 是 DSL 页面解析，不认识 `#`、`**`、`graph TD`；
- canvas 绘制端只认 9 个 kind（`Text` / `Button` / `TextField` / `Tabs` / `ScrollView` / `Chart` / 容器 / …），
  多行、多段、带行内样式的文字没有承载它的 kind；
- `canvas_kind.py` 的观测口径是「一盒一量」（`avg` / `inkWi` / `vspan`），对 1px 线、3px 竖条、8×8 圆点、三角箭头全是空的。

#### 核心决断（规格卡 §2，六条）

| # | 决断 | 弃案 |
| :--- | :--- | :--- |
| D1 | 两个**独立入口** `lumen_markdown(src)` / `lumen_mermaid(src)`，不开 DSL kind | 开 `Rich` 页面 kind——页面能写 Markdown 就得管「页面里的 Markdown 能不能嵌套页面」，问题立刻发散 |
| D2 | 一个新 canvas kind **`Rich`** + `role` 前缀（`md_*` / `mm_*`） | 拆成 `Markdown` / `Mermaid` 两个 kind——观测口径完全一样，拆开只多一轮采集，判据不多读一个量 |
| D3 | Markdown 只做块级 6 类 + 行内 3 种，折行按「字数 × 字号」（E107 同口径） | 完整 CommonMark——表格/脚注/嵌套列表各有各的边界，本段不做 |
| D4 | Mermaid 只做 **flowchart 竖向**（4 形状 / 3 边 / 可带 `\|标签\|`）；`graph LR` 整份拒 | `graph LR` 转置布局（见 §6.1 B1） |
| D5 | 边只能正交折线（竖—横—竖） | 斜线/曲线——盒是轴对齐矩形，斜线在盒表里没有表示 |
| D6 | 非法输入整份拒（`boxes: []` + 一条 `E5`） | 出「部分盒 + 警告」 |

D1 与 D2 合起来是一句话：**新的观测口径才值得新 kind，新的输入语言不值得**。`Rich` 的每个盒都是
「一个矩形 + 一段文字 + 一个 role」，与 `Text` 盒在观测上没有区别，唯一的差别是 `role` 决定它怎么被画。

#### 被实测逼出来的五处修正（每处都先「假绿」过一次）

1. **画布盒必须第一个落**。第一版 `md_page`（铺满整页的白底 360×H）在盒表**最后** push，
   把前面画好的字全盖掉 → MD 屏读数恒 `avg = 255` / `vspan = 0` / `inkWi = None`。屏是「干净的」，
   干净得什么都没有。修法：内容先攒在 `boxes`，末尾 `let out = [page]` 再 append 内容。
   MM 屏因为 `mm_page` 本来就是第一个 push 的，一直正常——**同一文件里两种顺序，正好互证**。T14 钉这条。
2. **`cornerOf` 的方向反了**。第一版用 `inkIn` 量圆点四角，而 `inkIn` 以**盒内众数**为底色；
   8×8 圆点几乎全墨 → 众数就是墨色 → 量出来的是「白占比」，读到 0.736 看着像「有墨」，其实是「四角是白」。
   改成 `cornerWhite`：不取参照色，按绝对亮度 `WHITE_L = 250` 分白/非白。圆点 `0.264`、方形 `≈ 0`。
3. **`dark` 是必需的观测**。P119 要判「代码块的字比底深 20+」，而 `avg` 把字与底混在一起
   （240 vs 242.3，差 2.3），判据在这里只能拍阈值。改 `darkMin(b,1)` 读到真字色 67，差 175。
4. **MM 缺省样本第一版「每层一个节点」→ 等分规则不可达**。原样本 `A→B→C→D` + `C-.->E` + `D---E`
   得到 5 层、每层 1 个节点，R4 的「同层 m 节点按 328/m 等分」永远跑不到（M2-AM 的同一课：
   不可达分支和没写一样）。换样本为 6 节点 4 层：`A[开始]-->B(处理)` / `B-->C{判断}` /
   `C-->|是|D((结束))` / `C-.->E[异常]` / `B-->F[旁路]` / `F---D`，第 2、3 层各 2 节点（slot 164）。
5. **`---` 无箭头边的竖段停错了位置**。原 `stop = ty - 8` 对所有边都留 8px，无箭头边与节点之间空一段。
   改为 `let stop = if ea[ei] { ty - 8 } else { ty }`，P122 正好判「端点贴合」的两档。

另有两处 API 语义被单测逼出来：`rt_inline` 对**未闭合标记原样保留**（`**abc` 输出 `"**abc"`，
第一版做成「开粗体 + abc」，T2 抓出 `"abc" != "**abc"`）；wbtest T12 的 `toTop` 计数改为「按竖段而非按段 × 节点」
（同层两节点共享 y 会把一个竖段计成 2）。

#### 编译器要点（`rich.mbt`，约 660 行）

原语：`rt_trim` / `rt_starts`（**逐字节**前缀判断，CJK 首字节恒 ≥ 0xC0 不会误判）/ `rt_drop` /
`rt_find`（字节级查找，不用 `String::find`——其返回索引的字符/字节语义随版本变）/ `rt_count` / `rt_chars` / `rt_join`。

Markdown 常量：画布 360、`pad = 16`、`avail = 328`、`lh = 22`；标题字号 `[24,20,17,15,13,12]`、`wt = 600`、
盒高 `size + 10`；代码块行距 18、内边距 8、底 `n×18+16`；圆点 8×8 在 `x = 16`、文本 `x = 30` 宽 314；
引用竖条 3px 在 `x = 16`、文本 `x = 27` 宽 317；hr 1px 宽 328；画布高 `max(y + 16, 120)`。

Mermaid 常量：`nh = 34`、`gap = 36`（层距恒 70）、`dist = 24`、节点宽 `min(tw + 24, slot − 8)` 下限 **40**、
内容宽 328；R3 分层用最长路径松弛 n 轮（环也收敛）；边 `mid = (sy + stop)/2`、`|dx| < 2` 只画一段竖线；
箭头盒 `(tx − 4, ty − 8, 8, 8)`；边标签 `w = 字数 × 12 + 8`、`y = mid − 16`。

#### 三层判据

**盒层 `check_api` §40（40a–40k，11 条）**：40a 版本同源 / 40b 契约 11 导出且实现上可调 / 40c `Rich` 被 `E1c` 拒
（**不开 DSL kind** 的证据）/ 40d 盒仍 34 字段、末 `role`+`val` 且 `val` 恒 0 / 40e MD 屏 15 盒 role 计数
`{md_page:1, md_h:2, md_p:6, md_bullet:1, md_ord:1, md_quote_bar:1, md_code_block:1, md_code_line:1, md_hr:1}` /
40f 折行 30 字 → 23 字(322) + 7 字(98)、行距 22 / 40g 标题 24/34、20/30 且 `wt=600` / 40h 4 层 y `16/86/156/226`、
同层两节点相差 164 / 40i 箭头 5 条「竖段底 = 箭头顶、箭头底 = 目标顶」+ 无箭头边 1 条画到顶 /
40j 六种非法源整份拒 `E5` / 40k `role` 两族互斥、`kind` 全 `Rich`。**268 → 279 项全 PASS**。

**像素层 P116–P124（`check_paint`，9 条）**：

| 判据 | 判什么 | 实测读数 |
| :--- | :--- | :--- |
| P116 | md 标题三级字号与墨高单调、盒高 − 字号恒 10 | `[24,20,17]`、`[10,10,10]`、墨高 `[23.5,20,17]`、最暗 `[27,27,27]` |
| P117 | 圆点是圆的：四角白占比 > 0.05、`ink ≈ 1` | `ink [0.852]`、四角白 `[0.264]` |
| P118 | 引用竖条 `x=16 w=3` 且不压字 | 覆盖 `1`、正文留白 `8` |
| P119 | 代码块：底浅于字 20+、每行满覆盖 | 底 `242.3`、字最暗 `67`、行覆盖 `1` |
| P120 | 分隔线 `h=1 w=328` 满覆盖、位置在最后 | 覆盖 `1`、最后 True |
| P121 | 每个 `mm_node` 内部都落着一个文本盒 | 6 节点 6 字、出框 0、偏心 0、无墨 0 |
| P122 | 边端点贴节点（带箭头留 8、不带箭头贴顶） | 竖段 10、端点不贴 0、线不连续 0、横段 4 |
| P123 | 箭头朝上：盒内上三角墨宽 > 下三角、中心对准目标 | 5 个、方向错 0、错位 0、上 `[3,3,3,3,3]` 下 `[8,8,8,8,8]` |
| P124 | 同层 y 全等、层距恒 70 | 4 层 `[16,86,156,226]`、层距 `[70,70,70]`、每层 `[1,1,2,2]` |

**TOTAL 124 项、红 0、skip 0。**

**单测 `m2an_wbtest.mbt`（14 例）**：T1 字节原语 / T2 行内三标记与未闭合保留 / T3 折行 / T4 块分类
（含 `#a` 不是标题、`--` 不是分隔线两个边界）/ T5 15 盒 / T6 六级表 + 盒高 / T7 折行真折 / T8 md 空源 `E5` /
T9 节点四形状（`(( ))` 必须先于 `( )` 判）/ T10 边标签剥离（单个 `|` 不算）/ T11 层次 / T12 边三段 /
T13 mm 五种非法 / T14 画布盒必须第一个。**moon test 318 → 332 全过。**

#### 变异（`.csiv/mut_man.py`，6 例 6/6）

| 用例 | 改法 | 读数 | 结论 |
| :--- | :--- | :--- | :--- |
| MAN-1 | `rt_hsize` 全返回 14（编译器） | 三级 `[14,14,14]`、墨高 `[14,14,14]` | 只红 P116 |
| MAN-2 | 圆点 `rr` → `fillRect`（绘制端） | 四角白 `0.264 → 0`、`ink [1]` | 只红 P117 |
| MAN-3 | 代码块底板不画（绘制端） | 底 `242.3 → 253`、行覆盖 `0.026` | 只红 P119 |
| MAN-4 | 三角三点上下翻转（绘制端） | 上 `[8,8,8,8,8]`、下 `[3,8,8,8,8]` | 只红 P123 |
| MAN-5 | `gap 36 → 20`（编译器） | 层 y `[16,70,124,178]`、层距 `[54,54,54]` | 只红 P124 |
| MAN-6 | `md_link` 改正文色（**合法**） | 全绿 | 不误红 |

MAN-1 / MAN-5 改 `rich.mbt`，每例都要 `moon build --target js --release` + `sync_api.py --apply`
（不重建就是对着旧副本判绿，D96 已把这条钉成 P0 前置）；其余四例只改绘制端，不必重建。
脚本对每例断言 **「恰好红这一条」**——多红一条也算失败，否则变异会顺带踩坏别的量而没人看得出来。

变异首次跑出来的读数里有个细节值得记：MAN-4 的「下」是 `[3,8,8,8,8]` 而不是全 8——
第一个箭头翻转后，尖端落在盒底、最宽处在盒顶，下 1/3 的连续墨宽变成 3。**判据不是「有没有红」，
是「红在哪一档」**。

#### 本段不做

- 完整 CommonMark（表格 / 脚注 / 嵌套列表 / setext / 引用嵌套）；
- Mermaid 的 sequence / gantt / class / state；
- 斜线与曲线边（D5）；
- Markdown 图片语法（`![]()` 要外部资源，盒表里没有资源字段）；
- 真超链接：`md_link` 只上色，不产出 `on_tap`，`dispatchRules` 仍 49（MAN-6 正是判「上不上色」不算破坏）；
- `graph LR` 的独立横向布局（B1）；
- Pillow 侧 Markdown / Mermaid 替身（canvas 与 Pillow 现在是两份绘制端，替身要一起改才等价）。

### M2-AO agent 交付面：MCP / Skills / RAG / Rules（API 不升版，仍 1.34.0）

**这一段的起点是一句反问**：项目已经有 11 个纯函数导出、49 份规格卡、113 条判据、34 字段盒表，
**agent 一个都拿不到**。一个 agent 想画一张图，它得自己读 4800 行设计概要，或者猜。

**六条决断**（详见 `docs/规格卡-M2-AO-agent-delivery.md`）：一个 stdio MCP server 而不是五个；
五个工具只转调编译产物，一行解析都不重写；RAG 用 BM25 + 中文二元组 + 受控术语表而不是向量；
Rules 是生成物、每条带 source；知识库分策展层（讲为什么）与派生层（讲做了什么）；
判据独立成第 11 道门禁。

#### 接线（`agent/mcp/server.mjs`，约 240 行）

- `vm.runInThisContext` 加载 `api.js`，从 `globalThis` 取 `lumen_*`，并校验
  `lumen_version() === contract.apiVersion`——**不等就拒绝服务**（不写兼容层）。
- 五个工具：`lumen_compile` / `lumen_compile_markdown` / `lumen_compile_mermaid` /
  `lumen_compile_chart` / `lumen_lookup`；前四个返回同一形状 `{apiVersion, boxes, diags}`。
- 协议：`initialize`（回显客户端 `protocolVersion`，缺省 `2025-06-18`）/ `ping` /
  `tools/list` / `tools/call`；`notifications/*` 不回包；行分隔 JSON-RPC，错误码
  -32700 / -32601 / -32602。
- **一条口径**：源文本非法是数据面失败（`diags` 有 `E5`/`E4`、`boxes` 空、**不设** `isError`）；
  `isError` 只留给环境坏（产物缺失 / 版本不符 / 索引缺失）。

#### 判据读数（`check_agent.py`，11 项全绿）

| 项 | 读数 |
| :--- | :--- |
| A1 握手 | `protocolVersion 2025-06-18` + `serverInfo.version 1.34.0` + `capabilities.tools` |
| A2 清单 | 5 个工具，`required` 恰好等于真入参（source×3 / spec / query） |
| A3 页面面 | 与直调 oracle **逐盒 id 序列相同**（10 盒，01_login） |
| A4 Markdown | 22 盒，`boxes[0].role = md_page`，`kind` 全 `Rich` |
| A5 Mermaid | 33 盒，`mm_node_rect` 恰 3 个 |
| A6 图表 | `bar` 8 + `labelX` 8（总盒 32，**不判总数**） |
| A7 非法源 | mermaid `flowchart TD` → `E5`；图表 x/y 不等 → `E4`；两者 `isError` 均未设 |
| A8 rules | 字段 34 / 导出 11 / 错误码 10 / 规则 15（must 8），每条 source 可解析 |
| A9a 覆盖 | 49 份规格卡 / 40 条判据 / 14 块策展，共 **468 块** |
| A9b 检索 | **10/10**（首位命中且 top3 里有非术语块） |
| A10 Skill | 5 个路径 / 5 个工具名 / 2 个判据编号，全部存在 |

#### 变异（`.csiv/mut_mao.py`，6 例 6/6）

| 用例 | 改法 | 期望 | 实测 |
| :--- | :--- | :--- | :--- |
| MAO-1 | 工具 schema `required: ['source']` → `[]` | A2 红 | `exit=3 red=A2` |
| MAO-2 | markdown 只回前 15 盒 | A4 红 | `exit=3 red=A4` |
| MAO-3 | mermaid 遇 `E5` 抛异常 | A7 红 | `exit=3 red=A7` |
| MAO-4 | `rules.boxFields` 少一个字段 | A8 红 | `exit=3 red=A8` |
| MAO-5 | kb 去掉全部 `judge` 块 | A9 红 | `exit=3 red=A9` |
| MAO-6 | `k` 上限 20 → 25（**合法**） | 全绿 | `exit=0` |

脚本对每例先备份、跑判据、**再还原**，最后复跑一次判据证明还原干净（`restore-check: exit=0`）。

#### 这一段自己被撞红的七次（B1–B7，见规格卡 §6.1）

值得单独记两条，因为它们是「判据先被判」的实例：

1. **A2 太松**（B4）。原文只要求 `required ⊆ properties`，于是 `required: []` 也绿——
   宿主因此不知道必填什么。变异 MAO-1 正是从这个缝里过去的。**判据被变异抓红，才改判据**，
   不是先想到了再改。
2. **图表 spec 不是 JSON**（B2 + 知识错）。`chart_boxes` 只认 `scan_fields` 抽出来的
   `kind/x/y/title/height`，`kind` 必须 `Bar`，`vmax` 根本不是输入（`nice_ceil(max)` 自动算）。
   而 `agent/kb/authoring.md` 与工具描述当时都写着 JSON `{kind,values,labels,vmax}`——
   **错知识比缺知识更危险**：缺知识 agent 会去查，错知识 agent 会照着写然后全红。
   修的是知识本身（`authoring.md` 整段重写、工具描述重写），并把这条写成 B2。

检索从 2/10 到 10/10 走的也不是「调期望」，而是两件机制（B6）：**受控术语表**
（`agent/kb/terms.json` 23 条，术语→别名→定义→相关块）+ **标题命中加成**（`0.6×idf`）
+ **术语块一跳展开**（首位是 `term:` 时按 `refs` 把它指的块拉到后面）。
防伪同时加进判据：A9b 要求 **top3 里必须有一个非 `term` 的期望块**——
否则把答案抄进词表就能全绿，那判的是抄写不是检索。

#### 本段不做

- HTTP / SSE 传输（stdio 是 MCP 的通用形态；HTTP 要在宿主侧另配鉴权与端口）；
- 向量检索与 rerank（要模型与网络，判据会退化成「模型好不好」，不可复算）；
- 写入类工具（MCP 只读：编译与检索，不改仓库文件）；
- 多语言 Skill（中文一份，与项目文档同语）；
- 把 `design/` 全量塞进索引（只切 `## §`、`### E`、`## ` 三级标题，避免「一段一块」把上下文打满）。

### M2-AP

滚动偏移的可观测性（关台账 #9）。**契约零变化、语料零变化**。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | `m2ap_wbtest.mbt` | S05 位移 Δ=68（容器不动）/ S06 钳位上界 68（999→68、负→0、脏 id 丢弃）/ S07 可见性三档（0、28、68）/ S08 clip 恒指 `feed`（含偏移 0）/ S09 偏移 0 ≡ 空表 |
| 盒 | `tools/check_api.mjs` §41 | 41a 位移 / 41b 钳位回显 / 41c 可见性翻转 / 41d clip 链 / 41e 回顶等价 |
| 像素 | `tools/canvas_kind.py` + `check_paint.py` P125 | a 上沿带零墨（无偏移同带 0.033 作反向证据）/ b 搬进来的还在画（f3 0.036↔0.036、f6 cov 0→ink 0.036）/ c 钳位两态同画 |

两条要记住的：

1. **`apply_scroll` 是裁剪的唯一入口**。`layout_screen` 只算几何（`vis` 全 true、`clip` 全空），
   即使偏移全 0 也要过 `apply_scroll`（`cmd/web/main.mbt` 早就是这么写的）。
   拿裸输出判 `vis`/`clip` 是本段 B1/B2 两条红判据的成因。
2. **`cov` 不是像素证据**。它是「盒 ∩ clip / 盒」的算术，绘制层完全不裁剪时照样是 0。
   滚动的像素证据只有「上沿以上没有墨」与「搬进来的元素墨占比与无偏移同量级」。

复现：`python ../..\tools\check_paint.py`（P125 三条）｜`node ../../tools/check_api.mjs`（§41）
｜`python ../../.csiv/mut_map.py`（6/6）。

### M2-AQ

嵌套滚动的多层裁剪（收 E115 的 LIM-1）。**契约零变化、语料零变化**——缺陷不在盒表，在两个绘制后端。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | `m2aq_wbtest.mbt` | S10 复合偏移相加（108 → 48/60/0，容器不动）/ S11 钳位独立（148 / 64，t1 = −200）/ S12 逐层 vis（both 时 t2 false、off 时 t3 false）/ S13 clip 单值最内层 + `0,0` ≡ 空表 |
| 盒 | `tools/check_api.mjs` §42 | 42a 复合偏移 / 42b 钳位独立（同超限回显 `outer:148,inner:64`）/ 42c 逐层 vis / 42d clip 单值 / 42e 回顶等价 |
| 像素 | `tools/canvas_kind.py`（`collect(nest_spec=…)`）+ `check_paint.py` P126/P127 | a 外层视口之上零墨 / b 两侧都取（12..24 = 0.0342、0..12 = 0、对照 0.0463）/ c 单层内滚不恒零 / P127 Pillow 同裁 |

三条要记住的：

1. **`clip` 只记最近一层是对的，缺的那层沿 `parent` 上溯**。两个后端都改成逐层求交；
   轴对齐矩形的交集仍是矩形，所以仍然只 `clip()` 一次（不引入嵌套 save/restore）。
2. **两个后端各判一次**。只判 canvas 时 `paint_layout.py` 保持单层也全绿——
   那不是「判据通过」，是「判据没看那边」。AQ-2 专门证明这条：它只红 P127。
3. **恒值读数是假判据**。「内层视口下沿」在现有样本里不可测（ListTile 墨带只 4px 高、
   下方被同 x 的 o1 覆盖），试 `inner:22/24/28/32` 四档都是 0，撤掉并记 LIM-3；
   Pillow 侧同理（墨密度 0.0035）。留着就是「看着有两层、实际只咬一层」。

复现：`python ../../tools/check_paint.py`（P126/P127 四条）｜`node ../../tools/check_api.mjs`（§42）
｜`python ../../.csiv/mut_aq.py`（6/6）。

### M2-AR

`ScrollView.scrollbar` 从死声明到真落地（收 E116 的 LIM-2）。**契约 1.34.0 → 1.35.0**：`renderShape.boxes`
34 → **37**（末尾 `bar` / `barY` / `barH`）。语料零变化。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | `scroll.mbt` + `m2ar_wbtest.mbt` | `half_up` / `BAR_MIN=24` / `bar_geometry` / `with_bar`；S14 缺省即 auto（63）/ S15 偏移推条（0·14·29）/ S16 满格 57 且**库层不钳位**（999 → 527 是反向证据）/ S17 不超与 Hidden 都不画 / S18 样式只换样式 + 小视口钳回 20 |
| 盒 | `tools/check_api.mjs` §43 | a 缺省即 auto（168）/ b 偏移推条（52）/ c 钳位对条生效（999≡68）/ d 内容不超不画 / e Hidden 不画 / f 样式三态几何相同 / g 单调且落在视口内（0·14·29·57）/ h 其余盒全默认 |
| 像素 | `tools/canvas_kind.py`（`bars`）+ `check_paint.py` P128/P129 | a 条随偏移（顶 12 / 69）/ b 两条不画（`cov` 0）/ c 宽与右边距（左 340 / 右 344）/ d `Thin` 宽 3 / P129 Pillow 同盒表同判（12.0 / 69.0，逐值相同） |
| 绘制 | `assets\render\lumen_canvas.js` `overlayBars` + `tools\paint_layout.py` `paint_bar_overlay` | 直角矩形、宽按 `bar` 三档、距视口右内边 4、色 `#94a3b8`、画在所有盒之后、走视口裁剪 |

三条要记住的：

1. **先证「声明被消费」再谈判据**。`scrollbar:` 五种写法在 1.34.0 里盒表**逐字节相同**——
   字段本身不存在，两个后端也不画。这是 D95/E91 家族最隐蔽的一例（E117）。
2. **像素判据要按「专属色」判，不能按「非白」判**。`10_feed` 的 ListTile 分隔线 `(229,231,235)`
   就在同一条竖带里：按墨读到顶 **78**、按条色读到顶 **128**，差 **50 像素**。
3. **钳位只有一个真源，判据要把「没有第二个」也判出来**。`apply_scroll` 是纯函数不钳位，
   钳位在 `parse_state`；S16 的一半就是这条反向证据。

复现：`node ../../tools/check_api.mjs`（§43 八条）｜`python ../../tools/check_paint.py`（P128/P129 五条）
｜`python ../../.csiv/mut_bar.py`（6/6）｜`moon test`（S14–S18）。

### M2-AS

收 M2-AR 留下的两条可信基（LIM-4/LIM-5）。**契约零变化**（1.35.0 / 37 字段 / 12 屏语料），
**库层零改动**（`moon test` 346 逐值不变）——本段全部产出是「让已有几何被读到」。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | （无） | S14–S18 已覆盖两支：S18 就是 `BAR_MIN` 被抬到 24 之后钳回 20 的库层证据；本段不新增库层用例 |
| 盒 | （无） | 几何与字段都没变，§43 a–h 与 297 项逐值不动（这是 D1 的证明） |
| 像素 | `tools/canvas_kind.py`（`bars.spill`）+ `check_paint.py` P130a/P130b | `BARMIN`（h=20）顶 12 / 底 32（= 视口高）且盒外零条色；`BARSTYLE` 同屏 thin(3) / rounded(6)，右缘同 344 |
| 变异 | `.csiv/mut_bar.py` BAR-7 / BAR-8 | BAR-7 删「钳回 vh」→ `spill` **0.1111**、盒内 `bot` 仍 32；BAR-8 rounded 宽改 4 → 宽 3 / 4 |

三条要记住的：

1. **盒内读数看不见盒外**。`bot` 在「刚好填满」与「溢出」两种情况下读数完全相同——
   要判「不溢出」必须另读一段盒外（`spill`，盒下沿以下 12 逻辑像素）。这是 E118 的由来。
2. **样本要挑在边界上，让两支同时执行**。h=20 这一个样本同时压在「抬到 24」和「24 > 20」
   两个条件上，改任一支都必然改到它的像素；两个样本各咬一支反而更容易糊弄。
3. **布局能力先实测再设计样本**。`Row` 里第二个 `ScrollView` 宽 **0**（第一个吃满主轴），
   并排方案不成立；纵向堆叠后 x/w 相同、右缘对齐，「左缘差 = 宽度差」反而更直接。

复现：`python ../../tools/check_paint.py`（P130 两条）｜`python ../../.csiv/mut_bar.py`（8/8）
｜`node ../../.csiv/_probe_as.mjs`（语料 ScrollView 分布）｜`node ../../.csiv/_probe_as3.mjs`（BARSTYLE 盒表）。

### M2-AT

收 M2-AR 留的最后一条限制（LIM-6：条与分隔线同带）。**契约零变化**（1.35.0 / 37 字段）、
**库层零改动**（`moon test` 346）——产出是观测器的一层**行级颜色分类**。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | （无） | 条长与视觉无关，`rowsBoth` 随条长变（BAR-1 实测 3 → 0），属观测层的事 |
| 盒 | （无） | 第三色不进盒：它是渲染事实，不是布局契约 |
| 像素 | `tools/canvas_kind.py`（`bars.third`）+ `check_paint.py` P131/P132 | `BARTILE`：`third` 96 像素 rgb `(229,231,235)`、y 起 75（条底 62）、`rowsBoth` 0、条 12..62 = `barH` 50；`10_feed`：`third` 144 像素、`rowsBoth` **3**（对照） |
| 变异 | `.csiv/mut_bar.py` BAR-9 / BAR-10 | BAR-9 容差 ±6→±90：`third` 塌 0、条 `bot` 62→140（污染方向）；BAR-10 近白 240→200：`third` 96→0、条读数不变（失明方向） |

三条要记住的：

1. **「有多少」和「是什么」是两个读数**。`cov` 报覆盖率，带里有第二种颜色它也是同一个数；
   要判「带里有什么」必须按颜色分类。
2. **判「分离」必须带一个不分离的对照**。`10_feed` 的分隔线横跨整宽、与条共行 3 行——
   它是最不干净的那一个，正好当 P132 的对照；只判 `BARTILE` 的 0 会得到一条永远为真的判据。
3. **阈值是判据的一部分**。「近白」取 240 时分隔线 `(229,231,235)` 是第三色，取 200 时它就是底；
   240 与底色 248 只差 8，是这条判据最脆的地方（规格卡 §7 的 LIM-8）。

复现：`python ../../.csiv/_probe_at.py`（五个面的 `third` 分布）｜`python ../../tools/check_paint.py`（P131/P132）
｜`python ../../.csiv/mut_bar.py`（10/10）。

### M2-AU

收 E116 的最后一条限制（LIM-3：内层视口下沿没有像素证据）。**契约零变化**（1.35.0 / 37 字段）、
**库层零改动**（`moon test` 346）——产出只有两样：一个**新样本** `NEST_LONG` 与两条判据。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | （无） | 逐层裁剪早就在 M2-AQ 实现完了，本段是补证据 |
| 盒 | （无） | 内层视口 `12..72` 由布局核定；`n1..n20` 从 12 起每 19 一行（内容 380 > 视口 60） |
| 像素 | `tools/check_paint.py` 的 `NEST_LONG` + P134/P135 | canvas：内部 `16..28` **0.0316**、下沿 `76..88` **0**；Pillow：原盒表下沿 **0.0000**、`clip` 由 `inner` 改指 `outer` 后 **0.0238** |
| 变异 | `.csiv/mut_bar.py` BAR-11 / BAR-12 | BAR-11 本层矩形不收下界 → P134 红 0.0153（上界仍收，P126 全绿）；BAR-12 拿父层当最近裁剪 → P135 红 0.0238 且 P127 红 0.0111 |

三条要记住的：

1. **「恒 0」要先问样本，再问阈值**。M2-AQ 的内层内容只到 156、视口 92，下沿以下本来没东西；
   读 0 是「空」不是「裁住了」。内容长过视口（380 > 60）之后，同一把刀才读得出 0 与 0.0238 两个值。
2. **反事实对照可以写进判据**。P135 用同一份盒表出两张图，只把 `clip` 改指父层，
   于是「原样 ≤0.001 且对照 ≥0.01」自成一组证明——不再依赖变异脚本替它作证。
3. **画布底 8 像素内不作判据**。外层下沿 `136..148` 上「裁住」与「画布截断」读同一个 0，
   撤掉并记 LIM-9；要判某容器下沿，就让它离画布底足够远（本段内层下沿离底 72）。

复现：`python ../../.csiv/_probe_au.py`（canvas 三条 `rawProbes`）｜`python ../../.csiv/_probe_au3.py`
（Pillow 同盒表两图对照）｜`python ../../tools/check_paint.py`（P134/P135）｜`python ../../.csiv/mut_bar.py`（12/12）。

### M2-AV

收 M2-AU 新记的 LIM-9（外层视口下沿）。**契约零变化**（1.35.0 / 37 字段）、**库层零改动**（`moon test` 346）——
产出同 M2-AU：一个新样本 `AV_DIRECT` 与两条判据。起点先读盒表：画布/Pillow 高取 `max(b.y + b.h)`（n20 底 392 → 784px），
不是 root 高 144；136..148 距画布底 244 逻辑像素，LIM-9 的「画布底 8 像素」归因不成立。真正的 0 来自
`NEST_LONG` 外层没有可见越界子盒（内层视口外 n* 全 `vis=false`，可见的 n1..n4 最远到 88）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | （无） | 逐层裁剪早就在 M2-AQ 实现完了；本段是补外层下沿的像素证据 |
| 盒 | （无） | `AV_DIRECT`：outer 12..132；n7 126..145、`vis=true` 跨过 132；n8 145..164、`vis=false`；盒表底 392（H=784px） |
| 像素 | `tools/check_paint.py` 的 `AV_DIRECT` + P136/P137 | canvas：内部 `16..28` **0.0316**、下沿 `136..148` **0**；Pillow：base 下沿 **0.0000**、清 `clip` 对照 **0.0148** |
| 变异 | `.csiv/mut_bar.py` BAR-13 / BAR-14 | BAR-13 只放掉 outer 本层下界 → P136 红（下沿 **0.0068**），P134 仍绿；BAR-14 只放掉 Pillow 的 outer `n*` 裁剪 → P137 红（base 下沿 **0.0148**），P135 仍绿 |

三条要记住的：

1. **「不可判」先核实尺寸口径**。画布/Pillow 高取 `max(b.y+b.h)`，不是 root 高；说「距画布底 N 像素」前先打印 W/H。
2. **外层下沿恒 0 先问有没有可见子盒跨过它**。`vis=false` 的盒不画，清 `clip` 也变不回来——与 E120 同族，这次卡在可见性。
3. **两层下沿各配一条只放掉该层的单层变异**。BAR-13 只动 canvas、只红 P136；BAR-14 只动 Pillow、只红 P137。

复现：`python ../../.csiv/_probe_av.py`（canvas 两带 `rawProbes`）｜`python ../../.csiv/_probe_av2.py`
（Pillow 同盒表两图对照）｜`python ../../tools/check_paint.py`（P136/P137）｜`python ../../.csiv/mut_bar.py`（14/14）。

### M2-AW

R1 拍板（ADR-009）：渲染边界定在盒表——MoonBit 核负责协议/校验/布局/视图状态/命中/事件并产出盒表，
宿主负责像素绘制（Canvas 与 Pillow 为同一盒表契约的两个参考后端）；不自研 MoonBit 像素引擎；
文字宽度用共享保守字宽表，`measureText` 仅作观测验证。**契约零变化**（1.35.0 / 37 字段）、
**代码零改动**（`moon test` 346、`check_api` 297、`check_paint` 144 逐值不变）。

文档：设计概要 §5 ADR-009 + §11 边界 + §13AT；准出判据 E122；立项书补记；`docs/规格卡-M2-AW-render-boundary.md`。

复现：`python ../../tools/gate.py`（11 道全绿）｜`python ../../tools/gen_agent.py --check`。

### M2-AX

收 LIM-7（`bars.spill` 只报有没有溢出、不报溢出多少）。`canvas_kind.py` 的 `bars` 新增 **`overPx`**：
从盒下沿紧邻往下的连续条色行数（上限 24 = `BAR_MIN`，覆盖去掉钳位后的最大可能溢出），遇第一行非条色即停
（不被下方兄弟 ScrollView 的条串味）。新样本 `BARTINY`（`ScrollView height: 8`，正常钳位 `barH=8`）。
`check_paint` 144 → **145**（P138），`SKIP_BASE` 55 → **56**，`mut_bar` 仍 **14/14**（BAR-7 现在同时红 P130a 与 P138）。

BAR-7（去钳位）实测：BARMIN 溢出 4 → `spill 0.1111` / `overPx 4.00`；BARTINY 溢出 16 → 旧 `spill`
饱和到 `0.3333`（与盖满 12px 同值），`overPx 16.00`。契约零变化（1.35.0 / 37 字段）、库层零改动
（`moon test` 346、`check_api` 297 逐值不变）。

复现：`python ../../.csiv/_probe_ax.py`（BARMIN/BARTINY 几何与 `bars`）｜`python ../../tools/check_paint.py`（P138）
｜`python ../../.csiv/mut_bar.py`（14/14）。

### M2-AY

收 LIM-8（近白阈值 240 与底色余量 8）。`canvas_kind.py` 的 `bars` 分类改为**按已知色的距离**：
与条色 `(148,163,184)` 距离 ≤6 判条，与画布纯白底 `(255,255,255)` 距离 ≤3 判底（`BG_RGB` 来自 Canvas 填 `#ffffff`），
其余全是第三色。新样本 `LIGHT`（`ScrollView` 内 `Button enabled:false width:336`，状态 `disabled=b1`）的
disabled 底 `241,245,249` 在旧 `isNear(≥240)` 下漏 1188 像素，新口径读到 third **1356** 像素（rgb `[237,242,247]`）。
`check_paint` 145 → **146**（P139），`SKIP_BASE` 56 → **57**，`mut_bar` 14 → **15/15**（BAR-15 容差 3→14 只红 P139；
BAR-10 容差 3→30 红 P131/P132/P139）。契约零变化（1.35.0 / 37 字段）、库层零改动（`moon test` 346、`check_api` 297 逐值不变）。

复现：`python ../../.csiv/_probe_ay.py`（竖带颜色分布）｜`python ../../tools/check_paint.py`（P139）
｜`python ../../.csiv/mut_bar.py`（15/15）。

### M2-AZ

收 D79（canvas 侧 Tabs 后置层只有调用记账、没有像素判据）。**契约零变化**（1.35.0 / 37 字段 / 12 屏语料）、
**库层零改动**（`moon test` 346）——产出是 `canvas_px.py` 新增的 `overlay` 读数（同一趟 chrome）与两条判据：
`09_tabs` 原样（active=0 → sel=tab_a）与真 `lumen_dispatch` 点 `tab_b` 后的 `t09b`（sel=tab_b）。
P140 读底部 2 逻辑像素带里的指示条：t09 **896/896** px x 12..124、t09b **896/896** px x 124..236、
段外主色 0、y 50..52、基线 1792；P141 读段边界竖带：2 条分隔线 x `[124,236]`、`frac 1.0`（112/112）、`above 0`。
`check_paint` 146 → **148**、`SKIP_BASE` 57 → **59**（S2 屏 9 → **10/10**）、`mut_bar` 15 → **19/19**：
BAR-16 永远第一段（t09 绿、t09b 段外 896、35k 红）、BAR-17 铺满父盒（indN 2688/896、段外 1792、基线 0）、
BAR-18 分隔线右移 2px（frac [0,0]、35l 红）、**BAR-19 `paintAll` 先后反了**（35k/35l 全绿而 P140/P141 红）。

三条要记住的：

1. **调用记账不是像素**。假 ctx 记 `fillRect` 只证明函数被调、参数对；`paintAll` 顺序、覆盖、色值只有真像素能抓。
2. **判「跟着状态走」要有两个选中态不同的样本**。`09_tabs` 的 active=0 选第一段，永远画第一段的变异与正确实现
   逐像素相同；`t09b` 用真 dispatch 点第二段，不加第 13 屏语料。
3. **段内与段外同时读**。只判「有主色」会被铺满父盒骗过（underOther 0 才抓住它）；基线 bandMuted > 0 确认没被吞。

复现：`python ../../.csiv/_probe_az.py`（overlay 读数）｜`python ../../tools/check_paint.py`（P140/P141）
｜`python ../../.csiv/mut_bar.py`（19/19）。

### M2-BA

遮罩下的后置层（借 CUI 的浮层层序）：M2-AA/M2-AR 的 Tabs 指示条与滚动条原来在「全部盒之后统一画一次」，
M2-W 的遮罩分成 outer/inner 两趟，但后置层仍最后画——遮罩下的后置层绕过了遮罩（M2-AA §7 已知代价）。
读了 gitcode `CangjieArts/CUI`（CUI 0.9.5，`docs/cui-architecture-deep-dive.md` 等）后的借鉴笔记见
`../../docs/CUI-借鉴笔记.md`；本段只采纳「后置层属于所在遮挡层」这一条，Element 增量/语义树/焦点/Lazy/令牌不搬。
**契约零变化**（1.35.0 / 37 字段 / 12 屏语料）、**库层零改动**（`moon test` 346）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 绘制 | `assets/render/lumen_canvas.js` `paintGroup` + `tools/paint_layout.py` 组内后置层循环 | `outer 盒+后置层 → 遮罩 → inner 盒+后置层`；`maskSplit` 与遮罩参数一行不改，无遮罩屏像素不变 |
| 观测 | `tools/canvas_kind.py` `pixProbes` | 逻辑像素块中心点色（`floor(x*sc+sc/2)`）；同一份 `MASKOV.boxes` 两侧出图，Pillow 取 `(x*2+1,y*2+1)` |
| 像素 | `check_paint.py` P142–P145（148 → **152**） | 指示条 canvas bg [28,65,147] / fg [37,99,235]；Pillow bg (28,65,146) / fg (37,99,235)；滚动条 canvas bg [89,100,119] / fg [148,163,184]；Pillow bg (89,100,118) / fg (148,163,184) |
| 变异 | `.csiv/mut_bar.py` BAR-20..23（19 → **23/23**） | BAR-20/21 canvas Tabs/滚动条绕过遮罩、BAR-22/23 Pillow Tabs/滚动条绕过遮罩，每条只红对应一条判据 |

三条要记住的：

1. **后置层不是全局最后一步**：它属于所在的遮挡层——外层的后置层必须先于遮罩，内层后置层才在遮罩之后；
   「一律最后画」会绕过任何分层效果（遮罩/裁剪/alpha）。
2. **颜色判据不能用 ink 比率**：纯主色与蒙灰主色的非白占比都是 1；`pixProbes` 取点色，且判据要同时看
   「遮罩下被蒙灰」与「遮罩上保持原色」两端，并用通道差 ≥60/40 证明两者可分辨。
3. **新样本放 `nest` 独立面**：`MASKOV` 不进 12 屏语料，否则按全屏遍历的老判据（P94/P98/P101）会被改输入；
   独立面让新判据只消费自己的样本。

复现：`python ../../.csiv/_probe_ba.py`（修前/修后 5 点色）｜`python ../../tools/check_paint.py`（P142–P145）
｜`python ../../.csiv/mut_bar.py`（23/23）。

### M2-BB

字数按用户感知字符（扩展字素簇的常用子集，借 CUI 的文本硬化）。M2-C/M2-E 的 `max_chars` 与 `secure`
掩码原按码点计数：家庭 emoji（7 码点）算 7 个字、国旗（2）算 2、`e+U+0301`（2）算 2，截断还会切在簇中间。
新增 `grapheme_clusters`（组合附加符/变体选择符/肤色修饰/键帽组合/ZWJ 序列/国旗对/CRLF），
`trunc_chars` 与 `mask_cps` 都按簇计数；**契约 1.35.0 → 1.36.0**（只改 input 计数口径；导出 11 /
盒 37 字段 / 49 规则 / 10 错误码 / 12 屏语料不变）。顺带修掉 `layout_json` 的 `esc` 按 UTF-16 码元切片
丢非 BMP 字符的缺陷（B1：state 对、盒表 label 只剩 `200d ×6`；改 `for c in s.iter()`）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | `input.mbt` `grapheme_clusters` / `trunc_chars`；`layout.mbt` `mask_cps` / `esc` | 簇切分一个真源；`char_length <= max` 快路径；单码点簇与 1.35.0 逐字节相同 |
| 用例 | 根包 S40–S42；`cmd/api/m2bb_wbtest.mbt` M2BB-1/2 | 切分（组合/家庭/国旗/肤色/键帽/CRLF）、截断、掩码；API 跨边界 label+state |
| 门禁 | `tools/check_api.mjs` 11h/13d；40a 契约版本 | 11 个家庭→10 个、11 个 `e+◌́`→10；`secure` 家庭×3→`•••`、e+◌́×3→`•••` |
| 变异 | `.csiv/mut_bb.py` BB-1..4（4/4） | 组合区间删 / 不认 ZWJ / 不配国旗对 / 掩码退回按码点 |

三条要记住的：

1. **UI 的「字」是扩展字素簇，不是码点**：家庭 ZWJ、国旗、肤色、键帽、组合音标都算 1 个字；没有完整
   Unicode 表就明说「常用子集」与「每码点一簇」回退，不假装完整 UAX #29。
2. **截断与掩码共用一份切分**：两份各自数，必漂成「截 2 簇却掩 7 点」（BB-4 专打这一刀）。
3. **非 BMP 穿过 JSON 要按码点遍历**：`esc` 按 UTF-16 码元切片会吃掉 emoji；新用例要同时看 state 与 label。

复现：`moon test`（S40–S42）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BB-1/2）
｜`node ../../tools/check_api.mjs`（11h/13d）｜`python ../../.csiv/mut_bb.py`（4/4）。
### M2-BC

语义树投影（借 CUI 0.9.5 的 `SemanticsNode` / 可访问性投影思想）。新增导出 `lumen_semantics(source, state)`，
把同一 state 下与 `lumen_dispatch` 同一趟流水线算出的盒表**有损投影**成扁平语义节点数组
`{version, nodes:[{id,role,parent,label,value,x,y,w,h,disabled,checked,selected,busy,actions}]}`：
只输出 `vis=true` 且 role 非空的盒（结构容器/Divider 不进树，容器有 `on_tap` 时以 `group` 进树，Card 恒 `group`），
`parent` 折到最近入树祖先；TextField 占位/有值拆两槽（secure 只取盒上掩码值，**绝不读 state 明文**）；
`actions` 只列当前真能执行的（顺序固定 `toggle→select→tap→input`，与 dispatch 同一条 `!en || ld` 门控）。
**契约 1.36.0 → 1.37.0**（导出 11 → 12；盒仍 37 字段、`dispatchRules` 仍 49、错误码仍 10、12 屏语料不变；
新增 `semanticsShape` + 8 条 `semanticsRules`）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | `semantics.mbt` 新增 `SemNode` / `semantics_of` / `semantics_json` | 盒表 → 语义树有损投影；与 dispatch 同一 state 流水线 |
| 导出 | `cmd/api/api.mbt` `lumen_semantics(source, state)` + `moon.pkg` exports（12） | `{version, nodes}`；坏行不报诊断（归 check/render） |
| 用例 | 根包 S43–S46；`cmd/api/m2bc_wbtest.mbt` M2BC-1/2/3 | role 表/有损投影/vis 过滤/两槽与掩码/actions 门控；跨 JSON 边界 |
| 门禁 | `tools/check_api.mjs` §44 a–l（299 → **311**）；40a 版本 `1.37.0`、40b 12 导出 | 44e secure 明文不进树；44g 几何/状态逐值等于 dispatch 盒；44j 12 屏全覆盖 |
| 变异 | `.csiv/mut_bc.py` BC-1..5（5/5） | tab 角色丢失 / 不看 vis / parent 不折叠 / 动作不看 !en\|\|ld / TextField 两槽错位 |

三条要记住的：

1. **语义树是盒表的有损投影，不是第二份几何/动作表**：同一 state 走同一条流水线（44g 逐值比对
   `lumen_dispatch` 的盒），动作只列 `!en || ld` 之后真能执行的（Slider 没有事件入口就不虚报）。
2. **有损要明说且可判**：只输出 `vis=true` 且 role 非空的盒、parent 折到最近入树祖先；
   secure 的 value 只取盒侧已掩码的 `•••`，state 里的明文一个字都不许进语义树（44e）。
3. **新导出 = 契约面变化**：exports 11→12 必须升版并同步契约/api.mbt/moon.pkg/check_api 40a·40b/gen_agent；
   盒字段/规则/错误码/12 屏语料保持纯加法（44l）。

复现：`moon test`（S43–S46）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BC-1..3）
｜`node ../../tools/check_api.mjs`（§44）｜`python ../../.csiv/mut_bc.py`（5/5）。
### M2-BD

焦点片段与键盘路由（借 CUI 0.9.5 的「焦点片段 + 无坐标键盘事件」）。状态串新增 `focus=<id>` 段（**v7**，
排在 `drag` 之后、未知段之前；旧串不含 focus 时逐字节不变）；新增导出 `lumen_key(source, state, key)`（第 **13** 个导出）：
`Tab`/`Shift+Tab` 在「可聚焦 == 语义 actions 非空」的盒表顺序（= 语义节点顺序）里两端环绕；
`Enter`/`Space` 按焦点 id 激活——与 `dispatch` 同一套本体 `toggle/select` → `on_change` → `on_tap`
（合成 Close 读父 Dialog 的 `on_close`），但不走坐标；激活后不再可聚焦就清焦点。TextField 输入归
`lumen_input`（Enter 不激活）；未知键 handled=false 不改焦点；**焦点不改几何/像素**（盒仍 37 字段，不加 `fo`）；
`lumen_semantics` 节点加第 15 字段 `focused`（仅可聚焦且等于焦点 id 为真）。
**契约 1.37.0 → 1.38.0**（导出 12 → 13；`dispatchRules` 仍 49、错误码仍 10、12 屏语料不变；
新增 `keyShape` + 8 条 `keyRules`；`renderShape.state` v7、`semanticsShape` 15 字段）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | `focus.mbt` 新增 `KeyResult` / `parse_focus` / `with_focus` / `key` | 焦点段 v7；Tab 顺序来自语义 actions；按 id 激活复用 `apply_step`/`apply_action`；`semantics.mbt` 抽 `view_state` + 第 15 字段 `focused` |
| 导出 | `cmd/api/api.mbt` `lumen_key(source, state, key)` + `moon.pkg` exports（13） | `{handled,key,focus,state,boxes}`；state 每次归一（scroll 钳位、无效焦点清掉） |
| 用例 | 根包 S47–S50；`cmd/api/m2bd_wbtest.mbt` M2BD-1/2/3 | focus 段/可聚焦顺序/Tab 环绕/Enter==dispatch 点中心/Checkbox/Tabs/TextField/Close 清焦点 |
| 门禁 | `tools/check_api.mjs` §45 a–j（311 → **321**）；40a `1.38.0`、40b 13 导出、44a 15 字段 | 12 屏 12 屏 focus 顺序 == 语义 actions 且一圈回起点；焦点不改几何；纯加法 |
| 变异 | `.csiv/mut_bd.py` BD-1..5（5/5） | 可聚焦不筛 actions / Tab 不环绕 / parse_focus 不认 / Enter 不跑 Tabs select / Close 不读 on_close |

三条要记住的：

1. **焦点是一段可回放的状态**（`focus=<id>`，v7），不是宿主私有内存；可聚焦 == 语义 actions 非空，
   不另写一份名单（禁用/加载中/无动作的不在 Tab 顺序）。
2. **Enter/Space 按 id 激活、不走坐标**：不调「点焦点盒中心」（重叠/被遮住的控件会命错人）；
   动作顺序与 dispatch 相同；合成 Close 没有 Node——kind/parent 必须从**盒表**取（B1）。
3. **焦点不改几何/像素**：盒仍 37 字段（不加 `fo`）、boxes 与同 state 的 render/dispatch 逐字节相同；
   焦点经 `lumen_key.focus` 与语义树 `focused` 暴露；视觉焦点环属于下一段。

复现：`moon test`（S47–S50）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BD-1..3）
｜`node ../../tools/check_api.mjs`（§45）｜`python ../../.csiv/mut_bd.py`（5/5）。
### M2-BE

焦点环落地（把 M2-BD 的焦点状态落到盒表与像素）。**契约 1.38.0 → 1.39.0**：`renderShape.boxes`
37 → **38 字段**，末尾追加 `fo`（Bool，只有「可聚焦且等于 focus id」的盒为 true——与语义树 `focused`
同口径，无效焦点不虚报）；`lumen_render`/`dispatch`/`input`/`key` 的盒表都标 `fo`；焦点不改几何
（`x/y/w/h` 与旧 37 字段逐项不变）。**导出仍 13 / `dispatchRules` 仍 49 / 错误码仍 10 / 12 屏语料不变**。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | `layout.mbt` `Box.fo` + `layout_json` + `mark_focus`；`event/input/focus.mbt` 接入 | `fo` 只标可聚焦焦点（语义 actions 非空）；Tab 移焦搬走、Enter 保留/清空、无效焦点不虚报 |
| 导出 | 无新导出（`render`/`dispatch`/`input`/`key` 的 boxes 多第 38 字段） | `render` 初态无焦点 → 全 false |
| 绘制 | `lumen_canvas.js` `drawFocus` + `paintGroup`；`paint_layout.py` `FOCUS_W=2`/`draw_focus`/`paint_focus` + `render` | 2 逻辑像素 INK(#111827) 内描边四段矩形；盒与选中环之后、后置层之前；同一 clip 链 |
| 用例 | 根包 S51/S52；`cmd/api/m2be_wbtest.mbt` M2BE-1/2 | fo 字段/四入口/语义 focused 同口径/只改 fo 不改几何 |
| 门禁 | `tools/check_api.mjs` §46 a–f（321 → **327**）；`check_paint` P146/P147（152 → **154**）；`check_skip` 基线 63 → **65** | `FOCUS` 样本：环顶/环左=INK、内侧/未聚焦兄弟远离 INK（canvas + Pillow 各判一次） |
| 变异 | `.csiv/mut_be.py` BE-1..4（4/4） | canvas 不画 / Pillow 不画 / mark_focus 不标 fo / 所有盒都画环 |

三条要记住的：

1. **`fo` 与语义 `focused` 只有一个口径**：可聚焦 == 语义 actions 非空；无效/disabled/无动作的 focus 一个都不标
   （46b/46c）；两处各自解析 state 必漂。
2. **`fo` 是纯追加且不改几何**：第 38 字段接在 `barH` 后面，同 state 有无焦点剥掉 fo 后盒表逐字节相同；
   12 屏 render 102 盒全 false（46d/46f）。
3. **焦点环两侧同常量同序，且必须带反向探针**：2px INK 内描边，盒/选中环之后、后置层之前；
   只判「环色出现」会被「所有盒都画环」骗过（BE-4 专打 `other_top` 反向守卫）；内侧判「远离 INK」
   不判固定底色（canvas 255 vs Pillow 248 都合法）。

复现：`moon test`（S51/S52）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BE-1/2）
｜`node ../../tools/check_api.mjs`（§46）｜`python ../../tools/check_paint.py`（P146/P147）
｜`python ../../.csiv/mut_be.py`（4/4）。

### M2-BF

模态焦点圈 + Escape（借 CUI 的 Overlay 焦点作用域）。**契约 1.39.0 → 1.40.0**：只改 `lumen_key` 的
可观察行为（`keyRules` 8 → **9**）；盒仍 38 字段 / 语义仍 15 字段 / 导出仍 13 / `dispatchRules` 仍 49 /
错误码仍 10 / 12 屏语料不变；**零像素变化**（`check_paint` 154 不变）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | `focus.mbt` `modal_scope` / `ancestor_in` / `focus_order(scope)` / `key("Escape")` | 可见且 `mask=true` 的 Dialog 取盒表最后一个为作用域；Tab/Shift+Tab 只在其 `parent` 链子树环绕（作用域外焦点按无效清掉；空作用域 handled=false）；Escape 走该 Dialog 的 `on_close`（与 Close 盒同一个 `apply_action`），成功清子树内焦点 |
| 导出 | 无新导出（`lumen_key` 行为变化：`keyRules` 8→**9**） | 无模态/非 mask Dialog 的屏与 1.39.0 逐字节相同 |
| 用例 | 根包 S53–S55；`cmd/api/m2bf_wbtest.mbt` M2BF-1/2/3 | 作用域序/环绕/背景不可达/作用域外清焦点；Escape 关模态清焦点与边界；非 mask 回归 + 12 屏仅 05_dialog 有模态 |
| 门禁 | `tools/check_api.mjs` §47 a–f（327 → **333**）；`check_paint` 154 不变、`SKIP_BASE` 65 不变 | 契约 1.40.0 + keyRules 9；作用域序与几何不改；焦点归一与空作用域；Escape 四处核对；on_close 空/失败/非 mask；12 屏语料 |
| 变异 | `.csiv/mut_bf.py` BF-1..4（4/4） | 不圈作用域 / Escape 不读 on_close / Escape 不清焦点 / 无 mask 也圈 |

三条要记住的：

1. **模态边界 = 可见且 `mask=true` 的 Dialog，取盒表最后一个**；`mask:false` 不是模态；叠层只圈最上层。
2. **祖先链走盒表 `parent`，不走矩形包含**；作用域内无可聚焦就空着（handled=false、focus 清空），不退回全表。
3. **Escape 只做 `apply_action(nodes, on_close, st)`**：无模态 / on_close 空 / 动作走不通 → handled=false 不改焦点；
   成功 → handled=true 且清子树内焦点（状态串去 focus 段）。

复现：`moon test`（S53–S55）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BF-1..3）
｜`node ../../tools/check_api.mjs`（§47）｜`python ../../tools/gen_agent.py --check`
｜`python ../../.csiv/mut_bf.py`（4/4）。

### M2-BG

方向键焦点导航（空间选焦）。**契约 1.40.0 → 1.41.0**：只改 `lumen_key` 可观察行为
（`keyRules` 9 → **10**）；盒仍 38 字段 / 语义仍 15 字段 / 导出仍 13 / `dispatchRules` 仍 49 /
错误码仍 10 / 12 屏语料不变；**零像素变化**（`check_paint` 154 不变）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 库 | `focus.mbt` `box_center` / `arrow_target` / `key("ArrowUp|Down|Left|Right")` | 从当前焦点盒按方向在作用域内选最近可聚焦候选：盒中心严格越界；`score = 主轴 + 2×垂直偏差`，并列取垂直偏差小者再取盒表顺序；无焦点/无候选 handled=false 不改焦点（不环绕） |
| 导出 | 无新导出（`lumen_key` 认 4 个 Arrow 键：`keyRules` 9→**10**） | 与 Tab 共用模态作用域 order；焦点不改几何 |
| 用例 | 根包 S56–S58；`cmd/api/m2bg_wbtest.mbt` M2BG-1/2/3 | 2×3 网格四向与边界；垂直偏差罚分；无/无效焦点不接管 + 模态作用域不越界 |
| 门禁 | `tools/check_api.mjs` §48 a–f（333 → **339**）；`check_paint` 154 不变、`SKIP_BASE` 65 不变 | 契约 1.41.0 + keyRules 10；网格四向+边界；垂直罚分；无/无效焦点；模态作用域；12 屏语料 |
| 变异 | `.csiv/mut_bg.py` BG-1..4（4/4） | 不计垂直偏差 / 无候选仍 handled=true / 无焦点也选焦 / 不查模态作用域 |

三条要记住的：

1. **候选集与 Tab 同一份作用域 order**（语义 actions 非空 ∩ 模态作用域，不含自身）；方向键不做环绕。
2. **方向用盒中心严格越界；打分 = 主轴 + 2×垂直偏差**（正对远处胜斜着近处），并列取垂直偏差小者再取盒表顺序。
3. **无当前焦点不接管、无候选不改焦点**；命中只改 focus 段与 `fo`，几何/其他盒字段不变。

复现：`moon test`（S56–S58）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BG-1..3）
｜`node ../../tools/check_api.mjs`（§48）｜`python ../../tools/gen_agent.py --check`
｜`python ../../.csiv/mut_bg.py`（4/4）。

### M2-BH

Obscura 无头渲染适配（原生 + **Podman 容器虚拟渲染**）+ **A′ 双轨**（Chrome = 154 项像素计分轨；Podman/Obscura = 截图 + 几何验证轨）。
**契约 1.41.0 不变**（不改库；盒 38 / 语义 15 / 导出 13 / 规则 49 / 错误码 10 / 12 屏；Chrome 轨 `check_paint` 154/154 红 0 skip 0；
Podman/Obscura 轨 154 = 142 PASS / 0 FAIL / 12 SKIP 全 `canvas-text-gap`；`moon test` 381、`cmd/api` 103、`check_api` 339）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 观测 | `tools/canvas_px.py` | `resolve_browser()`：默认 Chrome；`LUMEN_BROWSER=obscura` 原生；`LUMEN_BROWSER=podman` 容器；`none/off/0` 强制不可测；拼错 `browser-invalid`。`extract_px()` 统一正则取 `<pre id="px">` + `html.unescape`；`dump_dom()` / `run_screenshot()` 公共层；`podman_host_root()` / `container_url()` 映射 `/mnt/d/...` 与 `file:///work/...` |
| 采集器 | `tools/canvas_px.py` / `tools/canvas_kind.py` | 两处都走公共层，成功带 `via`；**都显式判 `obj.get("ok") is False`**（探针自报错如缺 `getImageData` → `ok=false` → SKIP，B1） |
| 命令 | 原生 Obscura | DOM：`fetch URL --dump html --quiet --timeout <secs>`；截图：`fetch URL --screenshot OUT --quiet --timeout <secs>` + `OBSCURA_SHOT_W/H`（1600×1680） |
| 命令 | Podman 容器 | DOM：`podman run --network=none --cap-drop=all --security-opt no-new-privileges --rm --read-only --tmpfs /tmp:rw,size=64m -v <src>:/work:ro <image> fetch file:///work/... --dump html --quiet --timeout <secs>`；截图：`--name lumen-shot-<rand> --user 0:0 --env OBSCURA_SHOT_W=1600 --env OBSCURA_SHOT_H=1680`（无 `--rm`）→ `podman cp <name>:/lumen_shot.png <out>` → `podman rm -f <name>`；镜像默认固定 digest `docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d`（obscura 0.3.0，不跟 `latest`；`LUMEN_OBSCURA_IMAGE` 覆盖） |
| 门禁 | `tools/check_obscura.py`（第 12 道） | O1–O12：默认 Chrome 回归 / 显式选择 / 原生参数 / Podman 解析与隔离参数 / `#px` 解析实体 / 两采集器经适配器 / 探针 `ok=false` 不假绿 / 截图路由与未写 PNG / Podman run→cp→rm |
| 门禁 | `tools/check_skip.py` | 5 → **6 项**：S1b 双跑 `LUMEN_BROWSER=obscura LUMEN_OBSCURA=none` 与 `LUMEN_BROWSER=podman LUMEN_PODMAN=none`，要求 rc=3、`[SKIP]`×65、`[FAIL]`=0、原因含 `obscura-missing` / `podman-missing`（不回落 Chrome） |
| 变异 | `.csiv/mut_bh.py` | BH-1..5（5/5）：忽略 `BROWSER=obscura` → S1b；原生 DOM 退化 Chrome → O3；`#px` 不 unescape → O5；忽略探针 `ok=false` → O7；Podman 去掉 `--network=none` → O11 |
| 兼容层 | `assets/render/lumen_canvas.js` | A′：特性检测 `COMPAT`（24×24 离屏 canvas 探测 `roundRect`/`arcTo`/`ellipse` 是否出墨）→ `rrPath()` 手写圆角、`ellipsePath()` 48 段多边形、`drawSel` 走 `rrPath`；`TEXT_OK` 探测对齐/基线；compat 下 `text()` 字号 ×4/3 / 手算对齐 / alphabetic 基线 / 粗体双描——**只服务截图，不进 154 计分**；Chrome 分支逐字节不变；导出 `compat`/`textOk`，探针写进 `#px.caps` |
| 门控 | `tools/check_paint.py` | `caps.text is False` 时只对 12 条文字/混合面判据记 SKIP（`TEXT_GAP_PREFIXES`，含 M2-AG Image 本体铺满：centerAvg 被居中的 IMG 字迹污染；原因串 `canvas-text-gap：Canvas2D 文字排版/字体缺口（Obscura 0.3.0；仅截图补偿，不进 154 计分）`），其余 142 条（几何 11 条）真跑真绿 |
| 判读 | `tools/obscura_live_check.py` | A′ Podman/Obscura 轨：要求 `check_paint` rc=3、`TOTAL 154`、红 0、skip 12，且 12 条 SKIP 全带 `canvas-text-gap`（其它 SKIP/FAIL 即失败）；符合打印 `A′ 轨：PASS` 退 0，否则退 3 |

Podman 容器虚拟渲染怎么用（不启动本机 Chrome / 不在前端渲染）：

```bat
:: 1) 安装并启动 Podman（Windows 需 WSL2；Podman Desktop 或 podman CLI）
:: 2) 拉镜像 + 冒烟（脚本会检查 podman、pull 镜像、打印版本）
run_m2bh_podman_setup.bat
:: 3) 用容器跑观测与验收图（设置 LUMEN_BROWSER=podman；A′ 轨期望 TOTAL 154 / 红 0 / skip 12，几何真跑、文字面 SKIP 带原因）
run_m2bh_podman_live.bat
```

也可手工：`set LUMEN_BROWSER=podman`（可选 `LUMEN_PODMAN=...\podman.exe`、`LUMEN_OBSCURA_IMAGE=...`、`LUMEN_PODMAN_SRC=/mnt/d/...`），
然后 `python tools\check_paint.py`、`python .csiv\_shot_bh.py`；任意本地 HTML 预览截图可用 `python tools\obscura_shot.py assets\render\live.html assets\render\live_podman.png 1400 900`（同样在容器里渲染，不在前端开窗）。若 Podman 未装 / 镜像拉不到 / `file://` 被 Obscura 拒绝 /
`getImageData` 不可用，`check_paint` 会显示 `[SKIP]`（原因点名 `podman-missing` / `obscura --dump html 里没有 #px` / `探针页报错`）
并退 3——**不会退回 Chrome，也不会写绿**。

查证事实（2026-12 web，未在本机跑真二进制）：Obscura `h4ckf0r0day/obscura` v0.2.9（2026-12-10，Apache-2.0，Rust + V8 自研渲染栈）；
`fetch --dump html` 输出渲染后 HTML、`--eval` JSON、`-s/--screenshot` 需 render-enabled 构建（默认 1280×720，`OBSCURA_SHOT_W/H` 覆盖）；
CLI `fetch file://` 不走 CDP，默认允许本地文件；Canvas2D `getImageData` 自 v0.2.8 修正直通 alpha；子 frame canvas 限制不影响顶层探针；
Docker 镜像 `h4ckf0r0day/obscura`（distroless/cc:nonroot，uid 65532，~57 MB，entrypoint `/obscura`）；
Windows Podman Machine 默认盘挂载 `/mnt/<drive>`（可能只读，故截图走容器可写层再 `podman cp`）。**第 2 轮起已在本机 Podman + Obscura 0.3.0 真跑**（见下）。

第 2 轮实测（本机 Podman + Obscura 0.3.0，digest pin）：`check_obscura` O1–O12 全 PASS；Chrome 基线 `.csiv/_chrome_baseline_out.txt` =
`TOTAL 154、红 0、skip 0`；Podman+Obscura `fetch` 首跑 131 PASS / 23 FAIL / 0 SKIP（P1 几何 12 + P2/P3 文字 11，归因见
`docs/问题-M2-BH-Obscura兼容性.md`）。A′ 双轨后：`check_paint` 在 Podman 下 154 = 142 PASS / 0 FAIL / 12 SKIP（全 `canvas-text-gap`），
`obscura_live_check.py` 判读通过；`serve + --font-dir + CDP` 通道已打通但 Canvas2D 中文仍豆腐块，只保留给 DOM/CSS 截图。

复现：`python ../../tools/check_obscura.py`（O1–O12）｜`python ../../tools/check_skip.py`（6 项）｜`python ../../tools/gate.py`（12 道，Chrome 计分轨）
｜`python ../../tools/obscura_live_check.py`（Podman/Obscura A′ 轨）｜`python ../../.csiv/mut_bh.py`（5/5）｜`run_m2bh_podman_live.bat`（真容器）。

### M2-BI

**悬停态**（`hover=<id>` 状态段 v8 + 第 39 盒字段 `hv` + 两侧 1px `#94a3b8` 悬停环）。**契约 1.41.0 → 1.42.0**
（盒 38 → **39** 字段、`dispatchRules` 49 → **51**；导出 13 / 语义 15 / keyRules 10 / 错误码 10 / 12 屏语料不变；
`check_paint` 154 → **156**、`check_skip` 基线 65 → **67**）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 状态 | `probe/lumen-moon/hover.mbt` | `parse_hover(state)`：`hover=<id>` 单 id；只认精确键名、逗号列表拆先到者赢、重复段先到者赢；**库不归一该段**（原样留在 unknown，encode 接 drag 之后；规范顺序 hover 在 focus 前）；旧串不含 hover 逐字节不变 |
| 盒字段 | `probe/lumen-moon/layout.mbt` | `Box.hv`（第 39 字段，接在 `fo` 后）；`mark_hover(nodes, boxes, hover)` 与 `mark_focus` 同口径：**可悬停 == 可聚焦 == 语义 actions 非空**（同一份 `sem_from_boxes` 真源）；无效/禁用/加载中/无 on_tap/Text/Column/Slider/被隐藏/不存在都不标；不改几何、不改 `fo` |
| 入口 | `event.mbt` / `input.mbt` / `focus.mbt` | `dispatch`（各分支）/`input`/`key` 都标 `hv` 且都保留 hover 段（`key` 归一 focus 但原样保留 hover） |
| 契约 | `schema/api-contract.json` | apiVersion 1.42.0；renderShape.state/boxes（`…,barH,fo,hv}`）、dispatchShape.state、keyShape（39 字段盒）、dispatchRules 49 → 51（+v8 hover 段、+hv 投影）；chartShape/richShape 文案 39 字段；语义仍 15 字段（不新增 hovered） |
| 绘制 | `assets/render/lumen_canvas.js` / `tools/paint_layout.py` | 1 逻辑像素 `#94a3b8` 内描边悬停环（`HOVER_RING` / `HOVER_W = 1`，四段直角矩形、同一 clip 链）；JS `drawHover` / Pillow `paint_hover`；序在盒/选中环之后、**焦点环之前**（焦点环 2px INK 会盖住同边悬停环） |
| 判据 | `tools/check_api.mjs` §49a–f | 契约 1.42.0 / hv 投影（可悬停集合）/ 保留与并行 / 纯视图位 / 两侧源码同源 / 12 屏语料 |
| 像素 | `tools/check_paint.py` P148–P149 | HOVER 样本（两个 Ghost Button，go 带 hover=go、other 无）：环顶/环左 = `#94a3b8`，内侧与未悬停 other 顶边远离；canvas 与 Pillow 各判一次 |
| 变异 | `.csiv/mut_bi.py` | BI-1 `parse_hover` 恒空 → 49b；BI-2 `hv` 不管可悬停都标 → 49b；BI-3 canvas 悬停环画白 → P148；BI-4 Pillow 顶段画白 → P149（4/4 CAUGHT） |

用法：宿主在 `pointermove` 时用 `lumen_hittest(source, x, y)` 把坐标换 id，写 `hover=<id>` 进 state（离开/点空就删掉该段）；库把它投影成第 39 字段 `hv`，两侧后端画 1px 悬停环。

复现：`moon test`（S59–S61）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BI-1..3）｜`node ../../tools/check_api.mjs`（§49）｜`python ../../tools/check_paint.py`（P148/P149）
｜`python ../../.csiv/mut_bi.py`（4/4）｜`python ../../tools/gate.py`（12 道）。

### M2-BJ

**按下态**（`press=<id>` 状态段 v9 + 第 40 盒字段 `pr` + 两侧 2px `#475569` 按下环）。**契约 1.42.0 → 1.43.0**
（盒 39 → **40** 字段、`dispatchRules` 51 → **53**；导出 13 / 语义 15 / keyRules 10 / 错误码 10 / 12 屏语料不变；
`check_paint` 156 → **158**、`check_skip` 基线 67 → **69**）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 状态 | `probe/lumen-moon/press.mbt` | `parse_press(state)`：`press=<id>` 单 id；只认精确键名、逗号列表拆先到者赢、重复段先到者赢；**库不归一该段**（原样留在 unknown，encode 接 drag 之后；规范顺序 hover → press → focus）；旧串不含 press 逐字节不变 |
| 盒字段 | `probe/lumen-moon/layout.mbt` | `Box.pr`（第 40 字段，接在 `hv` 后）；`mark_press(nodes, boxes, press)` 与 `mark_hover`/`mark_focus` 同口径：**可按下 == 可悬停 == 可聚焦 == 语义 actions 非空**（同一份 `sem_from_boxes` 真源）；无效/禁用/加载中/无 on_tap/Text/Column/Slider/被隐藏/不存在都不标；不改几何、不改 `fo`/`hv` |
| 入口 | `event.mbt` / `input.mbt` / `focus.mbt` | `dispatch`（各分支）/`input`/`key` 都标 `pr` 且都保留 press 段（`key` 归一 focus 但原样保留 hover/press） |
| 契约 | `schema/api-contract.json` | apiVersion 1.43.0；renderShape.state/boxes（`…,barH,fo,hv,pr}`）、dispatchShape.state、keyShape（40 字段盒）、dispatchRules 51 → 53（+v9 press 段、+pr 投影）；chartShape/richShape 文案 40 字段；语义仍 15 字段（不新增 pressed） |
| 绘制 | `assets/render/lumen_canvas.js` / `tools/paint_layout.py` | 2 逻辑像素 `#475569` 内描边按下环（`PRESS_RING` / `PRESS_W = 2`，四段直角矩形、同一 clip 链）；JS `drawPress` / Pillow `paint_press`；序在悬停环之后、**焦点环之前**（按下 2px 盖住悬停 1px；焦点 2px INK 盖住按下） |
| 判据 | `tools/check_api.mjs` §50a–f | 契约 1.43.0 / pr 投影（可按下集合，hover/press 并行）/ 保留与并行 / 纯视图位 / 两侧源码同源（常量 + 序）/ 12 屏语料 |
| 像素 | `tools/check_paint.py` P150–P151 | PRESS 样本（两个 Ghost Button，go 带 hover=go;press=go、other 无）：环顶 1/2 行与环左 = `#475569`，内侧与未按下 other 顶边远离；canvas 与 Pillow 各判一次 |
| 变异 | `.csiv/mut_bj.py` | BJ-1 `parse_press` 恒空 → 50b；BJ-2 `pr` 不管可不可按下都标 → 50b；BJ-3 canvas 按下环画白 → P150；BJ-4 Pillow 顶段画白 → P151（4/4 CAUGHT） |

用法：宿主在 `pointerdown` 时用 `lumen_hittest(source, x, y)` 把坐标换 id，写 `press=<id>` 进 state；`pointerup`/`pointercancel` 删掉该段（是否随后派发点击由宿主决定）；库把它投影成第 40 字段 `pr`，两侧后端画 2px 按下环。

复现：`moon test`（S62–S64）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BJ-1..3）｜`node ../../tools/check_api.mjs`（§50）｜`python ../../tools/check_paint.py`（P150/P151）
｜`python ../../.csiv/mut_bj.py`（4/4）｜`python ../../tools/gate.py`（12 道）。

### M2-BK

**接入 mtest 测试框架**（`walkzzz/mtest@0.1.90`；契约 **1.43.0 不变**，库/盒表/绘制零改动；既有 393 个 `moon test` 原样保留；
门禁 12 → **13 道** +`check_mtest`；mtest 黑盒套件 **34 用例 / 7 suite / 12 标签 / 1 lazy 夹具**）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 依赖 | `moon.mod` | `import { "moonbitlang/parser@0.4.11", "walkzzz/mtest@0.1.90" }`；根包/cmd/api 不引入 mtest |
| 薄壳 CLI | `cmd/mtest/`（`moon.pkg`、`main.mbt`） | `supported_targets="+native"` 可执行包：`async fn main { @cli.run_cli(@env.args()[1:]) }`；入口 `moon run cmd/mtest --target native -- <args>` |
| 注册包 | `mtest_suite/suite.mbt`（`moon.pkg`） | `pub fn mtest_register(registry, fixtures)`；黑盒只用 @lib 公开 API + @api 13 导出；suites：`lumen.contract`(4) / default(6: lazy fixture 1 + `state/parse_roundtrip` 参数化 5) / `lumen.render`(12) / `lumen.state`(1) / `lumen.pointer`(4) / `lumen.interaction`(4) / `lumen.api`(3) |
| 配置 | `mtest.toml` | `[run] strict_config=true strict_markers=true markers=12 个`；`[policy] stage="block" min_pass_rate=1.0 max_failures=0 max_flaky=0` |
| 门禁 | `tools/check_mtest.py`（第 13 道，M1–M8） | M1 native 编译零警告 + `--version == mtest 0.1.90`；M2 `list` 34 条；M3 `-q --junit-xml` → `34 run, 0 failed` / `gate: ALLOW`；M4 XML tests=34 failures=0 errors=0 skipped=0 / 7 suite；M5 `fixtures: 1 defined, 1 used, 0 unused`；M6 markers 12 项逐项相等；M7 `-k pointer`=4、`-m press`=5 run；M8 `--trace-config` config_keys=11 / strict_config / strict_markers / 12 markers / policy |
| 变异 | `.csiv/mut_bk.py` | BK-1 suite hover 断言写错→M3；BK-2 薄壳不转调→M1；BK-3 夹具值改 9.9.9→M3；BK-4 标签 press→pressed→M3（4/4 CAUGHT） |
| 忽略 | `.gitignore` | `probe/lumen-moon/.mtest_cache/`、`probe/lumen-moon/mtest_runner_tmp/`（mtest 缓存与临时 runner，不提交） |

用法：在 `probe/lumen-moon` 下 `moon run cmd/mtest --target native -- list`（/`-q` /`fixtures` /`markers` / `-k <kw>` / `-m <tag>` / `--junit-xml=<path>`）；
`mtest.toml` 默认从模块根读取。复现门禁：`python ../../tools/check_mtest.py`（M1–M8）｜`python ../../tools/gate.py`（13 道）｜
`python ../../.csiv/mut_bk.py`（4/4）｜`moon test`（既有 393）。

### M2-BL

**图形件颜色落地**（`Divider.color` / `Icon.color` → `Box.ink` → 两侧绘制）。**契约 1.43.0 → 1.44.0**
（盒仍 40 字段 / `dispatchRules` 仍 53（rule 88 文案扩 Divider/Icon）/ `keyRules` 10 / 导出 13 / 语义 15 / 错误码 10 / 12 屏不变；
`check_paint` 158 → **160**、`check_skip` 基线 69 → **71**；`moon test` 393 → **395**）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 盒字段 | `probe/lumen-moon/layout.mbt` | 复用第 17 字段 `ink`（`ink_of` 早已把 `Named`/`Rgb`/`#rrggbb` 折成 `#rrggbb`）；注释扩为 Text 文字 / Divider 线 / Icon 占位底色；**不改布局算法** |
| 绘制 | `assets/render/lumen_canvas.js` / `tools/paint_layout.py` | JS Divider `ctx.fillStyle = b.ink \|\| LINE`、Icon `rr(..., b.ink \|\| MUTED)`；Pillow Divider `rgb_of(b.get("ink"), BORDER)`、Icon `rgb_of(b.get("ink"), MUTED)`；空 ink 保持旧回退色（现 158 像素不变） |
| 契约 | `schema/api-contract.json` + `api.mbt` | apiVersion 1.44.0；note 1.44.0 段；renderShape.boxes 的 `ink` 文案扩 Divider/Icon；rule 88 补 Divider/Icon `color → ink`；盒/规则/导出/语义计数不变 |
| 判据 | `tools/check_api.mjs` §51a–d | 契约 1.44.0 / ink 投影 Named·Rgb·#hex / 两侧源码同源 / 纯绘制位 + 12 屏 Divider ink 空、无 Icon |
| 像素 | `tools/check_paint.py` P152–P153 | DIVICON 样本：div_color=`#dc2626`、icon_color=`#2563eb`；plain_div 远离红、plain_icon 远离蓝（反向守卫）；canvas 与 Pillow 各判一次 |
| 测试 | 根包 S65 / cmd/api M2BL-1 | Divider/Icon color 折 ink；有/无 color 几何与其它字段相同；render JSON `"ink":"#dc2626"` 等；mtest_suite 版本断言 1.44.0（仍 34 用例） |
| 变异 | `.csiv/mut_bl.py` | BL-1 canvas Divider 忽略 ink→P152；BL-2 canvas Icon→P152；BL-3 Pillow Divider→P153；BL-4 Pillow Icon→P153（4/4 CAUGHT） |

用法：给 `Divider` 或 `Icon` 写 `color: Named("error")` / `Rgb(37, 99, 235)` / `"#rrggbb"` 即可在两侧画出该色（库侧唯一色表折成 `#rrggbb` 放盒 `ink`）；
不写 `color` 保持原默认色。复现：`moon test`（S65）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BL-1）｜`node ../../tools/check_api.mjs`（§51）｜
`python ../../tools/check_paint.py`（P152/P153）｜`python ../../.csiv/mut_bl.py`（4/4）｜`python ../../tools/gate.py`（13 道）。


### M2-BM

**`Avatar.shape` 落地**（Circle/Rounded/Square → 第 41 盒字段 `shape` → 两侧绘制）。**契约 1.44.0 → 1.45.0**
（盒 40 → **41** 字段；`dispatchRules` 仍 53（第 37 条补 Avatar.shape 说明）/ `keyRules` 10 / 导出 13 / 语义 15 / 错误码 10 / 12 屏不变；
`check_paint` 160 → **162**、`check_skip` 基线 71 → **73**；`moon test` 395 → **397**）。

| 层 | 位置 | 内容 |
| :--- | :--- | :--- |
| 盒字段 | `probe/lumen-moon/layout.mbt` | `Box.shape`（第 41 字段，末尾接在 `pr` 后）；`shape_of` 只对 `Avatar` 把声明枚举折小写 `circle\|rounded\|square`，**空串 = 没写**（E89 哨兵，缺省=既有椭圆）；显式 `Circle` 与不写都能进盒（前者 `"circle"`、后者 `""`，都画椭圆）；其余 kind 恒空串；emit/JSON/全部复制点同步（scroll/chart/rich/mark_*） |
| 绘制 | `assets/render/lumen_canvas.js` / `tools/paint_layout.py` | 缺省/`circle` 保持既有椭圆；`rounded` 画 8 逻辑像素圆角矩形并钳到 `min(w,h)/2`（JS `Math.min(8 * S, Math.min(w, h) / 2)` / Pillow `min(8 * SCALE, min(w, h) // 2)`）；`square` 画直角矩形；三者都填 `MUTED`，绘制层不出现大写声明枚举 |
| 契约 | `schema/api-contract.json` + `api.mbt` | apiVersion 1.45.0；note 1.45.0 段；renderShape.boxes 模板末尾 `,shape` + 文案；`dispatchRules` 第 37 条补 Avatar.shape；chartShape/keyShape/richShape 的 40→41 字段文案；`API_VERSION = "1.45.0"` |
| 判据 | `tools/check_api.mjs` §52a–d | 契约 1.45.0 / shape 四态投影与非 Avatar 空 + 闸门 E1b/E1a / 两侧源码同源 / 纯绘制位 + 12 屏 102 盒无 Avatar 且 shape 全空 |
| 像素 | `tools/check_paint.py` P154–P155 | AVSHAPE 样本（四个 64×64 Avatar：不写 / Circle / Rounded / Square）：默认与 Circle 角点非 MUTED、中心 MUTED；Rounded 角点非 MUTED、`round_near` 与中心 MUTED；Square 角点与中心 MUTED；canvas 与 Pillow 各判一次 |
| 测试 | 根包 S66 / cmd/api M2BM-1 | 四态进盒、非 Avatar 空、几何/其它字段逐项相同、JSON 尾 `pr` 后接 `shape`；render JSON `"shape":"rounded"/"square"/""`、空坏源不崩；mtest_suite 版本断言 1.45.0（仍 34 用例） |
| 变异 | `.csiv/mut_bm.py` | BM-1 `shape_of` 恒空→52b；BM-2 canvas Avatar 恒椭圆→P154；BM-3 Pillow Avatar 恒椭圆→P155；BM-4 Rounded 折成 circle→52b（4/4 CAUGHT） |

用法：给 `Avatar` 写 `shape: Rounded` / `shape: Square` / `shape: Circle` 即可在两侧画出对应形状；不写 `shape` 保持既有椭圆（零像素变化）；
`Rounded` 圆角半径是 8 逻辑像素（随 `min(w,h)/2` 钳位），`shape` 只影响绘制，不改 Avatar 的布局尺寸与语义。
复现：`moon test`（S66）｜`moon test -p walkzzz/lumen-moon/cmd/api`（M2BM-1）｜`node ../../tools/check_api.mjs`（§52）｜
`python ../../tools/check_paint.py`（P154/P155）｜`python ../../.csiv/mut_bm.py`（4/4）｜`python ../../tools/gate.py`（13 道）。