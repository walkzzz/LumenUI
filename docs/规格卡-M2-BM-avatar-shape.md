# 规格卡 M2-BM：`Avatar.shape` 落地（`Circle` / `Rounded` / `Square` → 盒字段 `shape` → 两侧绘制）

> 阶段：M2-BM ｜ 契约：**1.44.0 → 1.45.0**（盒 **40 → 41** 字段；`dispatchRules` 仍 **53** / `keyRules` 10 / 导出 13 / 语义 15 / 错误码 10 / 12 屏不变）
> 目标一句话：把 schema 里早已声明、语法闸门早已放行的 `Avatar.shape`（`shape3`：`Circle` / `Rounded` / `Square`）
> 真正搬进盒表并让两侧绘制读它——`Circle`（及不写）保持既有椭圆，`Rounded` 画 8 逻辑像素圆角矩形，
> `Square` 画直角矩形；几何/状态/语义一律不动，新增 P154/P155 两条像素判据。

## §1 起点与查证

- schema 里 `Avatar` 早已声明 `shape`（`KEnum shape3 = Circle|Rounded|Square`，`schema_gen.mbt` 与 `schema/lumen-schema.json` 同源），
  语法闸门也一直在执行校验：`shape: Circle2` / 小写 `shape: circle` → E1b 整行拒；把 `shape` 写到 `Image` → E1a（`Image 无字段 shape`）。
- 起点实测（`.csiv/exp_m2bm.mjs` / `.csiv/exp_m2bm.json`，API 1.44.0，`size: 64`）：
  - `shape` 不写 / `Circle` / `Rounded` / `Square` 四种写法 **rejected=0、deferred=0、盒 64×64、40 字段**；
  - 四者盒表与不写 **逐字节相同**（盒里没有 `shape`）；
  - 两侧绘制源码剥注释后都不读 `shape`：`lumen_canvas.js` 的 `case 'Avatar'` 只有一条 `ellipsePath(...) + MUTED`；
    `paint_layout.py` 的 `Avatar` 分支只有 `d.ellipse(r, fill=MUTED)`。
- 结论：**「闸门认、链路不认」的又一例**——`shape` 合法进 `node.fields`，但布局核没搬、两侧绘制没读；
  12 屏真语料里没有 `Avatar`（`08_profile` 用的是 `Image { radius: 48 }`），所以既有 160 项像素与 12 屏盒表除新增空字段外零变化。

## §2 决断

**D1 新增第 41 个盒字段 `shape`（String，末尾追加），不重用 `radius`。**
- 规范化小写值 `"circle"` / `"rounded"` / `"square"`；**空串 = 没写**（空串不在枚举域内，可当哨兵，E89），缺省表现 = 既有椭圆（`circle`）。
- 显式 `Circle` → `"circle"`，与不写（`""`）在盒里可区分（同 `Image.fit`：`Cover` → `"cover"`，不写 `""`，两者都铺满）。
- 为什么不用既有 `radius`：`shape` 是三态枚举、`radius` 是像素数；`Circle` 不是「某个半径值」（非正方形盒上是椭圆，圆角矩形永远不是椭圆），
  把三态硬映射成半径会造出一个域外哨兵与一条只对 Avatar 成立的伪半径语义；新字段才是「消费者要读什么就进什么」（E86）。
- 只有 `Avatar` 有值，其余 kind（含 `Image` / `Close` / `Chart` / `Rich`）恒 `""`——与 `fit` 只有 Image 同一纪律。
- 归一化在库侧（`shape_of`），绘制层只吃小写值，不出现 `Circle`/`Rounded`/`Square` 声明名（E87）。
- 字段追加在 `pr` 之后（第 41 位）：字段顺序是契约与快照的一部分，中间插入会改写全部 12 屏盒表。

**D2 两侧绘制读 `shape`，三态各自可判，颜色仍为既有 `MUTED`。**
- 缺省（`shape == ""` 或 `"circle"`）：保持既有椭圆（JS `ellipsePath`、Pillow `d.ellipse`），零像素变化。
- `"rounded"`：圆角矩形，圆角半径 = **8 逻辑像素**，钳到 `min(w,h)/2`（小尺寸不溢出）：
  JS `rr(ctx, x, y, w, h, Math.min(8 * S, Math.min(w, h) / 2), MUTED)`；
  Pillow `rounded(d, r, min(8 * SCALE, min(w, h) // 2), fill=MUTED)`。
  两端同为 2x 采样（`S = SCALE = 2`）、w/h 均为整数逻辑像素×2，`min(w,h)//2` 与 `min(w,h)/2` 逐值相同（E79）。
- `"square"`：直角矩形——JS `ctx.fillStyle = MUTED; ctx.fillRect(x, y, w, h)`；Pillow `d.rectangle(r, fill=MUTED)`。
- 三者都填 `MUTED`（`Avatar` schema 没有 `color` 字段，本段不新增），不画 `src` 文字，不改任何其他 kind。
- 8 逻辑像素是**绘制常量**而非盒字段：它不随数据变化，能钉住它的是像素判据（P154/P155 的 `round_near` 探针）。

**D3 不改几何、不改状态、不改语义、不改命中/焦点/键盘。**
- `sizeof` 不读 `shape`，Avatar 的 `w/h` 仍只由 `size`（默认 40）决定；四种写法的 `w/h` 与相对位置全等。
- `shape` 只来自声明，不进状态串、不新增动词/状态段、不改 `dispatch`/`input`/`key` 的行为；
  `lumen_semantics` 仍 15 字段、不含 `shape`；`render`/`dispatch`/`input`/`key` 的盒表都会带同一 `shape`。
- 字段是**纯绘制位**：有/无 `shape` 的盒表剥掉 `shape` 后逐字节相同。

**D4 契约 1.44.0 → 1.45.0（加一个盒字段，规则数不变）。**
- `apiVersion` 1.45.0；`note` 顶部 1.45.0 段；`renderShape.boxes` 模板末尾加 `,shape` 并扩写 `shape` 口径；
  `dispatchRules` 第 37 条（Image fit/radius）末尾补 `Avatar.shape` 同族说明；`dispatchRules` 仍 53（无新动词/新顺序）；
  `chartShape.boxes` / `keyShape.boxes` / `richShape.boxes` 的「40 字段盒」同步改 41，`keyShape` 末位改 `shape`；
  `keyRules` 10 / 导出 13 / 语义 15 / 错误码 10 / 12 屏不变。
- 为什么升 minor：盒形状 40 → 41（快照契约），且带 `shape: Rounded|Square` 的 Avatar 像素由「没反馈」变「真有反馈」。

**D5 判据与变异。**
- 根包 **S66**：Avatar 的 `shape` 四态（不写空串 / `Circle`→`circle` / `Rounded`→`rounded` / `Square`→`square`）精确进盒；
  非 Avatar（Image/Text/Close）恒空串；四态几何与其它字段逐项相同；盒 JSON 键序末尾 `pr` 后接 `shape`。
- cmd/api **M2BM-1**：`lumen_version()=="1.45.0"`；`lumen_render` JSON 中 Avatar 的 `"shape":"rounded"` / `"shape":"square"` /
  不写 `"shape":""` 且 `shape` 在盒尾；空源/坏源不崩。
- `check_api` **§52a–d**：52a 契约 1.45.0（41 字段尾 barH/fo/hv/pr/shape、模板含 `pr,shape}`、53 规则且含 Avatar shape 说明、keyRules 10、13 导出）；
  52b Avatar.shape 投影（Circle/Rounded/Square/不写 + 非 Avatar 空 + 非法写法拒绝 + Image 写 shape 拒）；52c 两侧源码同源（JS/Pillow Avatar 分支都读
  `b.shape` / `b.get("shape")`，`8*S`/`8*SCALE`、`MUTED`、square/rounded/circle 三层都在）；52d 纯绘制位（四态剥 `shape` 后盒表逐字节相同、语义一致、
  12 屏无 Avatar 且所有盒 `shape==""`）。
- `check_paint` **P154/P155**：AVSHAPE 样本（Column：不写 / Circle / Rounded / Square 四个 64×64 Avatar）；
  探针覆盖 `default_corner`/`default_center`、`circle_corner`/`circle_center`、`round_corner`/`round_near`/`round_center`、
  `square_corner`/`square_center`——canvas 与 Pillow 各判一次；反向守卫：圆/圆角角点不得为 MUTED、圆角 `round_near` 必须是 MUTED
  （防「Rounded 其实画成 Circle」）、Square 角点必须是 MUTED。总数 160 → **162**，`SKIP_BASE` 71 → **73**。
- 变异 `mut_bm` 4 刀：BM-1 `shape_of` 恒空 → 52b；BM-2 canvas Avatar 恒画椭圆（忽略 shape）→ P154；
  BM-3 Pillow Avatar 恒画椭圆 → P155；BM-4 `shape_of` 把 Rounded 折成 circle → 52b。

**D6 不做。**
- 不做 `Toast.position/duration`、`Icon.name` 真图标字形、`Text.max_lines` 折行、`Divider.inset`/`thickness` 新判据；
- 不给 `Avatar` 新增 `color`/边框/图片加载，不改既有 `Image`/`Card` 的 `radius`，不改状态/命中/焦点/键盘/语义，不改 12 屏语料。

## §3 契约

| 项 | 前（M2-BL） | 后（M2-BM） |
| :--- | :--- | :--- |
| `apiVersion` | 1.44.0 | **1.45.0** |
| 导出 | 13 | **13 不变** |
| 盒字段 | 40（末位 `pr`） | **41（末位 `shape`，接在 `pr` 后）** |
| `dispatchRules` | 53 | **53 不变**（第 37 条补 Avatar.shape 说明） |
| `keyRules` / 语义 / 错误码 / 12 屏 | 10 / 15 / 10 / 102 盒 | **全部不变** |
| 像素判据 / skip 基线 | 160 / 71 | **162（+P154/P155） / 73** |
| 测试 / mtest | `moon test` 395；mtest 34 | **397（+S66、M2BM-1）；mtest 34（版本断言 1.45.0）** |

## §4 预置判据

### 4.1 单测

| # | 位置 | 判什么 |
| :--- | :--- | :--- |
| S66 | 根包 | 不写→`""`；`Circle`→`"circle"`；`Rounded`→`"rounded"`；`Square`→`"square"`；非 Avatar 恒 `""`；四态 `w/h/x/y` 与其它字段逐项相同；JSON 尾 `pr` 后接 `shape` |
| M2BM-1 | cmd/api | `lumen_version()=="1.45.0"`；`lumen_render` JSON：`"shape":"rounded"`/`"shape":"square"`/无 `shape` 为 `""`；空源/坏源不崩 |

### 4.2 门禁

| # | 判什么 | 反向守卫 |
| :--- | :--- | :--- |
| 52a | 契约 1.45.0：41 字段尾 barH/fo/hv/pr/shape、模板含 `pr,shape}`、`dispatchRules` 53（第 37 条含 Avatar `shape` 文案）、keyRules 10、13 导出 | 只改渲染不升版本 / 形状计数漂 |
| 52b | `shape` 投影：Avatar 四态精确；非 Avatar 空；小写/越域 E1b 拒；Image 写 shape E1a 拒 | 忽略 shape / 折错值 / 泄漏到别的 kind |
| 52c | 两侧绘制同源：JS `case 'Avatar'` 与 Pillow `Avatar` 分支都读 `shape`；`8 * S`/`8 * SCALE`、`MUTED`、square/rounded/circle 三层都在 | 只改一侧 / 仍写死 ellipse / 丢回退 |
| 52d | 纯绘制位：四态剥 `shape` 后盒表逐字节相同；语义树一致；12 屏无 Avatar 且所有盒 `shape==""` | 改几何 / 混进语义 / 偷改 12 屏 |
| P154 | canvas AVSHAPE 样本：默认与 Circle 角点非 MUTED、中心 MUTED；Rounded 角点非 MUTED、`round_near` 与中心 MUTED；Square 角点与中心 MUTED | 全部画椭圆 / Rounded 画成 Circle / Square 仍椭圆 |
| P155 | Pillow 同盒表同判（同 9 个逻辑点） | 只改 canvas 一侧 |
| check_skip | 基线 71 → **73**（P154/P155 依赖 chrome） | 新判据未进三态协议 |

### 4.3 变异（`mut_bm`，4 刀）

| 变异 | 改法 | 预期抓它的门 |
| :--- | :--- | :--- |
| BM-1 | `shape_of` 恒返回 `""` | 52b（`FAIL 52b`） |
| BM-2 | canvas Avatar 忽略 `b.shape`，恒画椭圆 | P154（`[FAIL] M2-BM canvas`） |
| BM-3 | Pillow Avatar 忽略 `shape`，恒画椭圆 | P155（`[FAIL] M2-BM Pillow`） |
| BM-4 | `shape_of` 把 `Rounded` 折成 `"circle"` | 52b（`FAIL 52b`） |

## §5 顺序口径

1. `layout.mbt` `Box.shape`（第 41 字段）+ `shape_of` + emit/JSON/复制点 → 2. 契约 1.45.0 + 模板/rule 37 文案 →
3. `api.mbt` 1.45.0 → 4. 两侧 Avatar 分支读 `shape` → 5. 单测 S66 / M2BM-1 + 旧版本断言 1.44→1.45 →
6. check_api 版本字面量 / 字段尾断言 / §52a–d → 7. check_paint AVSHAPE 样本 / P154/P155、skip 前缀 `M2-BM `、check_skip 73 →
8. mtest_suite 版本断言 1.45.0 + check_mtest 重跑 → 9. 变异 `mut_bm` 4/4 →
10. 文档/台账/设计过程/度量/验收图/门禁/提交/推送/csiv 复评。

## §6 实现清单

1. `probe/lumen-moon/layout.mbt`：`Box.shape`（第 41 字段）+ `shape_of`（Avatar 才读）+ emit/JSON/复制点（scroll/chart/rich/mark_*）。
2. `probe/lumen-moon/cmd/api/api.mbt`：`API_VERSION = "1.45.0"` + 1.45.0 段注释。
3. `schema/api-contract.json`：apiVersion/note/renderShape.boxes（模板 + shape 文案）/rule 37 补 Avatar.shape；chart/key/rich 同步 41 字段。
4. `assets/render/lumen_canvas.js` / `tools/paint_layout.py`：Avatar 三态（circle 默认 / rounded 8 逻辑像素 / square 直角）。
5. `probe/lumen-moon/m2bm_wbtest.mbt`（S66）、`probe/lumen-moon/cmd/api/m2bm_wbtest.mbt`（M2BM-1）；旧版本断言 1.44.0→1.45.0。
6. `tools/check_api.mjs`：版本字面量 1.45.0、字段尾断言更新 + §52a–d；`tools/check_paint.py`：AVSHAPE 样本 + P154/P155 +
   skip 前缀 `M2-BM `；`tools/check_skip.py`：`SKIP_BASE = 73`；`mtest_suite/suite.mbt` 版本断言。
7. `.csiv/mut_bm.py` + `mut_bm_result.json`；`.csiv/bar21_accept.html` + `assets/render/bar21_accept.png`（`_shot_bm.py`）；
   `_finish_bm.py` + `run_m2bm_finish.bat`。
8. 文档：本文 + `docs/准出判据.md` **E138** + `设计概要.md` §13BJ + `probe/lumen-moon/README.md` M2-BM 段 +
   `.csiv/obs_bm.json` + `.csiv/layers.json` + `agent/*` 重建。

## §7 本轮不做

- 不做 `Toast.position/duration`、`Icon.name` 字形、`Text.max_lines` 折行、`Divider.inset`；
- 不改 Avatar 的 `src` / `size` / 布局几何，不给 Avatar 加 `color`/图片加载；
- 不改 `Box.ink` / `radius` / `fit` 语义，不改状态/命中/焦点/键盘/语义，不改 12 屏语料与既有 160 项像素阈值。

## §8 撞红与回填

**实测环境**：MoonBit 工具链 + Chrome（check_paint 计分轨）+ mtest 0.1.90；无新依赖、无新镜像。

### 8.1 起点

起点（`exp_m2bm.mjs`）：`Avatar` 不写 / `Circle` / `Rounded` / `Square` 四写法盒表逐字节相同（40 字段、64×64），
两侧绘制均不读 `shape`、恒画椭圆；`check_api` §52 尚不存在。

### 8.2 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| — | 无 | 实现/门禁/像素/变异均一次通过（`exp_m2bm` 记录起点，`mut_bm` 4/4，`restore_ok=true`） | 无需偏移；台账未新增 |

## §9 收口读数（以 `.csiv/_finish_bm.log` / `metrics.json` 为准）

| 项 | 前（M2-BL） | 后（M2-BM） |
| :--- | :--- | :--- |
| 契约 | 1.44.0（盒 40 / 规则 53） | **1.45.0**（盒 **41** / dispatchRules 53 / keyRules 10 / 导出 13 / 语义 15 / 错误码 10 / 12 屏不变） |
| `moon test` / `cmd/api` | 395 / 110 | **397 / 111**（根 286 + api 111；+S66、M2BM-1；旧断言 1.44→1.45） |
| `check_api` / `check_paint` | 355 / 160 | **359 / 162**（+§52a–d、+P154/P155；红 0 skip 0） |
| `check_skip` | 6 项（基线 71） | **6 项**（基线 **73**，S1/S1b 各 73 SKIP） |
| mtest | 34 用例 / 7 suite / 12 标签 / 1 夹具 | **34 / 7 / 12 / 1 不变**（契约版本断言更新 1.45.0） |
| 变异 | `mut_bl` 4/4 | **`mut_bm` 4/4 CAUGHT**（BM-1..4；restore_ok=true，297.4s） |
| gate | 13 道全绿 | **13 道全绿**（红 0 skip 0） |
| 台账 / 设计过程 | 193 全闭 / 105 | **193 全闭 / 108**（本轮 3 条） |
| kb | 664 | **674**（`gen_agent.py --rebuild`：rules 15 / kb 674 / 字段 41 / 导出 13 / 错误码 10） |
| 验收图 | `bar20_accept.png` | **`assets/render/bar21_accept.png`**（`.csiv/bar21_accept.html`） |
| 度量 / csiv | H=0.3822 healthy | **H=0.3827 healthy**（p=1、c=1、d=3.65、e=0、tau=0.5622；csiv-runtime `release-readiness` 复评见 finish 日志） |
