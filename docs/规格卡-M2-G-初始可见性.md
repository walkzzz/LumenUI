# 规格卡 M2-G：`visible: false` 的语义（初始可见性）

> 风险档位：**M**
> 前置：M2-F（API 1.8.0，11 屏 100 盒 101 行，`moon test` 104 / `cmd/api` 45）
> 状态：SPECIFY → 待 TDD

## 1. 起因：一个字段收了一年空话

`schema/lumen-schema.json` 的 `common` 里从 M0-A 起就有 `visible`（KBool）。
实际检索整个库：**没有任何一行代码读它**——布局不读、渲染不读、命中不读。
`check` 照 schema 校验类型（`visible: 1` 会被拒，`lumen_wbtest.mbt:207` 还专门测了这条），
于是它成了一类更坏的缺陷：**语法闸门放行了一个什么也不做的字段**。

语料作者（往往就是模型）写 `visible: false` 会得到完全正常的渲染，什么提示也没有。

D24 是它的可见后果：`09_tabs` 首帧三块面板同时显示，因为面板互斥只能靠 `on_tap` 里的
`hide:panel_b;hide:panel_c` 表达，而**空状态里没有任何 panel 在 `hidden`**。

## 2. 目标

1. `visible: false` 的真语义 = **该节点及其子树初始不可见**，等价于「初态 `hidden` 含该 id」。
   `visible: true` 与不写等价（幂等，不许有副作用）。
2. `lumen_render` / `lumen_layout` / `lumen_hittest` 都按初态渲染：不可见节点不出现在盒表、不参与命中。
3. `renderShape` 新增 `state` 字段：**渲染这一帧所用的初态**（`""` 或 `hidden=a,b`）。
   宿主把它递回 `lumen_dispatch` 就能从同一帧继续——首帧与点击同源，这是本段的核心验收。
4. `09_tabs` 的 `panel_b`/`panel_c` 加 `visible: false`：首帧只有一块面板。
5. 零 schema 变更？**没有做到**——实现中发现缺了对称的另一半，见 §2.1。
   最终：`common` 加 `selected`（KBool，`fieldsTotal` 325→**346**），`renderShape` 多 `state` → `apiVersion` 1.8.0 → **1.9.0**。

## 2.1 半路加进来的一半：`selected: true`

改 `play.js` 时撞上真相：它原来写着

```js
state = corpus[idx].name === '09_tabs' ? 'hidden=panel_b,panel_c;selected=tab_a' : '';
```

注释还写着「演示用的初始状态由宿主给：库里不写死哪个标签默认亮」。**这句话是 D24 的同谋**：
宿主要给初态，就得知道「这一屏有哪几个标签、默认亮哪个」——那是屏的内容，宿主不该懂。

所以 `visible:false` 只解决了一半。另一半是**初始选中**，而它同样没有声明手段（`selected` 当时也不在 common 里）。
只修一半的结果是：面板对了，但没有一个标签亮着，用户看不出「现在是哪一页」。

于是加了 `selected: true`，与 `visible: false` 完全对称，两者一起由 `init_state(nodes)` 折成一个 `UiState`，
`render` 用 `encode_state` 回出去（格式就是既有的 v4 串，没有新语法）。
`play.js` 里那行写死被删掉，宿主不再需要知道任何屏的内容。

**回归发现**：门禁第 9 段原本有一条「空状态下 sel 必须全 false（不许默认选一个）」。这条现在**改写**而不是删除：
改成「只有声明了 `selected:true` 的才亮，没声明时一个都不许亮」——保留它防止「全亮」的反向风险。

## 3. 非目标

1. **不做** `visible_when` 条件表达式（按状态求值的可见性）。`visible` 只是**初值**，运行期由 `hidden` 段接管。
2. **不做**「`visible:false` 的节点变成 `vis=false` 留在盒表」。`vis` 仍专指「滚出视口」；
   初始不可见是**摘掉**，与 `hide` 完全同一套语义（少一套就少一处漂移）。
3. **不做**嵌套冗余的自动去重以外的规范化：子节点自己也写 `visible:false` 时，
   只保留最上层那个 id（否则 `hidden` 段会写一堆冗余 id，回读时看不出「谁才是根」）。
4. **不改** `dispatch` 的入参形状：初态只能从 `render` 拿，不从源码现算。

## 4. 为什么是 `state` 字段而不是新导出

宿主现在调 `lumen_render(source)` 拿几何。若 `visible:false` 只影响这一帧的几何，而宿主手上的
`state` 是空串，那么**第一次点击就会把面板全放出来**——初态与运行态不同源，等于又造一个「点了就坏」。

三个候选：
1. 新增 `lumen_mount(source)` 返回 `{state, boxes}` —— 多一个导出、多一次跨界，且与 `render` 语义重叠。
2. 让 `dispatch` 接受空 state 时现算初态 —— 等于把「初态」这个概念复制进第二条代码路径，必然漂移。
3. **`render` 直接返回 `state`** —— 一条通道、一个真源；宿主本就该保存上一次的 `state`（契约第 8 条）。

选 3。代价：`renderShape` 多一个字段，`apiVersion` 升 1.9.0（形状变了，按 M1-B 的口径必须升）。

## 5. 测试清单（先红后绿）

| 编号 | 层 | 断言 | 预期红灯 |
|---|---|---|---|
| S16 | 白盒（库包） | `init_hidden`：`visible:false` 的节点与整棵子树被摘；只保留最上层（子也写了 `visible:false` 不重复出现）；`visible:true` 无副作用 | 红（函数还不存在 / 语义未实现） |
| S17 | 白盒（库包） | `hidden_state(init_hidden(nodes))` 与「手动写 hidden 再 filter」的盒表逐字段相同 | 红 |
| A15 | API | `09_tabs` 首帧：`panel_a` 在、`panel_b`/`panel_c` 不在；`state` 非空且等于 `hidden=panel_b,panel_c` | 红（首帧三块全显） |
| A16 | API | 把 `render` 返回的 `state` 递给 `dispatch` 点「已支付」：面板换到 `panel_b`，且没有「全显」的中间态 | 红 |
| 门禁 | `check_api.mjs` 第 15 段 | 15a 初态生效；15b 最上层去重；15c render→dispatch 同源；15d 版本 1.9.0 | — |

## 6. 风险与回退

- **风险**：`render` 多返回一个字段，读 `boxes` 的宿主不受影响；读「字段个数」的宿主会受影响（本仓库内三处消费方一起改）。
- **风险**：`visible:false` 一旦有语义，历史上写过它却没指望生效的语料会变样。检索本仓库语料：**零处使用**（只有一条负例测试写 `visible: 1`），所以没有回归面。
- 回退判据：若 A16 出现「点一次面板全出来」，说明初态没被折进 `state`，立即回退而不是打补丁。

## 7. 诚实边界

- `visible` 只是**初值**。运行期要动态切换仍靠 `hide`/`show`；二者共用同一套 `hidden` 段，没有第二套真相。
- 不做「不可见但占位」：`visible:false` 摘掉之后兄弟会补位，与 `hide` 一致。
- 不做动画/过渡：`enter`/`exit` 字段仍是声明式的占位（同样没有执行者，本轮不动，另记）。
- `09_tabs` 修好之后，「标签栏 + 面板」才算真的能首帧正确；但**标签与面板的配对关系仍是语料手写的**，没有 `tabs` 组件语义。

## 8. 实测结果

**红灯**
- S16/S17 首跑是编译红（`init_hidden` 不存在，`[4021]`），实现后一次转绿。
- A15/A16 首跑连带 4 条既有版本断言红（`"1.9.0" != "1.8.0"`）——升版必踩，已按 M2-E 的做法改成自证。
- 加 `selected` 后门禁第 9 段红（`空状态下出现了 sel=true`），按 §2.1 改写判据（不是删）。
- `build_viewer` 红（`09_tabs: 盒数 9 vs 15`）：js 后端 `cmd/web` 没走初态。这正是「双后端一致」门禁的价值——
  **只要有一处忘了折初态，它会立刻把两个后端的盒数摆在一起**。

**实现**
- `layout.mbt`：`bool_field`（布尔取值的唯一入口，`true`/`false` 之外回落默认值）。
- `event.mbt`：`init_hidden`（只留最上层，按文档顺序）、`init_selected`、`init_state`（合成 `UiState`）。
- `api.mbt`：`lumen_render` / `lumen_layout` / `lumen_hittest` 三处统一 `init_state` → `filter_hidden` → 布局 → `mark_selected`，
  `render` 用 `encode_state(st0)` 回 `state`。
- `render.mbt`（native 落盘）与 `cmd/web/main.mbt`（js 屏表）同样处理，`layout_*.json` 多一个 `state` 字段。
- `corpus.mbt`：`panel_b`/`panel_c` 加 `visible: false`，`tab_a` 加 `selected: true`。
- `assets/render/play.js`：删掉写死 09_tabs 初态的那行，改用 `r.state`。

**绿灯**
- `moon test` **108/108**、`moon test -p cmd/api` **47/47**。
- `check_api.mjs` **15 段** RESULT OK；`check_pages` pages=3 errors=0；`build_viewer` 11 屏 native==js（09_tabs 9 盒）。
- 11 屏盒合计 100 → **94**（09_tabs 15→9：首帧只画一块面板）。
- `09_tabs` 落盘：`state=hidden=panel_b,panel_c;selected=tab_a`、9 盒、`sel` 只在 `tab_a`。

**契约**
- `apiVersion` 1.8.0 → **1.9.0**；`renderShape` 加 `state`；`dispatchRules` 20 → **21** 条（`visible`/`selected` 是初态，运行期由状态段接管）。

**诚实边界（新增）**
- `selected: true` 只表达「初始亮哪个」，**不做**分组校验：两个同父兄弟都写 `selected:true` 也会照单全收（真的会两个都亮）。
  要防这条得引入「组」的概念，本轮不做，已登台账。
