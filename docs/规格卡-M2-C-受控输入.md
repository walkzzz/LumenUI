# 规格卡 M2-C：受控输入（TextField + 状态串 v4）

- 任务号：M2-C
- 风险档位：M（跨 8 个文件、协议 +1 段、对外 API 升版，可回滚）
- 前一里程碑：M2-B 滚动视口与裁剪（API 1.5.0，提交 `43ee360`）
- 本里程碑目标版本：API **1.6.0**
- 状态：规格已定稿 → 用例先红 → 实现 → 门禁

## 1. 目标（What / Why）

1. 库里第一次有「用户能往里写字」的组件：新增 `TextField`，值参与渲染。
2. 值不落在节点声明上，落在**状态串**里（v4 新增 `value=` 段），宿主可随时覆盖、可回放、可截图。
3. 只有声明了回显的节点才因输入重排；其余盒表逐字段不变（可测不变式）。
4. 长度上限按**码点**截断，中文不被切半、emoji 不被切出半个代理对。

## 2. 非目标（本里程碑明确不做）

- 光标/选区/输入法组合态（IME）：宿主的事，库里只认「这次输入之后整串文本是什么」。
- 焦点管理（谁在输入）：宿主传 target id，库里不猜。`01_login` 里 `on_tap: focus_phone` 仍是未知动词（handled=false），留给 M2-D。
- 横向滚动、惯性、滚动条绘制（M2-B 遗留债，不在本轮）。
- 把 `01_login` 的两行 `ListTile` 假输入框迁到 `TextField`：会连带改 20+ 处基线数字，收益低于风险，列为 M2-D 首项。

## 3. 现行事实与本次变更（delta）

| 项 | 变更前（M2-B 收口） | 本次 |
|---|---|---|
| 组件数 | 20（Column…Toast），无输入类 | 21（+`TextField`） |
| 字段总数 | 307 | **324**（`TextField` 16 = 12 common + 4 自有；`Text.text_from` 1 → 见 §11 勘误） |
| 状态串 | v3：`hidden` / `selected` / `scroll` | v4：+`value` |
| 对外 API | 1.5.0，7 个导出 | 1.6.0，8 个导出（+`lumen_input`） |
| 盒字段 | id/kind/parent/x/y/w/h/depth/label/src/size/sel/vis/clip | +`ph`（当前显示的是占位符） |
| 语料屏 | 10 | 11（+`11_form`） |

不变式（不得被本次变更破坏）：布局核依旧纯函数、只认节点；滚动/选中/隐藏的语义与 v3 逐条相同；`hidden` 的子树摘除规则不变。

## 4. 协议变更 CR-006：TextField

```
TextField {
  id, parent_id, …common 12 字段,
  value       : KStr   当前值（初始值；运行期由状态覆盖）
  placeholder : KStr   占位提示（无值时显示）
  max_chars   : KInt   0–512，0 = 不限（按码点计）
  on_change   : KBind  可选动作串，输入生效后执行；失败则整次输入不生效
}
```

`Text` 增 `text_from : KBind`——填一个 `TextField` 的 id，渲染时该 `Text` 的文本取那个字段的当前值（空则空串）。这是「回显」，也是唯一允许输入引起重排的声明。

几何缺省：`TextField` 高 44、宽占满内容区（块级），与 `Button` 同高。`label` 取值：有值 → 值；无值 → 占位符（此时盒 `ph=true`，绘制层据此画灰字）。

## 5. 状态串 v4：`value=<id>:<文本>`

- 段内 `:` 分 id 与文本，多字段用 `,`，与 `scroll` 同形：`value=mail:a@b.c,code:1234`。
- **值里的分隔符必须转义**：`~`→`~0`、`;`→`~1`、`,`→`~2`、`:`→`~3`、`=`→`~4`。
- 为什么不用百分号编码：状态串整条会被宿主塞进 URL（`play.html?state=…`），`%3B` 在 URL 解码后**变回 `;`**，再被状态串拆开——两层转义打架。`~` 不参与 URL 转义，能穿两层。
- 解码容错：不认识的 `~X` 与孤立结尾 `~` 原样保留（脏输入不炸、不吞字）。
- 空值不写（写了空串等于「字段被清空」，与「没有这个键」在语义上等价，故归一为不写）。
- 段顺序固定：`hidden` → `selected` → `scroll` → `value`（与字段存在与否无关，按此序拼接）。

## 6. 受控语义（ADR-008）

**值与声明分离**：`TextField.value` 只是初始值；运行期真值在 `UiState.value`。渲染前用 `with_values(nodes, values)` 把状态注入节点字段，布局核与绘制层都看不到「状态」这个概念。

- 与 M2-A 的 `mark_selected`、M2-B 的 `apply_scroll` 同一个理由：布局核算几何，状态只改「同一份几何的视图」，不参与测量。唯一的例外是 `text_from`——回显会改文本宽度，必须重排，所以它走**注入**（输入前注入、再布局），而不是事后改盒。
- 输入事件入口：`lumen_input(source, state, target, text)`，`text` 是**这次输入之后的整串**，不是增量。宿主管光标与 IME，库里不做「在位置 n 插一个字符」。
- `handled` 口径：`target` 存在且是 `TextField` → true；否则 false 且状态**字面不变**（不吞已有值、不顺手改别的字段）。
- `on_change`：只在输入生效后执行，动作串与本库其它动作同语法。它失败 → 整次输入回滚（原子性，与 `apply_action` 一致）。
- 值本身不做任何清洗（不 trim、不改大小写）：那是业务的事，库里做一次就再也拿不回来。

## 7. 长度上限：按码点，不按字节也不按码元

MoonBit 的 `String` 是 UTF-16：`length()` 是**码元**数，`char_length()` 是**码点**数。
- `"abc"`：码元 3、码点 3。
- `"你好"`：码元 2、码点 2。
- `"👍"`：码元 2（代理对）、码点 1。

`max_chars` 按码点截断：`"👍👍👍"` 上限 2 → 两个 emoji（码点 2、码元 4）。按码元截会切出孤立代理项——在 JS 侧渲染成 `�`。不做字形簇（ZWJ 家庭 emoji 仍可能被拆），文档写明这是已知边界。

## 8. 验收判据（写入 `docs/准出判据.md`）

| 编号 | 判据 | 判定方式 |
|---|---|---|
| E30 | 状态串 v4 往返恒等，值含 `; , : = ~` 与中日韩/emoji 时不丢字、不串段 | 用例 S04/S05 |
| E31 | 无 `text_from` 的屏，输入前后盒表逐字段相同；有 `text_from` 时只有被回显的 `Text` 宽度变（高不变） | 用例 I02/I03 |
| E32 | `max_chars` 按码点截断：ASCII/CJK/emoji 三例都等于上限，且 UTF-16 码元数符合预期 | 用例 I04 |
| E33 | 目标不是 `TextField` 或不存在 → `handled=false` 且 `state` 与入参逐字节相同 | 用例 I05 |

## 9. 测试清单（先红后绿）

| 用例 | 断言要点 |
|---|---|
| S04 | `value` 段含 5 个分隔符 + 中文 + emoji 的往返 |
| S05 | `~9`、结尾孤立 `~` 原样保留 |
| I01 | 输入后 `state` 含 `value=mail:…`，`lumen_render` 的盒 label 等于新值、`ph=false` |
| I02 | 纯表单屏（无 `text_from`）输入前后 `boxes` 段逐字节相同 |
| I03 | `text_from` 屏：echo 盒宽度变化、高度不变、其余盒矩形不变 |
| I04 | `max_chars` 三例：`abcdef`→`abc`；`你好世界`→`你好`；`👍👍👍`→码点 2 |
| I05 | 非 TextField / 不存在：`handled=false`、`state` 原样 |
| I06 | `on_change` 指向失败动作（如 `scrollto:notascroll=1`）→ 输入不生效、状态原样 |
| I07 | 四段共存：`hidden`+`selected`+`scroll`+`value` 编码顺序稳定、越界偏移仍被钳 |

## 10. 风险与回退

- 风险 1：`Text.text_from` 让 `Text` 的宽度依赖状态，可能踩「同一坐标命中不同盒」。缓解：注入在布局前完成，命中与绘制看同一份盒表（M2-B 的 D16 教训）。
- 风险 2：URL 里 `~` 被某些代理转义。缓解：`~` 属 RFC 3986 unreserved，实测 Chrome/`URLSearchParams` 不改写；若宿主改写，状态串仍能解（转义只在值内生效）。
- 风险 3：`ph` 新字段打破下游逐盒比对。缓解：`check_api.mjs` 逐盒比对同步加字段，11 屏全量比对。
- 回退：`API_VERSION` 回 1.5.0 + 移除 `value` 段解析（v3 状态串在本版仍能被 v4 解析器读，反向不成立）。

## 11. 实测结果

全部为本机实测（`2026-12-26`，Windows / PowerShell 7.6.4 / moon 0.1.20261218 / node v22.23.2 / Chrome 无头）。

| 项 | 命令 | 结果 |
|---|---|---|
| 白盒 + 黑盒用例 | `moon test` | **91/91**，0 失败（M2-B 时 78） |
| API 用例（foreign_library） | `moon test -p walkzzz/lumen-moon/cmd/api` | **38/38**，0 失败（M2-B 时 31） |
| 契约门禁 | `node tools/check_api.mjs` | `RESULT OK`：11 屏 / 97 盒 / 逐行 97/98 / 第 11 段 11a–11h 全 PASS |
| 布局落盘 | `pwsh -NoProfile -File tools/regen_layouts.ps1` | 11 屏；`layout_11_form.json` 10 盒、`ph=2`；`layout_10_feed.json` vis=false=1 |
| 页面一致性 | `python tools/check_pages.py` | `pages=3 errors=0` |
| native ↔ js 逐屏一致 | `python tools/build_viewer.py` | 11 屏逐屏「native == js」，`screens.js` 已重写 |
| 真浏览器输入 | `play.html?type=bio:写代码的人#11_form` | bio 由灰占位符变墨色「写代码的人」，状态 `value=bio:写代码的人`，几何不动 |
| 真浏览器全景 | `live.html` | 11 屏 / 97 盒 / 越界 0 / API 1.6.0 / 现算 11 屏 27.3ms |

**勘误（本轮自记的算错）**：§3 原写「字段总数 312」是错的。`TextField` 继承 common 12 字段再自有 4 个 = 16，加 `Text.text_from` 1 = 17，307 + 17 = **324**，与 `schema/manifest.json` 生成的 `fieldsTotal` 一致。规格卡的数是先猜后核的，以生成器输出为准。

**缺陷（本轮真实踩到、已修，均登台账）**：
1. **契约缺输入组件**（D17 级）：`lumen-schema.json` 的 20 个组件里没有任何输入类，`01_login` 的「手机号/密码」是 `ListTile` + `on_tap: focus_phone`（未知动词 → handled=false）假装的。到 M2-C 才发现，说明前几轮的「组件齐全」结论是按文档抄的、没对契约核过。
2. **`moon.pkg` 导出漏加**：`lumen_input` 写进 `api.mbt` 的 `pub fn` 但没进 `exports` 列表，js 产物里 `globalThis.lumen_input` 根本不存在——编译不报错、`moon test` 也全绿，只有真在浏览器里调才炸。
3. **`regen_layouts.ps1` 把屏数写死 1..10**：加了第 11 屏后脚本静默只落 10 份，门禁报「屏数 10 ≠ 11」而看不出原因。已改为「`layout <n>` 回 `error` 才停」的自适应循环。
4. **11g 门禁用例选错容器**：拿 `bio`（`max_chars: 10`）去测 13 个码点的串，被合法截断成 10 个，回读少 3 个字——是实现对、断言错。改为「刚好 10 个字且五个分隔符全带上」的 `a~;b,c:d=e`。
5. **先截断再转义**：由 11g 顺带钉住的口径——`max_chars` 判的是用户看到的字数（码点），转义只增加编码体积，不能反过来先转义再按编码长度截（否则 `;` 会占 2 个字的位置）。
6. **`play.js` 的 TDZ 炸点**：`?type=` 读取写在了 `const params` 声明之前，整页白板且 `file://` 下只报 `Script error.`。已在 `play.html` 加全局 `error` 监听把异常贴进诊断框（白板不能让人猜），并用本地 http 起服读出真实堆栈才定位到。

