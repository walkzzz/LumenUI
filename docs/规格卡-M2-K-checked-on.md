# 规格卡 · M2-K `Checkbox.checked` / `Switch.on`：首帧的开关态

> 前置：M2-J（API 1.12.0，11 屏 96 盒，`moon test` 122 / `cmd/api` 51，门禁 7 道）
> 本段目标版本：**API 1.13.0**
> 方法论：CSIV（controlled-sdd-tdd-cybernetics-engineering）

## 1. 现象：三个组件能画、不能读、不能点

`Tabs` / `Checkbox` / `Switch` 在 **11 屏语料里 0 处使用**（`.csiv/exp_m2k_scan.py`）：
`active` 0 次、`checked` 0 次、`on` 0 次。先要回答的不是「字段有没有被执行」，
而是「这三个组件到底能不能渲染」。

实验一 `.csiv/exp_m2k.mjs`：**能**。布局完全正常，尺寸合理。

```
Tabs      x=16 y=16  w=328 h=40   ← 满宽条
Checkbox  x=16 y=64  w=140 h=32
Switch    x=16 y=104 w=140 h=32
Button    x=16 y=144 w=120 h=44   ← 对照
```

实验二 `.csiv/exp_m2k2.mjs` + 控制变量复测 `.csiv/exp_m2k3.mjs`（同一 label，只改 checked/on/active）：

```
=== 控制变量：只有 active/checked/on 不同，其余逐字相同 ===
  Checkbox: true vs false → 盒完全相同？ true
  Switch:   true vs false → 盒完全相同？ true
  Tabs:     0 vs 2        → 盒完全相同？ true
    三者的 state 都是 ""
```

盒表字段：`id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec,tone,en`
——**没有 `checked`、没有 `on`、没有 `active`**。

实验三：点这三个组件 → `handler=""`、`handled=false`、`state=""`。**点了什么也不发生，state 都不进。**

实验四（读源码）：绘制层**有** `case 'Tabs'` / `'Checkbox'` / `'Switch'` 分支，但：

| 组件 | 现在画什么 | 问题 |
| --- | --- | --- |
| `Checkbox` | 永远一个**空方框** + 文字 | `checked: true` 也是空框 |
| `Switch` | 永远「**开着**」：蓝底 + 白圆在右 | `on: false` 也是开——**看不出区别，所以看不出错** |
| `Tabs` | 白底 + 底部一条灰线 | 连段都不画，`count` 没用 |

**`Switch` 这一条最狠**：它有默认外观，而默认外观是「开」。写 `on: false` 的人得到的是「开」，
且没有任何视觉线索提示这不对——与 D24（坏的只有首帧）、D33（缺陷被写成基线）同族。

## 2. 为什么必须收口

`checked` / `on` 是 `KBool`、闸门会校验拼写，但**没人读**。危害与 M2-J 同级但更隐蔽：

- 「已同意隐私协议」的复选框默认勾上 → 用户以为自己在勾，实际库从来没画过勾；
- 「关闭推送」的开关写成 `on: false`，画出来是开 → **设置页的语义被反着显示**；
- 与 M2-J 的差别：M2-J 是「点得动但该拦住」，这里是「画得出来但画错了」。前者出事有动作日志，
  后者只有肉眼看得出——而肉眼看的人恰好不知道源码写的是什么。

## 3. 目标

1. `Box.on : Bool` —— 「这个组件自己的开关是不是开着」。
   `Checkbox` 读 `checked`、`Switch` 读 `on`，其余组件恒 `false`（不是 `true`：默认「没开」才不误导）。
2. `layout_json` 末位吐 `,"on"`。
3. 三处重建（`copy_box` / `with_view` / `mark_selected`）都要带 `on`，漏一处滚动后就丢。
4. 绘制层两侧：`Checkbox` 有勾/空框两态、`Switch` 有开/关两态（关=灰底、圆在左）。
5. `Tabs` 不动（见 §4）。
6. 契约 1.12.0 → 1.13.0，`boxes` 末位再加 `on`。

## 4. 非目标（本段明确不做，写清理由）

- **`Tabs.active`**：`active` 是**索引**，要表达「第 N 段高亮」必须先有「段」这个实体。
  而盒表里 `Tabs` 是**单个盒**（`count: 3` 只影响画几条线），段根本不存在，也就无法被命中、被选中。
  做 `active` = 先把 `Tabs` 的布局模型展开成 N 个子盒（牵动几何、命中测试、裁剪、滚动），
  是另一个量级。本段明确不做，记入诚实边界。
- **点一下翻转**：那要新增 state 段（`checked=cb,sw`）与动词（`check`/`uncheck`/`togglecheck`），
  属于独立设计（M2-L）。本段只做**声明侧初态 + 首帧画对**，与 M2-G（`visible`/`selected` 初态先行）同构。
- **`on_change` 的绑定执行**：绑定了谁、点一下触发什么，属于 M2-L 的动作侧。
- **`Slider.value`、`ProgressBar` 的值**：同族但不在本段。

## 5. 测试清单（先红后绿）

| 编号 | 断言 | 说明 |
| --- | --- | --- |
| S25 | `on` 三态：`Checkbox{checked:true}` → `on=true`；`{checked:false}` → `false`；不写 → `false`；`Switch{on:true}` → `true`；非 Checkbox/Switch → 恒 `false` | 逐项比 id/bool，不靠 `includes`（E55） |
| S25b | 滚动复制保住 `on`（`ScrollView` 内含 `Checkbox{checked:true}`，真滚 96 后 `copy_box` 路径仍 `on=true`） | 复制路径漏一处就丢，M2-H 的 S 同型 |
| S25c | 控制变量：同 label、只改 `checked` 的两个盒，**只有 `on` 不同**（其余逐字节相同） | 这条是「差异来自哪」的判据，挡「我以为是 checked 生效、其实是别的字段」 |
| A23 | 跨边界：`lumen_render` 吐 `"on":true` 且 `"on":false` 同时出现 | 带前缀上下文，不数裸出现次数（E55 第四次教训） |
| A24 | 不写 `checked`/`on` 时 `"on":false`，且 `Switch` 不许被画成开（Pillow 侧像素） | 反向判据 |
| 门禁 19a | `Checkbox{checked:true}` 与 `{checked:false}` 的盒只有 `on` 不同 | 同 S25c，放在门禁层挡回归 |
| 门禁 19b | `Switch{on:false}` 的 Pillow 像素底色是**灰**、不是主色蓝 | 这条直接抓「永远画成开」 |
| 门禁 19c | 真语料 11 屏仍 0 拒绝、96 盒、全部 `on=false` | 语料零 `checked`/`on`，不许有新副作用 |
| 门禁 19d | 第 7 道 `check_paint` 扩到 Checkbox/Switch 两态 | 两侧同表，像素级 |

## 6. 风险与回退

| 风险 | 处置 |
| --- | --- |
| `on` 对非 Checkbox/Switch 恒 `false`，与 `en` 的「恒 `true``」方向相反 | **故意如此**：`en=true` 表示「不拦」，`on=false` 表示「没开」。两者默认值不对称是语义决定的，写进契约与注释 |
| 契约再加一个末尾字段，宿主按位置解包会错位 | 升 minor 1.13.0；`boxes` 末尾追加是兼容的做法（旧宿主多读少读一个尾字段通常不炸） |
| 绘制层两侧漂移 | 第 7 道 `check_paint` 扩到四态（Checkbox 勾/空 × Switch 开/关） |
| 只做初态会让人觉得「点不动」 | 明确写进 §4 与诚实边界：**本段只保证首帧**，动作侧是 M2-L |

## 7. 诚实边界

- **点一下不翻转**：`dispatch` 对 `Checkbox`/`Switch` 仍然 `handled=false`。首帧对了，交互还没做。
- **`Tabs.active` 完全没做**：理由见 §4，它需要先有「段」。
- **`on` 对非 Checkbox/Switch 无意义**：恒 `false`。绘制层不能靠 `on=false` 判断「这是个关着的开关」，
  必须先看 `kind`——与 `en` 的陷阱同型但方向相反。
- **宿主绕过**：宿主自己拿盒表画、不读 `on`，那画成什么样由宿主决定。库只保证盒表里有这个事实。
- **`checked` 与 `selected` 是两件事**：`selected` 是「选中的一项」（同父互斥），`checked` 是
  「这个开关开着」（可以全开）。本段不把两者打通，也不给 `Checkbox` 加 `selected` 语义。

## 8. 实测结果

### 8.1 判据全绿

| 门 | 结果 |
| --- | --- |
| `moon test` | **126/126**（新增 S25/S25b/S25c/S25d 四条） |
| `moon test -p cmd/api` | **53/53**（新增 A23/A24 两条） |
| `check_api.mjs` | **19 段 RESULT OK**（新增 19a–19f 六段） |
| `check_paint.py` | **12 项，红 0**（原 5 项 + Checkbox/Switch 六项 + 1） |
| `check_tests.py` | 基线升到 **126** / cmd/api **53** |
| 11 屏语料 | **96 盒、0 拒绝行**（19e 钉住「语料零 checked/on」） |
| `check_pages` | pages=3 errors=0 |
| `check_ledger` | RESULT OK（61 条 / 54 闭） |
| `gate.py` | **7 道全绿 rc=0** |

### 8.2 三个方向各有一条判据自己会红

这是本段与 M2-J 最大的不同。M2-J 的 MUT-1 与 MUT-2 输出完全相同，只能靠 `verify_mut2.py` 单点复验；
本段四处变异各有专属判据，且失败输出可区分：

| 变异 | 被谁抓 | 报什么 |
| --- | --- | --- |
| MUT-1 `on_of` 恒 `true` | `check_api` **19a** | `[true,true,[]]`（两盒都 true，差异键集合空） |
| MUT-2 `on_of` 恒 `false` | `check_api` **19a** | `[false,false,[]]`（同上但两盒都 false） |
| MUT-3 `copy_box` 的 `on` 写常量 | `moon test` **S25b** | `m2k_wbtest.mbt:90 FAILED: false is not true` |
| MUT-4 Switch 绘制忽略 `on` | `check_paint` | `[FAIL] Switch 关着是灰轨道` |

`[true,true,[]]` 与 `[false,false,[]]` 一字之差、方向相反，说明 19a 判的确实是「`on` 这个字段的取值」，
不是「有没有差异」。

### 8.3 一个新发现的流程缺陷（已修在脚本里）

首轮跑 `mut_m2k.py`，MUT-1/2/3 全部被 **`moon test`** 抓住，而 `check_api` 全绿。

原因：`check_api.mjs` 读的是构建产物 `assets/render/lumen_api.js`，不是源码。
改 `layout.mbt` 不重建，门禁看不见变异。

**「被另一道门抓住」不等于「这道门有效」**——如果只看 `CAUGHT 4/4` 就收工，
第 19 段的六条断言在本段等于没人验过。修法是在变异脚本里加 `rebuild(path)`：
变异落在 `probe/lumen-moon/**` 下就先 `moon build` 两个 target 再 `Copy-Item` 产物。
加完之后 MUT-1/2 立刻改由 19a 抓住，输出如上表。这条固化为 **E62**。

### 8.4 色值漂移（E61 的实证）

`paint_layout.py` 里原本没有 `LINE` 常量，最接近的是 `BORDER=(209,213,219)`；
canvas 的 `LINE` 是 `#cbd5e1`=`(203,213,225)`。差 6/2/6，肉眼「看不出」。
第一版图省事写了 `track = PRIMARY if on else LINE`，直接 `NameError`；
如果当时「就近」改成 `BORDER`，12 项像素断言里带颜色比对的那些会全部静默偏色，
而画面看上去完全正常。最终显式加 `TRACK_OFF=(203,213,225)` 并在注释里写明与 js 的 `LINE` 同值。

### 8.5 判据自己站错位置（三次）

`check_paint` 新增的六项里，首轮红三项，全部是**判据取点/方向错**，不是实现错：

1. 「Checkbox 勾上是主色填充」取 `(8,16)`——正好压在两段折线白勾的线上。
2. 「Switch 关着是灰轨道」取 `(6,16)`——关态白圆钮在 `x+2..x+22`，这一枪打在圆钮里。
3. 「Switch 关着圆钮在左」写成 `near(..., WHITE) is False`——而实际就该是白，方向写反。

三次都提示同一件事：**读像素的判据，取点前要先在脑子里过一遍这个盒子会画出什么**。
盲取中央 = 大概率戳到标签或图形主体。

### 8.6 度量

| 项 | 值 | 说明 |
| --- | --- | --- |
| `p` | **0.2222** | 18 条新判据里 4 条首轮红（19f 变量名 + 上述三条取点） |
| `c` | 1.0 | 分母真实（`measurableLines=5`、`covered=5`），非「分母为 0 算 1.0」 |
| `d` | 5.8 | 沿用（窗口内无新缺陷行变化） |
| `e` | 0.0 | 可判覆盖率 53/61 = 86.9%；新增三条全是 `pre-release` |
| `τ` | 0.0209 h | 23 个 major+ 样本，`tools/mttr.py` |
| `tfb` / `f` | null | 未接 CI / 无线上灰度 |
| **`H`** | **0.2181** | `band=healthy`，`weightRenormalized=true`（缺 tfb、f） |
| `loopValue.rate` | 0.537 | 54 闭 / 29 沉淀 |

`c=1.0` 的支撑很薄，必须诚实标注：本轮改动 171 行，但落在覆盖率语句集里的只有 5 行
（`layout.mbt`），其余 138 行是 js / json / py，`moon coverage` 看不见。
这个 1.0 只说明「MoonBit 侧改动的可测部分全覆盖」，不能读成「本段全部改动都被测到」。

### 8.7 诚实边界（§7 的补充）

- **`on` 只是首帧事实**：点一下仍然 `handled=false`、`state` 不变。翻转要新增 state 第五段与动词，留给 M2-L。
- **`09_tabs` 那一屏不是真 `Tabs`**：语料用 `Row` + 三个 `Button` 手搓，所以「11 屏 96 盒」里没有一个真 `Tabs`。
  这也正是 D34/D35 能活这么久的原因——真组件在语料里零使用。
- **`enabled_accept.png` 的版本文字仍是 1.12.0**：那是 M2-J 的历史证据，不改；
  本段的视觉证据是 `assets/render/checked_accept.png`（API 1.13.0），全景是 `canvas_live.png`。

