# 问题复核单（第 2 版）：M2-BH · Podman + Obscura 0.3.0 Canvas2D 兼容性缺口

> 状态：**已拍板 A′ 双轨（Chrome 计分轨 + Podman/Obscura 截图/几何轨），已实现并完成真机实测**；未 commit / 未 push（等 M2-BH finish）
> 更新：已按第 1 轮复核意见补齐 4 项验证（data: 字体、serve+--font-dir+CDP、Chrome 基线、镜像 digest）并修正本单措辞；第 2 轮用户拍板 A′ 后已落地 compat + 逐判据 SKIP + finish 双轨（见规格卡 §9）
> 关联规格卡：`docs/规格卡-M2-BH-obscura.md`
> 固定镜像证据：`docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d`（= 当时 `latest`）= **obscura 0.3.0**
> 镜像 digest：`sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d`（`podman image inspect --format {{.Digest}}` 实测）

---

## 0. 一句话结论（更新）

**适配器层（Podman 启动、挂载、fetch --dump html、serve CDP、截图 run→cp→rm、O1–O12、S1b）已跑通；
双端对照已钉实：默认 Chrome `check_paint` = 154/154 红 0 skip 0，Podman+Obscura 0.3.0 `check_paint` = 131 PASS /
23 FAIL / 0 SKIP。23 条红全部来自 Obscura 0.3.0 的 Canvas2D 实现缺口。**

新增验证后：**fetch 的 data: 字体、file:// 字体、FontFace(ArrayBuffer)、以及 serve + `--font-dir` + CDP 四条路
都没能让 Canvas2D 中文变成真实字形**；C 路线（serve+--font-dir）对 Canvas2D 文字无效（CDP 本身已打通，见 §5）。
建议优先考虑 **A′ 双轨**（Chrome 出 154 真绿，Podman/Obscura 出截图与几何验证，逐判据 SKIP 带原因），
只有在「规格卡允许替换渲染后端且 154 必须全在容器内真绿」时才选 **B（Podman + Chromium）**。

---

## 1. 复核通过 / 已钉实的事实

| 项 | 结果 | 证据 |
| :--- | :--- | :--- |
| 适配器门禁 `tools/check_obscura.py` | **O1–O12 全 PASS** | `TOTAL 12 项，红 0，skip 0` |
| Podman 拉镜像 / 运行 | 成功；`obscura 0.3.0`；digest 见抬头 | `podman pull` / `podman run --version` / `image inspect` |
| `check_paint` 默认 Chrome 基线 | **154 项，红 0，skip 0** | `.csiv/_chrome_baseline_out.txt`（`run_m2bh_chrome_baseline.bat`） |
| `check_paint` Podman + Obscura（fetch） | **154 项：131 PASS / 23 FAIL / 0 SKIP** | 实跑输出；`via=podman` |
| `obscura fetch --help` | 无 `--font-dir`、无 `--allow-file-access`；有 `--dump/--wait/--timeout/--wait-until/--eval/--screenshot/--selector` | `.csiv/_fontdir_probe_out.txt` + 用户回传 |
| `obscura serve` + `--font-dir /work/.csiv/_fonts` + `--allow-file-access` | **CDP 已打通**（`/json/version` 0.5s ready；ws `/devtools/browser`；token 认证；Host 需为容器内 `127.0.0.1:9222`；file:// 页面可导航） | `.csiv/_serve_probe_out.txt` |
| `fetch` 的 `file:///fonts/...`、工作区内相对/`file:///work/...` 字体 | `NetworkError: The font could not be loaded`；`document.fonts.check=false`（属 file 访问策略/开关问题，与 fetch 无 `--allow-file-access` 相符，**不是能力定论**） | 探针 2/4 |
| `data:font/ttf;base64,...` 字体 | `FontFace(dataUrl)` → `NetworkError`；外部 CSS `@font-face` → `checkCss=true` 但**渲染仍是豆腐块**（bbox/像素数与 sans-serif 完全相同） | `.csiv/_canvas_probe5_out.txt` |
| `FontFace(ArrayBuffer)` | `SyntaxError: The font could not be loaded` | `.csiv/_canvas_probe3_out.txt` |
| 默认 Chrome 基线钉实 | 排除「Lumen 产品回归」与「Podman 挂载导致全盘坏」；配合 23 条归因表 | `.csiv/_chrome_baseline_out.txt` |

---

## 2. 问题清单（按影响面，修订）

### P1（阻塞，可 JS 修）Canvas2D 路径 API 空实现：`roundRect` / `arcTo` / `ellipse` 画不出任何像素

- `typeof` 是 `function`，调用后 **0 像素**；`arc` / `lineTo` / `moveTo` / `closePath` / `rect` / `strokeRect` / `clip` / `fillRect` 正常。
- **上游对照**：`#1899` 管的是 `bezierCurveTo` / `quadraticCurveTo` / `Path2D` / `stroke(path)`，**与 P1 不是同一组 API，不能作为 P1 的上游背书**；
  P1 目前依据仅为探针 1 实测（建议另开 upstream issue，证据见 `.csiv/_canvas_probe_out.txt`）。
- 影响：`rr()` 的填充/描边全消失 → Image、Dialog 白底、Button 底/描边、TextField 边框、Chart bar、Mermaid 节点、圆点、禁用浅色底；
  `drawSel` 的 `roundRect` 选中环消失；`ellipse`（Avatar / mm_node_circle）消失。

**探针 1 实测（160×80，非白像素数）**：`fillRect` 2400、`strokeRect` 800、`arc` fill/stroke/partial 1264/508/357、
`polygon` fill/stroke 2498/880、`clip(rect)` 2400、`save/restore` 1800、`rgba` center=140；
**`roundRect` fill/stroke/sharp = 0/0/0、`arcTo` fill/stroke = 0/0、`ellipse` fill/stroke = 0/0、`clip(roundRect)=0`**。

> 方案 A′ 可修：`lumen_canvas.js` 加特性检测，compat 分支用 `moveTo/lineTo/arc` 手写圆角路径、多边形近似椭圆；
> Chrome 分支逐字节不变（不动 154 计分）。

---

### P2（阻塞，可部分 JS 补偿，但不得进 154 计分）Canvas2D 文字排版 API 失真

- `textAlign`（center/right）被忽略；`textBaseline`（top/middle/alphabetic）被忽略（字形底部≈y-1）；
- `bold 24px` 被当成 12px（字重前缀导致字号减半）；`600 24px` measureText 返回 1080 且无墨；
- 字号整体约 **0.75×** 渲染（12→7px 高、24→14px、48→28px）；`measureText` 按 0.5em/字符伪造（上游 #1650，PR #1701 未合入）。
- 证据：探针 2 `.csiv/_canvas_probe2_out.txt`（center x=110 bbox 从 110 开始；top 与 alphabetic 只差 y 平移；bold=12px 等）。

> 复核意见第 8 条采纳：**字号 ×4/3、手算 align/baseline、伪粗体只服务截图/几何可用性，不进入 154 项像素计分**；
> 这些补偿无法让 Canvas2D 与 Chrome 逐字节一致。逐判据三态：文字面判据在 Obscura 后端记 SKIP 带原因，几何判据可真跑真绿。

---

### P3（阻塞，Canvas2D 中文不可得；结论范围已收窄）真实字形在 fetch 与 serve 两条路径都未进入 Canvas2D

已测试并排除的字体入口（全部未产生真实 CJK 字形）：

| 路径 | 测试 | 结果 |
| :--- | :--- | :--- |
| `fetch --dump html` | `--font-dir` | CLI 不支持（三处位置均 `unexpected argument`） |
| `fetch` | `@font-face file:///fonts/msyh.ttc`（挂载 `/fonts`） | `NetworkError`（file 访问策略，非能力定论） |
| `fetch` | 字体放 `.csiv/_fonts/simhei.ttf`（`/work` 内），相对 `_fonts/...` 与 `file:///work/.csiv/...` | `NetworkError`（同上） |
| `fetch` | `new FontFace('X', ArrayBuffer(simhei.ttf))`（外部 JS base64 9.7MB） | `SyntaxError: The font could not be loaded` |
| `fetch` | `data:font/ttf;base64,...` 的 CSS `@font-face` 与 `FontFace(dataUrl)` | CSS check=true 但 `C_cn` bbox `10..55`、n=296，与 `sans24_cn` 完全相同（豆腐块）；API 仍 `NetworkError` |
| **`serve` + `--font-dir /work/.csiv/_fonts` + `--allow-file-access` + CDP** | 目录含 `msyh.ttc`/`msyhbd.ttc`/`simhei.ttf`；测 `"Microsoft YaHei"`、`"Microsoft YaHei","PingFang SC",sans-serif`、`SimHei` 24/32px/bold | **`F_cn`、`SimHei_cn`、`YaHei_cn` 与 `sans24_cn` 逐项相同**：24px bbox 均 `[12,46,55,59]`、n=228；32px 均 `[13,39,78,59]`、n=513；bold 均 `[11,53,32,59]`、n=57；`_mad_probe.html` 在 serve 下同样 `w96n8/w96n32 primN=0 selN=0`、`t09b` 与 `t09` 无差 |

- 结论措辞（按复核意见修正）：**不能说「中文真实字形永远不可得」**；准确结论是——
  1. 在 `obscura fetch --dump html` 采集路径下，所有可用字体入口均未产生真实 CJK 字形（仅豆腐块）；
  2. 在 `obscura serve --font-dir` + CDP 路径下，CDP 本身已打通，但 **Canvas2D `fillText` 的输出仍与 sans-serif 豆腐块逐项相同**
     （同屏 DOM/CSS 文字是否用上了 `--font-dir` 字体未单独测；对 Lumen 的 Canvas 渲染而言，**Canvas2D 未使用该字体**）。
- 因此 **方案 C 对 Canvas2D 文字无效**（它只可能帮助 DOM/CSS 截图，不解决 Lumen Canvas）。

---

### P4（观测侧，不影响主结论）`measureText` 不按字体度量（上游 #1650）

- 24px `ABC`=36、`i`=`W`=12、`段1`=24（等宽 0.5em 伪造值）；PR #1701 仍 open（未合入 0.3.0）。
- 当前 `canvas_kind.py` 仅用它填 `adv`（P101）；由于伪造值偏小，P101 不一定红，但 M2-AH 真实 `inkW` 受 P2/P3 破坏。

---

## 3. 23 条红逐条归因（与第 1 版相同；Chrome 基线已钉实）

| # | 判据 | 归因 | 修复归属 |
| ---: | :--- | :--- | :--- |
| 1–2 | M2-AG Image 圆角裁角/单调 | P1：`rr()` arcTo 空实现 | 几何 compat 可修 |
| 3 | M2-AG Image 本体铺满 | P1 修好后真跑仍翻：centerAvg ±20 被每张 Image 居中的 `IMG` 字迹污染（Obscura 字迹宽/位不同） | 文字面 → SKIP（截图补偿） |
| 4 | M2-AG 遮罩下对话框仍亮 | P1：Dialog `rr` 白底空实现 | 几何 compat 可修 |
| 5–6 | M2-AG ListTile 两行/单行 | P2：文字画到盒上方 | 文字面 → SKIP（截图补偿） |
| 7–9 | M2-AH 墨迹不超声明/声明不虚高/声明 ≥ 两端 advance | P2+P3 | 文字面 → SKIP |
| 10 | M2-AI canvas 侧同构 | P1（按钮底）+ P2（文字） | 混合；文字面 SKIP |
| 11–12 | M2-AK 占位符按 advance 画 / 边框闭合 | P1（边框）+ P2/P3（文字） | 混合；文字面 SKIP |
| 13–16 | M2-AD 极窄段无描边/选中环/跨端同构/真语料零回归 | P1：`rr` 描边与 `roundRect` 空实现 | 几何 compat 可修 |
| 17–18 | M2-AL 柱高服从数据 / 零基线 | P1：bar `rr` 填充异常 | 几何 compat 可修 |
| 19 | M2-AN 标题分级 | P2：bold 减半 + 基线错误 | 文字面 → SKIP |
| 20 | M2-AN 圆点是圆的 | P1：`rr(r=h/2)` 空实现 | 几何 compat 可修 |
| 21–22 | M2-AN 代码块底比字浅 / 节点有框有字且居中 | P1（底/框）+ P2/P3（文字） | 混合；文字面 SKIP |
| 23 | M2-AY 浅色第三色 | P1：禁用 Button `rr` 底空实现 | 几何 compat 可修 |

> 可修几何面约 12 条；文字/混合面约 11 条。逐判据 SKIP 只在文字面生效，不再整轮 `collect()` 一刀切 `unmeasurable=true`。
> **第 2 轮真跑回填**：`M2-AG Image 本体铺满` 归文字面 SKIP（上表 #3）→ 几何 11 条真绿、文字面 12 条 SKIP；`check_paint` 154 = **142 PASS / 0 FAIL / 12 SKIP**（全 `canvas-text-gap`）。

---

## 4. 对第 1 轮复核意见的逐条回填

| # | 复核意见 | 回填 |
| ---: | :--- | :--- |
| 1 | P3 绝对结论下早了；0.3.0 已修字体加载生命周期；#879 曾实证 data: + FontFace | 已实测：探针 5 `data:` CSS check=true 但渲染不变；FontFace(dataUrl) NetworkError；serve `--font-dir` 下 Canvas2D 的 SimHei/YaHei 仍逐项同豆腐块。P3 改为「在 fetch 与 serve 两条采集路径下 Canvas2D 未出现真实 CJK 字形」 |
| 2 | `data:` 与 `file://` 分开归因 | 已分表：file:// 一律 NetworkError（fetch 无 `--allow-file-access`，属权限/开关）；data: CSS 能注册但渲染不变；ArrayBuffer SyntaxError |
| 3 | #1899 不是 P1 直接上游 | 已改写：P1 无直接上游对应，仅探针 1 实测；#1899 另行注明（bezier/Path2D/stroke(path)） |
| 4 | 方案 C 评估偏保守；无需从零写 CDP，Playwright/Puppeteer 现成 | 已实测：零依赖 Node CDP 客户端打通 serve（`/json/version`、token、Host=127.0.0.1:9222、ws `/devtools/browser`、file:// 导航、`_mad_probe` 读取）；**但 Canvas2D 字体仍不生效**，所以 C 对 Canvas2D 文字无效（CDP 成本已证不高） |
| 5 | 方案 A 的 SKIP 口径过粗，应逐判据 | 采纳：几何 12 条走 compat 真跑；仅文字/混合面判据逐条 SKIP + 原因；不再整轮 unmeasurable |
| 6 | 补默认 Chrome 154 基线对照 | 已补：`.csiv/_chrome_baseline_out.txt` = `TOTAL 154 项，红 0，skip 0` |
| 7 | 固定镜像 digest | 已补：`sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d`（后续规格卡/脚本应 pin digest 或版本标签） |
| 8 | 「假绿」边界写死：补偿只服务截图/几何，不进 154 计分 | 采纳并写入 §2 P2 与方案 A′ |
| 9 | A′ 双轨单列方案 | 已列为 §5 方案 A′ |

---

## 5. 可选方案（第 2 版）

| 方案 | 做法 | 现状/依据 | 代价 / 风险 |
| :--- | :--- | :--- | :--- |
| **A′ 双轨（推荐）** | 默认 Chrome 跑 154 真绿（已复验）；`lumen_canvas.js` 加 Obscura 特性检测 compat：仅修 P1 几何（手写圆角/椭圆路径）+ 截图用文字补偿（不进计分）；Obscura/Podman 探针加能力检测，`check_paint` 仅对文字/混合面判据逐条 SKIP + 原因；Podman 负责虚拟渲染截图与几何验证；`finish.bat` 在 Podman=Obscura 模式下不跑 gate，gate 用默认 Chrome（双轨） | Chrome 基线 154/154 已钉实；P1 可修；P2/P3 已证明 Canvas2D 文字不可救 | 中文在 Obscura 截图里仍是豆腐块；SKIP 不是绿（按 E133 如实分列） |
| B. Podman 容器 + 无头 Chromium | 新增 Podman Chromium 虚拟渲染后端（容器内跑，不在宿主机前端） | 154 可在容器内真绿 | 镜像体积大；不再是 Obscura；需规格卡允许替换渲染后端；需拉新镜像/调 flags |
| C. Obscura serve + `--font-dir` + CDP | 容器 `serve --host 0.0.0.0 --port 9222 --allow-file-access --font-dir /work/.csiv/_fonts`，外部 CDP 客户端 | **CDP 已打通**（Host/token/Node 客户端均验证），但 Canvas2D 的 SimHei/YaHei 与 sans-serif 豆腐块逐项相同 → **对 Canvas2D 文字无效**；只可能帮 DOM/CSS 截图 | 不能解决 Lumen Canvas 文字；不推荐作为 M2-BH 主路径 |
| D. `data:` 字体 | `@font-face` data URL / FontFace(dataUrl) | 已测：CSS check=true 但渲染不变；FontFace(dataUrl) NetworkError | 不可行（已排除） |

### 建议

- **推荐 A′**：保持默认 Chrome 154/154 真绿与全部既有门禁，Podman/Obscura 作为虚拟渲染/几何验证通道（兼容层修 P1，文字面逐判据 SKIP 带原因）；后续若必须「容器内 154 真绿」，再单开一段评估 **B**（替换 Podman 容器内渲染引擎为 Chromium）。
- 若你拍板 **B**：请确认规格卡允许更换渲染后端（M2-BH 的目标由「Obscura 适配」改为「Podman 虚拟渲染」），并接受新镜像体积。

---

## 6. 待拍板问题（更新建议答复）

1. **data: 与 serve 验证**：已完成（探针 5、serve CDP、Chrome 基线、digest 均落盘）。
2. **拍板**：建议 **A′**；若规格允许换容器内渲染引擎选 **B**；C/D 对 Canvas2D 已排除。
3. **是否允许改 `lumen_canvas.js`**：按复核意见 3——特性检测隔离、Chrome 分支逐字节不变、补偿不进 154 计分、Chrome 基线已补。
4. **双轨口径**：接受 **A′**——`finish.bat` 在 Podman=Obscura 下不跑 gate，改跑默认 Chrome 154 回归；Podman 只出截图/几何；SKIP 带原因串、与 PASS 严格分列。

> 拍板结果（第 2 轮）：用户拍板 **A′ 双轨**，已实现并真机实测（见 `docs/规格卡-M2-BH-obscura.md` §9 与 §7 证据）；本节保留拍板时的待决清单。

---

## 7. 证据文件 / 复现

| 证据 | 路径 / 命令 |
| :--- | :--- |
| Chrome 基线 154/154 | `.csiv/_chrome_baseline_out.txt`（`run_m2bh_chrome_baseline.bat`） |
| Podman+Obscura fetch 实跑（131/23/0） | 用户终端输出；`run_m2bh_podman_live.bat` |
| 探针 1（图元） | `.csiv/_canvas_probe_out.txt` |
| 探针 2（字号/对齐/基线/字重 + file:// 字体） | `.csiv/_canvas_probe2_out.txt` |
| 探针 3（FontFace ArrayBuffer） | `.csiv/_canvas_probe3_out.txt` |
| 探针 4（/work 内相对与 file URL 字体） | `.csiv/_canvas_probe4_out.txt` |
| 探针 5（data: URL 字体） | `.csiv/_canvas_probe5_out.txt` |
| fetch --font-dir 测试 | `.csiv/_fontdir_probe_out.txt` |
| serve + --font-dir + CDP 测试 | `.csiv/_serve_probe_out.txt`（含 digest、`/json/version`、SimHei/YaHei 对照、`_mad_probe` 读数） |
| 镜像 digest | `sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d` |

**上游链接（已补直达，原文仍请复核）**：
- #606 无 CJK 字体：https://github.com/h4ckf0r0day/obscura/issues/606
- #1650 measureText 伪造：https://github.com/h4ckf0r0day/obscura/issues/1650
- #1701 measureText 走 TextEngine（open）：https://github.com/h4ckf0r0day/obscura/pull/1701
- #1899 Path2D 曲线 / stroke(path)（与 P1 不同组）：https://github.com/h4ckf0r0day/obscura/issues/1899
- #966 / #1235 `--font-dir` 仅 serve/mcp：https://github.com/h4ckf0r0day/obscura/pull/966 、https://github.com/h4ckf0r0day/obscura/pull/1235
- 字体加载生命周期 0.3.0 release notes（检索来源，待核原文）

**仍未验证项**：serve `--font-dir` 下同屏 DOM/CSS 文字是否真实加载了中文字体（与 Canvas2D 无关）；Podman Chromium 镜像体积/可用性（选 B 时才需评估）。
