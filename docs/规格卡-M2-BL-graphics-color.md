# 规格卡 M2-BL：图形件颜色落地（`Divider.color` / `Icon.color` → 盒 `ink` → 两侧绘制）

> 阶段：M2-BL ｜ 契约：**1.43.0 → 1.44.0**（渲染行为扩展；盒仍 **40** 字段 / `dispatchRules` 仍 **53** / `keyRules` 10 / 导出 13 / 语义 15 / 错误码 10 / 12 屏不变）
> 目标一句话：把 schema 里早已声明、`Box.ink` 早已归一化携带的两个颜色字段真正画出来——`Divider.color` 决定分隔线颜色、
> `Icon.color` 决定图标占位底色；显式 `color` 时两侧后端用同一个 `#rrggbb`（库色表单一真源），没写 `color` 时保持各自既有回退色
> （现有 158 项像素逐字节不变）；几何/状态/语义一律不动，新增 P152/P153 两条像素判据。

## §1 起点与查证

- M2-V（调色板）遗留明确写着：「`Divider.color` / `Icon.color` 虽已从 BLIND 转 VISION，但**没有专门的断言**……下一段若要收口它们，
  需要各自的盒表 + 像素判据」；`schema_gen.mbt` / `schema/lumen-schema.json` 里两个字段都是 `KColor`（`Named(...)` / `Rgb(...)` / `#rrggbb`）。
- 查证实现：`layout.mbt` 的 `ink: ink_of(node.fields)` 对**所有节点**读 `color` 并折成 `#rrggbb`（`Named` 由唯一色表 `named_ink` 翻译）；
  也就是说盒表的 `ink` 已经在带值，**缺的只是两侧绘制读它**：
  - `assets/render/lumen_canvas.js`：`Divider` 写死 `LINE`；`Icon` 写死 `MUTED`。
  - `tools/paint_layout.py`：`Divider` 写死 `BORDER`；`Icon` 写死 `MUTED`（且 Pillow 侧已有 `rgb_of(b.get("ink"), fallback)`，Text 在用）。
- 语料 12 屏：Divider 均未写 `color`（`ink=""`），无 Icon —— 本段不碰语料、不改 12 屏盒表；既有 158 项像素不变。
- 为什么是现在：它是 M2-V 点名的下一处欠账，改动面极小（两侧各 2 行 + 盒 `ink` 文案 + 判据/契约/变异），
  但能把「调色板 → 盒 ink → 像素」这条链的**最后两个消费者**钉住，而不是再留一条「声明了、没人画」的债。

## §2 决断

**D1 不新增盒字段：直接复用第 17 字段 `ink`。**
- `Box.ink` 的现行来源就是 `ink_of(node.fields)`（读 `color` → `#rrggbb`，空串 = 没写）。`Divider` / `Icon` 的 `color` 已在这条链上，
  本段只把字段注释/契约文案从「Text 文字颜色」扩为「`Text` 文字 / `Divider` 线 / `Icon` 占位底色」；**不改布局核算法**。
- 显式 `color` 的解析/校验仍走既有唯一色表（`Named("error")` → `#dc2626`、`Rgb(37,99,235)` → `#2563eb`、`#rrggbb` 原样）；
  未知名字仍 E1a 拒绝，不做第二套色表（E87）。

**D2 两侧绘制读 `ink`，没写时保持各自既有回退色。**
- JS：`Divider` → `ctx.fillStyle = b.ink || LINE;`；`Icon` → `rr(ctx, x, y, w, h, 6 * S, b.ink || MUTED);`。
- Pillow：`Divider` → `d.rectangle(r, fill=rgb_of(b.get("ink"), BORDER));`；`Icon` → `rounded(d, r, 6 * SCALE, fill=rgb_of(b.get("ink"), MUTED));`。
- 空 `ink` 走原回退色（JS `LINE` vs Pillow `BORDER` 的历史默认值不动），所以现有 12 屏/158 项像素逐字节不变；
  显式 `color` 时两侧都读同一个 `#rrggbb`，像素判据可用精确 RGB 比。

**D3 不改几何、不改状态、不改语义。**
- `Divider` 的 `thickness`/`inset`/宽高、`Icon` 的 `size`/宽高与布局核完全无关（不读 `color`，E86：几何不变）；
  `color` 只进 `ink`；`lumen_semantics` 仍 15 字段、不含颜色；`dispatch`/`input`/`key` 的盒表照旧带 `ink`，行为零变化。

**D4 契约 1.43.0 → 1.44.0（只改声明行为与文案，不改形状计数）。**
- `apiVersion` 1.44.0；`note` 顶部 1.44.0 段；`renderShape.boxes` 的 `ink` 说明扩为 Text/Divider/Icon；
  `dispatchRules` 第 88 条（Text weight/color → ink）补 Divider/Icon 的 `color` 同链；
  **盒 40 字段 / `dispatchRules` 53 / `keyRules` 10 / 导出 13 / 语义 15 / 错误码 10 / 12 屏不变**。
- 为什么升 minor：带 `color` 的 `Divider`/`Icon` 渲染像素变了（声明从「没反馈」变「真有反馈」），是宿主可见的渲染行为变更。

**D5 判据与变异。**
- 根包 **S65**：Divider/Icon 的 `color`（`Named` / `Rgb`）→ `Box.ink` 精确值；没写 → 空；有/无 color 两趟几何逐字段相同；
  m2bl 源里的 `Text` ink 不受牵连。
- cmd/api **M2BL-1**：`lumen_version()` 为 1.44.0；`lumen_render` 的 JSON 中 Divider/Icon 盒带正确 `ink`（`"ink":"#dc2626"` / `"ink":"#2563eb"`）；
  无 color 的 Divider `ink:""`；空源/坏源不崩。
- `check_api` **§51a–d**：51a 契约 1.44.0（40 字段尾 barH/fo/hv/pr、53 规则、模板含 …）；51b Divider/Icon `color` → `ink` 投影
  （Named/Rgb/#hex/无 color）；51c 两侧源码同源（Divider/Icon 分支含 `b.ink` 与 `rgb_of(b.get("ink")`，回退常量仍在）；
  51d 纯绘制位（有/无 color 的盒表除 `ink` 外逐字节相同；语义仍 15 字段、无颜色；12 屏盒表/几何零变化）。
- `check_paint` **P152/P153**：DIVICON 样本（Column：彩色 Divider + 彩色 Icon + 无 color Divider + 无 color Icon）；
  探针 `div_color` = `#dc2626`、`icon_color` = `#2563eb`（canvas 与 Pillow 各判一次）；反向守卫：`plain_div` 远离 `#dc2626`、
  `plain_icon` 远离 `#2563eb`（防「所有 Divider/Icon 都涂色」）。总数 158 → **160**，`SKIP_BASE` 69 → **71**。
- 变异 `mut_bl` 4 刀：BL-1 canvas Divider 忽略 ink → P152；BL-2 canvas Icon 忽略 ink → P152；
  BL-3 Pillow Divider 忽略 ink → P153；BL-4 Pillow Icon 忽略 ink → P153。

**D6 不做。**
- 不做 `Avatar.shape`、`Toast.position/duration`、`Icon.name` 真图标字形、`Text.max_lines` 折行、`Divider.inset` 新语义；
- 不改色表/新增 named 颜色、不改 `Text` ink 行为、不改其它组件绘制、不改状态/命中/焦点/键盘、不改 12 屏语料。

## §3 契约

| 项 | 前（M2-BK） | 后（M2-BL） |
| :--- | :--- | :--- |
| `apiVersion` | 1.43.0 | **1.44.0** |
| 导出 | 13 | **13 不变** |
| 盒字段 | 40（末位 `pr`） | **40 不变**（`ink` 语义扩到 Divider/Icon） |
| `dispatchRules` | 53 | **53 不变**（第 88 条文案扩展） |
| `keyRules` / 语义 / 错误码 / 12 屏 | 10 / 15 / 10 / 102 盒 | **全部不变** |
| 像素判据 / skip 基线 | 158 / 69 | **160（+P152/P153） / 71** |
| 测试 / mtest | `moon test` 393；mtest 34 | **395（+S65、M2BL-1）；mtest 34（版本断言 1.44.0）** |

## §4 预置判据

### 4.1 单测

| # | 位置 | 判什么 |
| :--- | :--- | :--- |
| S65 | 根包 | Divider `color: Named("error")` → `ink="#dc2626"`；Icon `color: Rgb(37, 99, 235)` → `ink="#2563eb"`；无 color → `ink=""`；有无 color 几何/其它字段逐项相同；Text ink 回归不变 |
| M2BL-1 | cmd/api | `lumen_version()=="1.44.0"`；`lumen_render` JSON：彩色 Divider `"ink":"#dc2626"`、Icon `"ink":"#2563eb"`、无 color Divider `"ink":""`；坏源/空源不崩 |

### 4.2 门禁

| # | 判什么 | 反向守卫 |
| :--- | :--- | :--- |
| 51a | 契约 1.44.0：40 字段末位 `pr`、模板含 `…,barH,fo,hv,pr}`、`dispatchRules` 53（文案含 Divider/Icon ink）、keyRules 10、13 导出 | 只改渲染不升版本 / 形状计数漂 |
| 51b | `ink` 投影：Divider/Icon 的 Named/Rgb/#hex color 精确折 `#rrggbb`；无 color 为空；Text ink 不受影响 | 忽略 color / 折错色 |
| 51c | 两侧绘制同源：JS Divider/Icon 分支含 `b.ink \|\| LINE` / `b.ink \|\| MUTED`；Pillow 含 `rgb_of(b.get("ink"), BORDER)` / `rgb_of(b.get("ink"), MUTED)` | 只改一侧 / 把回退色删掉 |
| 51d | 纯绘制位：有/无 color 的盒表剥 `ink` 后逐字节相同；语义 15 字段不含颜色；12 屏 render 盒 `ink` 对 Divider 恒空、无 Icon、像素零变化 | 改几何 / 混进语义 |
| P152 | canvas DIVICON 样本：`div_color=#dc2626`、`icon_color=#2563eb`；`plain_div` 远离 #dc2626、`plain_icon` 远离 #2563eb | Divider/Icon 忽略 ink / 全部涂色 |
| P153 | Pillow 同盒表同判（同 4 个逻辑点） | 只改 canvas 一侧 |
| check_skip | 基线 69 → **71**（P152/P153 依赖 chrome） | 新判据未进三态协议 |

### 4.3 变异（`mut_bl`，4 刀）

| 变异 | 改法 | 预期抓它的门 |
| :--- | :--- | :--- |
| BL-1 | canvas Divider `b.ink \|\| LINE` → `LINE` | P152（`[FAIL] M2-BL canvas`） |
| BL-2 | canvas Icon `b.ink \|\| MUTED` → `MUTED` | P152（`[FAIL] M2-BL canvas`） |
| BL-3 | Pillow Divider `rgb_of(..., BORDER)` → `BORDER` | P153（`[FAIL] M2-BL Pillow`） |
| BL-4 | Pillow Icon `rgb_of(..., MUTED)` → `MUTED` | P153（`[FAIL] M2-BL Pillow`） |

## §5 顺序口径

1. `layout.mbt` `Box.ink` 注释扩展（不改算法）→ 2. 契约 1.44.0 + rule 88 文案 → 3. `api.mbt` 1.44.0 →
4. 两侧绘制读 `b.ink`（回退旧色）→ 5. 单测 S65 / M2BL-1 + 旧版本断言 1.43→1.44 → 6. check_api 版本字面量/§51a–d →
7. check_paint DIVICON 样本/P152/P153、skip 前缀、check_skip 71 → 8. mtest_suite 版本断言 1.44.0 + check_mtest 重跑 →
9. 变异 `mut_bl` 4/4 → 10. 文档/台账/设计过程/度量/验收图/门禁/提交/推送/csiv 复评。

## §6 实现清单

1. `probe/lumen-moon/layout.mbt`：`Box.ink` 注释扩到 Text/Divider/Icon（算法零改）。
2. `probe/lumen-moon/cmd/api/api.mbt`：`API_VERSION = "1.44.0"` + 1.44.0 段注释。
3. `schema/api-contract.json`：apiVersion/note/renderShape.boxes 文案/rule 88 文案（Divider/Icon color → ink）。
4. `assets/render/lumen_canvas.js` / `tools/paint_layout.py`：Divider/Icon 读 `b.ink`（回退 LINE/MUTED 与 BORDER/MUTED）。
5. `probe/lumen-moon/m2bl_wbtest.mbt`（S65）、`probe/lumen-moon/cmd/api/m2bl_wbtest.mbt`（M2BL-1）；旧版本断言 1.43.0→1.44.0。
6. `tools/check_api.mjs`：版本字面量 1.44.0 + §51a–d；`tools/check_paint.py`：DIVICON 样本 + P152/P153 + skip 前缀 `M2-BL `；
   `tools/check_skip.py`：`SKIP_BASE = 71`；`tools/check_tests.py` / `.csiv/layers.json` / `probe/lumen-moon/mtest_suite/suite.mbt` 版本断言。
7. `.csiv/mut_bl.py` + `mut_bl_result.json`；`.csiv/bar20_accept.html` + `assets/render/bar20_accept.png`（`_shot_bl.py`）；
   `_finish_bl.py` + `run_m2bl_finish.bat`。
8. 文档：本文 + `docs/准出判据.md` **E137** + `设计概要.md` §13BI + `probe/lumen-moon/README.md` M2-BL 段 + `.csiv/obs_bl.json`。

## §7 本轮不做

- 不做 `Avatar.shape`、`Toast.position/duration`、`Icon.name` 字形、`Text.max_lines` 折行；
- 不改 `Box.ink` 的解析/色表/校验，不改 `Text` 颜色行为，不改几何/状态/语义/命中/焦点/键盘；
- 不改 12 屏语料与既有 158 项像素阈值；不碰 Obscura A′ 期望。

## §8 撞红与回填

**实测环境**：moon 工具链 + Chrome（check_paint 计分轨）+ mtest 0.1.90；无新依赖、无新镜像。

### 8.1 起点

`Divider`/`Icon` 绘制忽略 `b.ink` 时：彩色 Divider 仍画 `LINE`、彩色 Icon 仍画 `MUTED`；P152/P153 不存在；check_api §51 红。

### 8.2 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | `check_api` §51d 首版把语料 Divider 计数门槛写成 `nDiv >= 6`；实际 12 屏里合法挂载的 Divider 是 **5** 个（另一行挂到 nonexistent_parent 被拒） | 自检 `check_api` 354 PASS / 1 FAIL（`51d 不纯： nDiv=5`） | 把门槛改为 `>= 5`（与语料事实一致），`check_api` 355 PASS；产品代码零改动；台账未新增（自检期发现） |

## §9 收口读数（以 `.csiv/_finish_bl.log` / `metrics.json` 为准）

| 项 | 前（M2-BK） | 后（M2-BL） |
| :--- | :--- | :--- |
| 契约 | 1.43.0（盒 40 / 规则 53） | **1.44.0**（盒 40 / dispatchRules 53 / keyRules 10 / 导出 13 / 语义 15 / 错误码 10 / 12 屏不变） |
| `moon test` / `cmd/api` | 393 / 109 | **395 / 110**（根 285 + api 110；+S65、M2BL-1；旧断言 1.43→1.44） |
| `check_api` / `check_paint` | 351 / 158 | **355 / 160**（+§51a–d、+P152/P153；红 0 skip 0） |
| `check_skip` | 6 项（基线 69） | **6 项**（基线 **71**，S1/S1b 各 71 SKIP） |
| mtest | 34 用例 / 7 suite / 12 标签 / 1 夹具 | **34 / 7 / 12 / 1 不变**（契约版本断言更新 1.44.0） |
| 变异 | `mut_bk` 4/4 | **`mut_bl` 4/4 CAUGHT**（BL-1..4；restore_ok=true） |
| gate | 13 道全绿 | **13 道全绿**（红 0 skip 0） |
| 台账 / 设计过程 | 193 全闭 / 102 | **193 全闭 / 105**（本轮 3 条） |
| kb | 654 | **664**（`gen_agent.py --rebuild`：rules 15 / kb 664 / 字段 40 / 导出 13 / 错误码 10） |
| 验收图 | `bar19_accept.png` | **`assets/render/bar20_accept.png`**（`.csiv/bar20_accept.html`） |
| 度量 / csiv | H=0.3817 healthy | **H=0.3822 healthy**（p=1、c=1、d=3.68、e=0、tau=0.5622；csiv-runtime `release-readiness` PASS） |
