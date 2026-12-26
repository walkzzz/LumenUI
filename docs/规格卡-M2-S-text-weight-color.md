# 规格卡 M2-S：`Text.weight` 与 `Text.color`（API 1.21.0）

> 按 CSIV 工序：§1 目标与非目标 → §2 起点事实 → §3 口径（拍板）→ §4 判据 → §5 变异 → §6 实测回填。
> 事实来自 `.csiv/exp_m2s.mjs`（产物 `audit_m2s.json`）。

## §1 目标与非目标

**目标**

1. `Text.weight`（100..900）与 `Text.color`（`Rgb(...)` / `Rgba(...)` / `Named("...")` / 带引号色值）
   真参与绘制：字重真的更粗、颜色真的变。
2. 盒表新增两个字段 `wt`、`ink`（在 `size` 之后），盒 23 → **25 字段**。
3. **96 盒里只有真有 weight/color 的地方变**：其余盒逐字节不变。
4. 建立一张 named 色表（库侧唯一来源），为后面 `Divider.color` / `Icon.color` 复用。

**非目标**

- `Text.max_lines`（截断要量字宽、还要决定省略号位置，与「上色/加粗」不是一个主题）。
- `alignment`（它是布局语义，不是绘制语义；且 `Column.align` 属另一族）。
- 全局主题 / palette 注入：本段只做「用户显式写的色」，不做「主题换色」。named 色表暂时是常量。
- `Divider.color` / `Icon.color` / `Card.elevation` 等其余 20 条 BLIND。

## §2 起点事实（实测）

`exp_m2s.mjs` 实测（API 1.20.0）：

| 声明 | rejected | 盒表与 base 逐字节相同 |
| --- | --- | --- |
| `weight: 400` | 0 | **是** |
| `weight: 700` | 0 | **是** |
| `color: Rgb(214, 48, 49)` | 0 | **是** |
| `color: Named("error")` | 0 | **是** |
| `color: Named("on_surface_variant")` | 0 | **是** |

绘制源码剥注释后，**两侧都没有一处读 `weight`/`color`**（`b.weight`/`b["color"]` 全无命中）。
闸门侧三个写法都 `rejected:0`——即：**闸门认，链路不认**（与 M2-K/M2-N/M2-P 同族）。

语料里的实际损失（`probe/lumen-lab/assets/screens_lumen/*.lumen`）：

| 屏 | 丢的 |
| --- | --- |
| 01_login | `title weight:600`、`hint color:Named("on_surface_variant")` |
| 02_product_list | `hdr_title weight:600` |
| 03_detail | `name weight:600`、`price weight:700 + color:Rgb(214,48,49)` |
| 04_settings | `sec1 color:Named("on_surface_variant")` |
| 06_empty | `t weight:500`、`s color:Named("on_surface_variant")` |
| 07_error | `t weight:600`、`s color:Named("error")` |
| 08_profile | `name weight:600`、`bio color:Named("on_surface_variant")` |

共 **12 处 `weight` + 6 处 `color`**。

`color` 的原始文本在 `node.fields` 里是**未解引的原文**（`str_field` = `unquote(raw)`），
所以 `Rgb(214, 48, 49)` 拿到的就是这串文本——解析（构造器 → 十六进制）必须在库侧做。

## §3 口径（拍板）

1. **盒字段名 `wt` / `ink`**，插在 `size` 之后（键序 `… label, sub, tr, src, size, wt, ink, sel …`）。
   三者都是「这行字长什么样」，相邻便于人读。
2. **`wt = 0` 表示「没写」，不表示「字重 0」**。绘制层 `w = wt == 0 ? 400 : wt`。
   理由（E86）：若缺省就填 400，则**全部 96 盒**都要多一个 `wt:400`，「补一个字段」会动所有既有盒，
   像素回归断言全部要重写。哨兵值让「没写」与「写了 400」在盒里可区分，而绘制结果相同。
3. **`ink` 存规范化十六进制 `#rrggbb`，不存声明原文**。
   `Named("x")` 由库侧色表解析；`Rgb(r,g,b)` / `Rgba(r,g,b,a)` 取前三通道；带引号色值原样（校验已过）。
   解析不出来（未知 named）→ `""`（回落缺省墨色）。理由（E87）：绘制层不许持有「声明枚举 → 颜色」的
   映射（E76 的延长线），否则每加一个宿主就多一份色表，且两份必然漂移。
4. **显式 `ink` 覆盖 `tone`**：`tone` 是「角色」（绘制层决定色），`ink` 是「用户指定的色」（用户决定色）。
   同时写时以 `ink` 为准。本段 `Text` 没有 `tone`，但口径先立，后面 `Button`/`Badge` 会用。
5. **字重只有两档渲染**：`wt >= 600` → 粗，否则常规。理由：两侧都没有真正的可变字重字体
   （canvas 只能用 `bold` 关键字，Pillow 只有 msyh.ttc 单字重）。写「支持 9 档」是**做不到的承诺**
   （D27 的同一类病：规格凭想象写宽）。判据也只断「粗/常规两态可区分」，不断「700 与 800 不同」。
6. **`ink` / `wt` 不进状态串**：只来自声明（同 `tone`/`prog`/`sub`/`tr`）。
7. **版本 `1.21.0`**。

## §4 判据（新增 E86 / E87）

- **E86 补字段不许动既有盒**：新增一个「未写必须有哨兵值」的字段时，96 盒的**逐字节对照**必须
  只在真有该字段的地方变。判法：`check_api` 断言「不写 ≡ 写哨兵值」逐字节同盒 + 11 屏盒数不变。
- **E87 语义色在库侧解析，绘制层只吃具体值**：`Named("error")` → `#dc2626` 这一步发生在库侧；
  绘制层源码里**不许**出现 `'error'`/`'on_surface_variant'` 这类声明名（`check_api` 剥注释后断言）。
  理由：两份色表必然漂移，而漂移只在「某个 named 改了值」时才看得见——那时已经上线了。

## §5 变异（实现后执行，逐条绑定唯一能看见它的门）

| 编号 | 变异（实测版） | 应由哪道门抓到 | 结果 |
| --- | --- | --- | --- |
| MUT-1 | `emit` 不填 `wt` | 27b 原样进盒 | CAUGHT |
| MUT-2 | `emit` 不填 `ink` | 27b | CAUGHT |
| MUT-3 | `wt` 缺省填 400（丢掉哨兵） | 27f 哨兵 | CAUGHT |
| MUT-4 | `Named("error")` 解析成 `#dc2727` | 27c named 解析 | CAUGHT |
| MUT-5 | `Rgb` 通道顺序反（b,g,r） | 27e 通道 | CAUGHT |
| MUT-6 | 未知 named 回落成**原串**（把声明名写进盒） | 27d 未知色回落 | CAUGHT |
| MUT-7 | canvas 拿到 `wt` 但不用（`b.wt * 0`） | **27i 传参断言**（原写「像素」，绑错门，见 6.4） | CAUGHT（首跑 MISS） |
| MUT-8 | Pillow 侧不加粗（stroke=0） | 像素：粗字笔画 ≥ 常规 ×1.15 | CAUGHT |
| MUT-9 | canvas 自己持有 named 名（E87 违规） | 27i 源码断言 | CAUGHT |
| MUT-10 | `hex2` 钳位上下限写反（负→ff、超→00） | `moon test` A85 越界钳位 | CAUGHT（补测后加） |

**实测 10 / 10 CAUGHT**（`.csiv/mut_m2s.py`）。

## §6 实测回填

### 6.1 先红（先写用例，跑出真断言红）

| 用例 | 断言 | 红的形态 |
| --- | --- | --- |
| A68 | 写 `color` 的屏与不写的屏**不可能**逐字节相同 | `assert_true` 假 —— 两串完全相同（`rejected=0`、盒表无差异） |
| A69 | 写 `weight: 700` 与不写必须可区分 | 同上 |

首跑 **188 tests / 2 红**，红的是真断言（不是编译失败、不是 Error）。这是「闸门认、链路不认」的第六例：
`color`/`weight` 在 `node.fields` 里原样存着（`color` 甚至是未解引原文，`Rgb(214, 48, 49)` 就是一串文本），
布局核一个都没读。

### 6.2 机械改动（字段扩散的必然代价）

`Box` 加两个字段 → **所有字面量构造点编译失败**，逐处补：`layout.mbt` 3 处、`scroll.mbt` 2 处；
`emit` 补两行、`layout_json` 插两段、`layout_json` 的键序断言跟着改；`API_VERSION` 一处、
两个硬写版本的旧用例各一处、契约 JSON 三处（版本 / boxes 模板 / dispatchRules 36 条）。

**JSON 拼接踩坑**：插段时把上一字段的闭引号吃掉，产出 `"ink":"#d63031,"sel":false`（少一个引号），
`JSON.parse` 崩在 position 219。诊断用 `.csiv/peek_m2s.cjs` 打印原始串（不猜、直接把字节摆出来）；
修法 `esc(b.ink) + "\",\"sel\":"`。**教训**：手拼 JSON 时字段值必须自己闭合引号，
不能依赖「上一段末尾那个引号」。

### 6.3 门禁（新增/变更项）

| 门 | 变更 | 实测 |
| --- | --- | --- |
| `check_api` | 新增第 27 段 27a–27j | **149 项 RESULT OK** |
| `check_paint` | 40 → **43 项**（红字带红 ≥30 / 无 `color` 同一带红 ≤2 / 加粗笔画 ≥ 常规 ×1.15） | 43 项红 0 |
| `check_tests` | 下限 186 → **204** | 实际执行 204 |
| `gate.py` | 8 道 | 全绿 |
| `moon test` | wasm-gc + js 双后端 | **204/204** |
| `cmd/api` | | **72/72** |

27i 是本段最值得记的一条：它断言的是**「两侧都读，且 canvas 把 `b.wt` 原样传给 `text()`」**，
不是「源码里出现过 `b.wt`」——前者能区分目标实现与兜底实现（E83），后者不能（见 6.4）。

### 6.4 四处偏差（实测推翻了事先写的东西）

1. **MUT-6 的措辞写错了**：§5 初版写「`ink` 只在 Text 生效的判据被放宽」，这是**判据**的变异，
   不是**实现**的变异。实现层真正的同类变异是「未知 named 回落成原串」——把声明名写进盒，
   于是 `ink` 里出现 `on_surface_variant`，E87 直接被踩。改的是变异体，不是判据。
2. **MUT-7 首跑 MISS，且是两层原因**：① 靶门绑在 `check_paint`，而那道门只渲染 Pillow 替身，
   **永远看不见 `lumen_canvas.js` 的变异**（M2-Q MUT-7 的同型错：变异与门之间没有因果关系）；
   ② 27i 原判据「剥注释后源码里出现过 `b.wt`」对 `b.wt * 0` 仍然为真。修法：27i 加 `wtPass`
   （`case 'Text'` 块体内 `/,\s*b\.wt\)/`），MUT-7 靶门改 `check_api` → 全量 10/10。
   这条沉淀出 **E88**。
3. **覆盖率第一版 0.806 是「假低」**：13 行未覆盖里，`named_ink` 的 `primary`/`on_surface`/
   `outline`/`surface` 四条是**没人用**的映射（语料只用 `error` 与 `on_surface_variant`），
   `hex_digit` 与 `hex2` 各钳一次位（`hex_digit` 只被 `hex2` 调用，是重复）。删掉这 8 行 +
   内联钳位后 0.8679；再补 A80–A85 六条**畸形 `color`** 用例 → **0.9623（51/53）**。
   这两步方向相反但都对：**不可达的代码删掉，可达但没测的分支补测**。
4. **A80–A85 第一版六条全 Error**：用 `content:` 拼声明（`Text` 的键是 `text`），且绕开了
   统一的 `m2s_src` 构造。改用 `m2s_src(extra)` 后 5 条立绿，剩 A81（`color: Named` 无引号）
   仍 Error —— **闸门会拒这种写法，根本造不出这种声明**。于是 A81 降级为函数级断言
   `ink_of_raw("Named") == ""`（`String` 层照样不许崩、不许编颜色）。
   **教训**：测「非法输入」时要先分清是**声明级非法**（闸门管）还是**值级畸形**（库侧管），
   前者用函数级用例，后者用声明级用例。

### 6.5 度量

| 指标 | 值 | 口径 |
| --- | --- | --- |
| `p` | 1.0 | 204/204 + 72/72 = 276/276 |
| `c` | 0.9623 | 51/53 可测新增行（2 行为 coverage 行号映射噪声，见 6.7） |
| `τ` | 0.0131 小时 | `tools/mttr.py`，样本 41 条 |
| `e` | 0.0（carried） | 可判 68/85 = 80.0%，恰好够线 |
| `H` | **0.3521 healthy** | 权重重归一（实测无 `tfb`/`f`） |

`H` 比 M2-R 的 0.3626 略降，全部来自 `c` 从 1.0 → 0.9623：**这是诚实代价**，
不是退步（M2-R 的 1.0 建立在 7 行新增上，本段 53 行）。

### 6.6 语料实证

11 屏重落盘后（API 1.21.0）：`03_detail` 的 `price` 变成 `wt=700 ink=#d63031`（红粗 `¥ 189`）、
`02_product_list` 的 `hdr_title` 是 `wt=600`，其余盒的 `wt/ink` 全为哨兵（`0` / `""`）。
`assets/render/canvas_live.png` 重截，页脚 **`API 1.21.0`**、`屏数 11 · 越界 0 · 盒合计 96`；
图上 `02_product_list` 的 `¥ 189`、`03_detail` 的 `¥ 189` 已是红粗，`hdr_title`「为你推荐」已加粗。
验收图 `assets/render/text_accept.png`（2520×2000@2x，8 格）。

### 6.7 欠账（如实记账，不假装解决）

1. **先红纪律欠账**：`check_paint` 的三条 Text 像素断言是**实现之后**补写的，没有先红。
   用例层的先红（A68/A69）是足的，像素层不是。
2. **canvas 侧仍无像素级判据**（M2-H 起的长期债）：`wt`/`ink`/`tone`/`prog`/`frac`/`sub`/`tr`
   在 canvas 侧全部只有源码审计。MUT-7 只能靠 27i 的传参断言守，靠的是**正则**而不是像素。
   要做真像素需在门禁里跑 headless Chrome 取像素，代价与稳定性都还没量（`check_pages` 目前
   只做静态自洽检查）。
3. **2 行覆盖率噪声**：`layout.mbt` 371（`match first_quoted(t)` 的 match 头）与 388（空行）
   行计数为 0，但同一 match 的两个臂分别被 A72（`Named("error")` → `#dc2626`）与
   A81（`ink_of_raw("Named")` → `""`）钉住 —— **行计数与断言冲突时以断言为准**，
   因为断言若没走到，取到的值就不会对。
4. **`Named` 只有两个名字**：`primary`/`on_surface`/`outline`/`surface` 是「以后大概用得到」
   的映射，本段按「不可达代码不该存在」删掉了。加回来时必须同时带用例。
