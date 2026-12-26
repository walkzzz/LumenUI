# 规格卡 M2-H：`tone` —— 把 `variant` 送到绘制层

> 风险档位：**M**
> 前置：M2-G（API 1.9.0，11 屏 94 盒，`moon test` 108 / `cmd/api` 47）
> 状态：SPECIFY → TDD → **已收口（API 1.10.0，门禁 16 段，`moon test` 110 / `cmd/api` 47）**

## 1. 现象：语料写了 `variant`，画出来全一样

`variant4 = [Primary, Secondary, Ghost, Danger]`，语料里用了 **13 处**（全在 Button；初稿写「11 处」是按文本估的，以落盘盒表数为准）：

```lumen
Button { id: "ok",     label: "删除", variant: Danger }      // 删东西的按钮
Button { id: "cancel", label: "取消", variant: Secondary }   // 次要动作
Button { id: "tab_a",  label: "全部", variant: Ghost }        // 标签栏
Button { id: "submit", label: "登录", variant: Primary }      // 主按钮
```

`assets/render/tabs_initial.png`（M2-G 的验收图）里三个 Ghost 标签是**同一种实心蓝**，
`05_dialog` 的「删除」也是蓝——**红线级的危险动作和主按钮长得一模一样**。

原因是链路上断了一节：`parse` 认 `variant`、`check` 校验枚举、`Box` 里**没有承载它的字段**，
`layout_json` 也就吐不出，两个绘制后端只能按 Button 的默认主色画。

这与 D25（`visible` 收了空话）同类，但更隐蔽：`visible` 是没人读，`variant` 是**有人写、没人搬**——
写的人（模型/语料作者）会以为它生效了。

## 2. 目标

1. `Box` 新增 `tone : String`，取值 `primary` / `secondary` / `ghost` / `danger`（小写）。
   来源：节点的 `variant` 字段（`KEnum variant4`）；**缺省 `primary`**（Button 的默认外观不变）。
2. 只有 Button 取 `variant`；其它组件的 `tone` 一律为空串（不假装有语义）。
3. 两个绘制后端按 `tone` 取色，**四个值各有可辨差异**：

| tone | 底 | 字 | 边 |
| --- | --- | --- | --- |
| `primary` | 主色 `#2563eb` | 白 | 无 |
| `secondary` | 浅灰 `#eef2ff` | 主色 | 主色 1px |
| `ghost` | 透明 | 主色 | 主色 1px |
| `danger` | 红 `#dc2626` | 白 | 无 |

4. `renderShape.boxes` 多 `tone` → `apiVersion` 1.9.0 → **1.10.0**。
5. **`variant` 精确拼写**：它是声明侧枚举，`check` 只放行 `Primary|Secondary|Ghost|Danger`，
   其它写法（含 `GHOST`/`ghost`/`Weird`）**整行被拒、节点不进盒表**——不是静默回落 `primary`。
   （这条是实测改出来的：初稿写「大小写不敏感，`GHOST` 也认」，实现里那层 `to_lower()` 永远收不到
   小写输入，属空话。见 §8 与 D27。）

## 3. 非目标

1. 不做主题/换肤（`tone4` 枚举里的 `Primary/Neutral/Warning/Danger` 是另一套词表，本轮不用它；
   两套枚举并存是 schema 的历史包袱，记进诚实边界）。
2. 不做 `sel` 与 `tone` 的组合态（选中的 Ghost 标签如何再区分）——只保证两者**都画得出来**，不设计叠加规则。
3. 不改 `tone` 对布局的影响：`tone` 是纯绘制属性，**不得影响几何**（这是本段的硬判据，用「四种 tone 的按钮同宽同高」验）。
4. 不做渐变、阴影、hover/pressed 态。

## 4. 为什么 `tone` 而不是直接把 `variant` 塞进 Box

`variant` 是**声明语汇**（和 `Primary` 这种 PascalCase 枚举值绑定），`tone` 是**绘制语汇**。
两者现在恰好一一对应，但一旦出现「`Ghost` + 危险色」这种组合，就必须有中间层来拆开——
绘制层不该理解组件的声明枚举。这与 ADR-008「值是状态不是声明」同一条思路：
**声明归声明、绘制归绘制，中间用一层朴素的语义值过渡。**

代价：`boxes` 多一个字段，宿主里读「字段个数」的地方要改（本仓库三处消费方一起改）。

## 5. 测试清单（先红后绿）

| 编号 | 层 | 断言 | 预期红灯 |
|---|---|---|---|
| S18 | 白盒（库包） | `tone_of`：`variant: Danger` → `danger`；不写 `variant` → `primary`；`Text` 写 `variant` → 空串（不假装）；**精确拼写** | 红（字段不存在） |
| A17 | API | `05_dialog` 的 `ok`（Danger）/`cancel`（Secondary）/`submit`（Primary）/`tab_a`（Ghost）四个 tone 各自正确 | 红 |
| A18 | API | **tone 不影响几何**：同一份语料把 variant 从 Primary 改成 Danger，所有盒的 `x/y/w/h` 逐字段相同 | 红（或绿——但必须有这条，防「顺手加了 padding」） |
| 门禁 | `check_api.mjs` 第 16 段 | 16a 四值齐；16b 几何不变；16c 版本 1.10.0 | — |
| 视觉 | 两张截图 | `05_dialog`：删除红、取消浅灰、`09_tabs`：三个标签为描边幽灵 | 目视 |

## 6. 风险与回退

- **风险**：`tone` 空串 vs `primary` 的语义差别会让绘制层出现两条分支。口径定死：**Button 永远有 tone（缺省 primary），其它组件永远空串**。
- **风险**：`ghost` 用透明底，控件在浅灰页面上可能「看不见边界」。回退：给 1px 主色描边（§2 表里已写）。
- 回退判据：若 `06_empty` 之类没有 Button 的屏出现色块，说明空格串分支写错，立即回退。

## 7. 诚实边界

- `variant4` 与 `tone4` 两套枚举并存，本轮只用前者、后者仍未接（它本来就是给 `Card`/`Text` 的色调，没实现）。
- `sel` 与 `tone` 的叠加规则没设计：现在只是「描边 + 底部条」盖在上面，Ghost 上可能偏淡。
- 不做禁用态（`disabled`）、加载态、图标位。

## 8. 实测结果

### 8.1 落点（一条链路，无第二套真相）

| 文件 | 改动 |
|---|---|
| `layout.mbt` | `tone_of(node)`（`Button` 取 `variant` 四值精确匹配，非 `Button` 或没写 `variant` 分别给空串/`primary`）；`Box.tone`；构造处 `tone: tone_of(node)`；`layout_json` 追加 `,"tone":"…"`；`:816` 复制处 `tone: b.tone` |
| `scroll.mbt` | `copy_box`（平移）与 `with_view`（落 `vis`/`clip`）两处复制各补 `tone: b.tone` |
| `tools/paint_layout.py` | 常量 `DANGER=(220,38,38)`、`SECOND_BG=(238,242,255)`；Button 分支按 `tone` 四路取色 |
| `assets/render/lumen_canvas.js` | 同表四路取色（此前是 `rr(…PRIMARY)` 单色，第 45 行） |
| `schema/api-contract.json` | `apiVersion` 1.10.0；`renderShape.boxes` 加 `tone` |
| `cmd/api/api.mbt` | `API_VERSION = "1.10.0"` |
| `cmd/api/api_wbtest.mbt` | 四处 `assert_eq(lumen_version(), "1.9.0")` 改为比对 `API_VERSION` 常量 |

`boxes` 字段序：`…,ph,sec,tone`。

### 8.2 四值与几何不变（实测）

```
"Primary"   -> "primary"    rej=0     ""      -> "primary"   rej=0
"Secondary" -> "secondary"  rej=0     "GHOST" -> 无此盒       rej=1
"Ghost"     -> "ghost"      rej=0     "ghost" -> 无此盒       rej=1
"Danger"    -> "danger"     rej=0     "Weird" -> 无此盒       rej=1
非 Button（Column/Text/Dialog）tone 一律 ""
换 tone 不动几何：Ghost 与 Danger 同为 0,0 120x44
```

真语料 13 个按钮：`primary` 4（submit/buy/go/retry）、`ghost` 7（hdr_more/fav/tab_a/tab_b/tab_c/more/to_top）、`secondary` 1（cancel）、`danger` 1（ok）。
（规格卡 §1 原写「11 处」，实测按落盘盒表数是 13 个按钮——§1 那份是凭语料文本数的，已以此处为准。）

### 8.3 门禁第 16 段（16a–16f）

```
PASS variant 四值各翻成 tone：{"Primary":"primary","Secondary":"secondary","Ghost":"ghost","Danger":"danger"}
PASS 没写 variant → primary；非 Button 的 tone 一律空串
PASS 换 tone 不动几何：Ghost 与 Danger 同为 0,0 120x44
PASS variant 精确拼写：GHOST 被闸门整行拒绝（不静默回落 primary）
PASS 真语料配色到位：删除=danger/取消=secondary，三个标签同为 ghost
PASS 滚动复制处保住 tone：滚后 inner_ghost=ghost / inner_danger=danger，y 已平移
```

同段把 14d 的版本断言从手写 `'1.9.0'` 改成读 `contract.apiVersion`——手写常量会永远绿，读契约才能抓「改语义忘了升版」。

### 8.4 变异检验（`.csiv/mut_m2h.py`，三处全被抓）

| 变异 | 结果 |
|---|---|
| `Ghost` 分支改成 `false && …`（回落主色） | **CAUGHT**：3 条红（四值齐 / 真语料 / 滚动复制） |
| 非 Button 也吐 `primary` | **CAUGHT**：`["primary",["Column:primary","Text:primary","Dialog:primary"]]` |
| `copy_box` 里 `tone: b.tone` 改成 `tone: "primary"` | **CAUGHT**：`["scroll=feed:96","primary","primary"]` |

**两个由变异检验改出来的判据缺陷，记在案：**

1. 想把 `tone: b.tone` 直接删掉来模拟「复制处漏搬」——**编译失败**（`Record fields tone are undefined for type Box`）。
   也就是说「复制时忘搬字段」这类回归已被类型系统挡住，能真正发生的是「搬了个常量」。变异体据此改写。
2. 16f 初版用真语料 `10_feed` 断言「滚动屏按钮 tone 为 ghost」——**改坏了照样绿**。
   查下去才发现 `10_feed` 的 `more`/`to_top` 挂在 `root` 下、**不在 `feed` 容器内**，
   `copy_box` 那条路径上一个按钮都没有。这条断言测的是普通路径，却自称在测滚动复制。
   已改成构造语料（`ScrollView` 内含 `inner_ghost`/`inner_danger`，点 `pull` 真滚 96），改后才抓住 MUT-3。

### 8.5 视觉验收

| 图 | 看到什么 |
|---|---|
| `assets/render/dialog_tone.png` | 「删除」红底白字、「取消」浅蓝底蓝字 1px 描边——不再同色 |
| `assets/render/tabs_tone.png` | 三个标签白底蓝字描边（不再实心蓝），选中的 `tab_a` 有选中描边；页脚 `state=hidden=panel_b,panel_c;selected=tab_a` |
| `assets/render/canvas_live.png` | 11 屏全景、盒合计 94、页脚 API 1.10.0 |
| `assets/render/contact_sheet.png` | Pillow 替身 11 屏，四值配色与 Canvas 同表 |
