# 规格卡 M2-BH：Obscura 无头渲染适配（原生 + Podman 容器虚拟渲染）

> 阶段：M2-BH ｜ 契约：**1.41.0 不变**（不改库、不升版；无 MoonBit 生产代码变更）
> 状态：**第 2 轮复核已拍板 A′ 双轨（§9），实现与真机实测已落地**；未 commit / 未 push（等 M2-BH finish）
> 目标一句话：把像素采集/验收图从「写死 Chrome」改成可注入的无头渲染后端——**默认仍是 Chrome（既有门禁 154 项不变）**，
> 新增原生 Obscura（`obscura.exe fetch --dump html` / `--screenshot`）与 **Podman 容器里的 Obscura**（`LUMEN_BROWSER=podman`，
> 镜像固定 **digest** `docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d`（obscura 0.3.0，不跟 `latest` 滚动标签），
> `--network=none`、`--cap-drop=all`、工作区只读挂载、容器内截图后 `podman cp` 拷出）。
> **A′ 双轨口径（第 2 轮复核拍板）**：
> 1. **Chrome 轨 = 154 项像素计分轨**（默认后端，`check_paint` 154/154 红 0 skip 0；已复验 `.csiv/_chrome_baseline_out.txt`）；
> 2. **Podman/Obscura 轨 = 截图 + 几何验证轨**：`lumen_canvas.js` 特性检测 compat 只修 P1 几何（手写圆角/椭圆路径）+ 截图用文字补偿，
>    **补偿不进 154 计分**；`check_paint` 对 Obscura 明示的 Canvas2D 文字能力缺口（P2/P3）**逐判据 SKIP 带原因**
>    （`canvas-text-gap`，12 条），几何面约 11 条真跑真绿；预期 **142 PASS / 0 FAIL / 12 SKIP**（实跑为准）；
> 3. **SKIP 必须带原因串、与 PASS 严格分列，绝不计绿**（E133/E103）；
> 4. C（serve + `--font-dir` + CDP）通道已实测打通并保留，仅用于 DOM/CSS 截图；对 Lumen Canvas 文字无效（见 `docs/问题-M2-BH-Obscura兼容性.md`）。

## §1 起点与查证

### 1.1 仓库现状（M2-BG 结束，`d12a9c2`）

| 点 | 现状 |
| :--- | :--- |
| `tools/canvas_px.py` | `_chrome()` 解析 `LUMEN_CHROME` / 候选列表；`collect()` 直接拼 Chrome `--headless=new --dump-dom` 命令；`#px` 用字符串 find 取 |
| `tools/canvas_kind.py` | 自己再拼一遍同样的 Chrome 命令、自己 `html.unescape` 解析 `#px`（与 `canvas_px` 两份逻辑） |
| `check_paint` | P84–P101 等 65 条依赖 canvas 采集；浏览器不可用记 `[SKIP]` 退 3（三态协议 M2-AE） |
| 验收图 | `.csiv/_shot_be.py` / `_shot_bg.py` 直接调 Chrome `--headless=new --screenshot=` |
| 机器实测 | PATH 与常见目录**没有 podman / obscura**；有 Docker Desktop 的 `docker.exe`（本段不借用，按用户要求走 Podman） |

### 1.2 Obscura 查证（2026-12，web 检索，未在本机跑真二进制）

- 仓库 `https://github.com/h4ckf0r0day/obscura`，Apache-2.0，最新 **v0.2.9**（2026-12-10）；Rust 从零写的独立无头浏览器引擎（V8 + 自研 DOM/渲染栈 + CDP）。
- 发行包：Windows x64 `obscura-x86_64-windows.zip`（`obscura.exe` + `obscura-worker.exe` + `vcruntime140*.dll`，解压即用）；
  另有 `-stealth` / `-no-render` / `-no-render-stealth` 变体。截图必须 render-enabled 构建（标准包即可；`-no-render` 不可截图）。
- CLI：`obscura fetch <URL>` 载入并执行 JS；`--dump html` 输出**渲染后 HTML**（`text|links|markdown|assets|cookies|original` 等）；
  `-e/--eval <JS>` 结果按 JSON 打印；`--wait` 自适应 settle（5s 上限）；`--timeout <SECONDS>`（默认 30）；`--quiet` 抑制日志；
  `-s/--screenshot <FILE>` 截图（默认 1280×720；本段用 `OBSCURA_SHOT_W/H` 环境变量指定 1600×1680）。
- `file://`：CDP 的 `Page.navigate file://` 需 `--allow-file-access`（PR #158）；**CLI `obscura fetch file://...` 不走 CDP**，默认允许本地文件。
- Canvas2D：v0.2.8 修正直通 alpha 的 `getImageData`，v0.2.9 修正 Canvas2D `rect()`；**本段探针完全在顶层文档**，不触发「子 frame canvas getContext('2d') 为 null」的已知限制（#1537）。
- 风险（诚实边界）：自研渲染栈与 Chromium 在长尾 CSS/字体光栅化/合成器上可能有差异；WebGL 仅 Linux x86-64 预览（本仓探针不用 WebGL）；
  `file://` 子资源加载若被未来版本收紧、或 `getImageData` 不可用，采集器必须返回 `ok=false` → `check_paint` 记 SKIP 退 3，**不许假绿**。
- Docker/Podman 镜像：Docker Hub `h4ckf0r0day/obscura`（`latest` 跟踪最新稳定版；标签 `0.1.x` 为旧版）：
  `entrypoint=/obscura`，`CMD serve --port 9222 --host 0.0.0.0`，基于 `distroless/cc:nonroot`（uid 65532，约 57 MB 压缩）。
  覆盖 CMD 即 `podman run ... <image> fetch <URL> --dump html ...`；镜像**自带渲染引擎**。
- Windows Podman 挂载注意：Podman Machine（WSL2）默认把 Windows 盘挂在 `/mnt/<drive>`（且可能只读）；
  本段把宿主机 `D:\...\LumenUI` 自动映射为 `/mnt/d/.../LumenUI:/work:ro`，并可用 `LUMEN_PODMAN_SRC` 覆盖。

## §2 决断

**D1 默认仍是 Chrome，新后端只能显式注入。** 既有门禁、`check_skip` 基线（65）与 154 条 `check_paint` 一行不变；
新后端入口：

| 环境变量 | 行为 |
| :--- | :--- |
| `LUMEN_BROWSER` 不设/空 | Chrome（旧行为：`LUMEN_CHROME` 或候选列表）；若同时设了非空 `LUMEN_OBSCURA`（非 none/off/0）→ 原生 Obscura（显式路径即选择） |
| `LUMEN_BROWSER=chrome` | 只看 Chrome（忽略 `LUMEN_OBSCURA`） |
| `LUMEN_BROWSER=obscura` | 只看原生 Obscura：路径 `LUMEN_OBSCURA` 优先，否则 PATH 的 `obscura(.exe)`；缺 → `obscura-missing` 不可测（不回落 Chrome） |
| `LUMEN_BROWSER=podman` | Podman 容器跑 Obscura：`LUMEN_PODMAN`（或 PATH 的 `podman(.exe)`）；镜像 `LUMEN_OBSCURA_IMAGE`（默认固定 digest `docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d`）；缺 → `podman-missing` 不可测（不回落 Chrome） |
| `LUMEN_BROWSER=none/off/0` | 强制不可测（`browser-disabled`） |
| 其它值 | `browser-invalid` 不可测（不静默回落） |
| `LUMEN_CHROME=none/off/0` | 旧口径保留：Chrome 分支不可测 |

**D2 命令模板（原生 Obscura）。**
- DOM 采集：`obscura fetch <file-url> --dump html --quiet --timeout <ceil(ms/1000)>`
- 截图：`obscura fetch <file-url> --screenshot <out> --quiet --timeout <ceil(ms/1000)>`，环境 `OBSCURA_SHOT_W/H=1600/1680`。
不改写 `--eval` 路线：`--dump html` 与 Chrome `--dump-dom` 都是 HTML 序列化，共用 `<pre id="px">` 提取器（`extract_px`，统一 `html.unescape` 还原实体，收掉 M2-AH 那类 `&amp;` 坑）。

**D3 Podman 容器模板（虚拟渲染，不在前端渲染）。**
- DOM 采集：
  `podman run --network=none --cap-drop=all --security-opt no-new-privileges --rm --read-only --tmpfs /tmp:rw,size=64m -v <src>:/work:ro <image> fetch file:///work/... --dump html --quiet --timeout <secs>`
- 截图：
  `podman run --network=none --cap-drop=all --security-opt no-new-privileges --name lumen-shot-<rand> --user 0:0 --env OBSCURA_SHOT_W=1600 --env OBSCURA_SHOT_H=1680 -v <src>:/work:ro <image> fetch file:///work/... --screenshot /lumen_shot.png --quiet --timeout 60`
  然后 `podman cp lumen-shot-<rand>:/lumen_shot.png <out>`、`podman rm -f lumen-shot-<rand>`。
- 为什么截图不直接挂输出目录：Podman Desktop/Windows 默认 Windows 盘挂载可能只读；写容器可写层再 `cp` 不依赖宿主机目录在 VM 内可写。
- 为什么 `--user 0:0` 只用于截图：非 root 用户 uid 65532 在 distroless 根文件系统上不一定可写 `/lumen_shot.png`；
  容器是 rootless、`--network=none`、工作区只读、`--cap-drop=all`，JS 只跑仓库内可信探针；DOM 采集仍用镜像默认 nonroot。
- URL 映射：宿主机 `file:///D:/<ROOT>/x` → 容器 `file:///work/x`（`container_url`）；卷源 `D:\<ROOT>` → `/mnt/d/<ROOT>`（`podman_host_root`，`LUMEN_PODMAN_SRC` 可覆盖）。

**D4 公共采集层只保留一份。** `canvas_kind.collect` 不再自己拼 Chrome 命令：统一调用 `canvas_px.dump_dom` + `canvas_px.extract_px`；成功返回附加 `via ∈ {chrome, obscura, podman}` 供验收/日志识别。

**D5 缺口必须显式不可测（不假绿）。**
- 浏览器/容器缺失 → `ok=false, unmeasurable=true`，不启动子进程；
- 探针页 `#px` 为 `PENDING` / 缺失 / JSON 坏 → 各自点名；
- **探针页自己返回 `{"ok": false, "why": ...}`（例如 `getImageData is not a function`）必须直接 `ok=false`**，不能只靠缺屏间接发现——`canvas_px.collect` 与 `canvas_kind.collect` 都显式判 `obj.get("ok") is False`（本段发现并修的观测侧缺口，B1/台账）。
- `check_paint` 对 `ok=false` 一律 `[SKIP]` 退 3（三态协议不变）。

**D6 判据落点：新第 12 道门禁 `tools/check_obscura.py`（O1–O12）+ `check_skip` 增 S1b。**
`check_obscura` 不要求本机真装 Obscura / Podman：用注入 env + 假进程/假 HTML 钉住决策与解析；
`check_skip` S1b 在 `LUMEN_BROWSER=obscura`、`LUMEN_BROWSER=podman` 且可执行缺失时各跑一次 `check_paint`，要求 rc=3、`[SKIP]`×65、`[FAIL]`=0、原因含对应 `missing`（证明不回落 Chrome）。

**D7 本段不做。** 不改库/契约/盒表/语义/导出/错误码/12 屏语料；不改 `check_paint` 154 条判据与其阈值；
不自动下载镜像、不自动装 Podman、不把默认后端切走（用户 bat 显式设 `LUMEN_BROWSER=podman`）；不做 CDP 会话、不做 Playwright/Puppeteer；
不把前端 Canvas 绘制层换掉（只换「观测/验收渲染」后端）；不在容器里联网抓网页（`--network=none`，只读本地探针）。

## §3 契约

**不变。** `apiVersion` 仍 1.41.0、导出 13 / 盒 38 字段 / 语义 15 字段 / `dispatchRules` 49 / 错误码 10 / 12 屏语料。
零 MoonBit 生产代码变更；`moon test` 381、`cmd/api` 103、`check_api` 339、`check_paint` 154 全部不变。

## §4 预置判据

### 4.1 第 12 道 `check_obscura.py`（O1–O12）

| # | 判什么 | 防的假绿 |
| :--- | :--- | :--- |
| O1 | 默认（无后端 env）走 Chrome；`LUMEN_OBSCURA=路径` 显式选原生 Obscura；`LUMEN_BROWSER=chrome` 覆盖；`none` 强制不可测；拼错 `invalid`；旧 `LUMEN_CHROME=none` 仍 `chrome-missing` | 默认被悄悄换掉 / 拼错 env 静默回落 |
| O2 | Obscura 缺失 / `LUMEN_OBSCURA=none` / 路径不存在 → `obscura-missing`（不回落 Chrome）；PATH 命中可用 | 没装 Obscura 时拿 Chrome 冒充 |
| O3 | 原生 Obscura DOM 参数 = `fetch URL --dump html --quiet --timeout 25`，不含 Chrome 标志；Chrome 旧参数逐项不变 | 命令没换或 Chrome 门禁被改 |
| O4 | 原生 Obscura 截图参数 = `fetch URL --screenshot OUT --quiet --timeout 60` + `OBSCURA_SHOT_W/H=1600/1680`；Chrome 旧参数不变 | 视口丢了/截图仍跑前端 |
| O5 | `extract_px` 对 Chrome/Obscura 两种 HTML 同构；实体还原（`A&B <x>`）；PENDING / 缺 `#px` / 坏 JSON 显式报错 | `&amp;` 静默漏测 / 空读数被当成功 |
| O6 | `canvas_px.collect` 经原生 Obscura 适配器真走 `fetch --dump html`；十屏（8 档 + t09 + t09b）齐且 `via=obscura` | 适配器只是摆设 / 少屏 |
| O7 | 探针十屏齐但 `ok=false`（`getImageData` 报错）→ `collect` 必须 `ok=false` 且带原因；缺二进制不启动子进程、`unmeasurable=true` | **能力缺口被当绿**（本段 B1 修） |
| O8 | `canvas_kind.collect` 走同一适配器（`fetch --dump html --timeout 30`），11 屏齐、`via=obscura` | 两个采集器只改了一个 |
| O9 | 截图经原生 Obscura 路由；`OBSCURA_SHOT_W/H` 传入环境；未写出 PNG → 显式 `ok=false` | 截图失败静默返回成功 |
| O10 | Podman 后端解析：`LUMEN_BROWSER=podman` + `LUMEN_PODMAN` 可执行；镜像默认固定 digest `docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d`（0.3.0）可被 `LUMEN_OBSCURA_IMAGE` 覆盖；缺失/`none` → `podman-missing`（不回落 Chrome） | Podman 缺失时退回 Chrome 偷跑 |
| O11 | Podman DOM 参数含 `--network=none --cap-drop=all --security-opt no-new-privileges --rm --read-only --tmpfs /tmp:rw,size=64m -v <src>:/work:ro`（可选 `LUMEN_PODMAN_FONT_SRC` → `:/fonts:ro`）`<image> fetch file:///work/... --dump html --quiet --timeout 25`；Windows 路径映射 `/mnt/d/...`；截图加 `--name/--user 0:0/--env OBSCURA_SHOT_W/H` 且无 `--rm`；不含 Chrome 标志 | 容器联网/可写/仍走前端；卷与 URL 映射错 |
| O12 | Podman 截图路由：`run` → `podman cp <name>:/lumen_shot.png <out>` → `podman rm -f <name>`；`ok` 且 `bytes>0` | 截图丢在容器里/不清理容器 |

### 4.2 `check_skip` S1b（6 项 → 6 项，原 5 项 + S1b）

| # | 判什么 | 期望 |
| :--- | :--- | :--- |
| S1b | `LUMEN_BROWSER=obscura LUMEN_OBSCURA=none` 与 `LUMEN_BROWSER=podman LUMEN_PODMAN=none` 各跑 `check_paint` | 两次都 rc=3、`[SKIP]`=65、`[FAIL]`=0、`skip 65`，且原因分别含 `obscura-missing` / `podman-missing` |

### 4.3 变异（`.csiv/mut_bh.py`，5 刀）

| 变异 | 改法 | 预期抓它的门 |
| :--- | :--- | :--- |
| BH-1 忽略 `LUMEN_BROWSER=obscura` | `want_obscura` 改成只认 `LUMEN_OBSCURA` 路径 | check_skip S1b（显式 Obscura 缺失时退回 Chrome → skip=0） |
| BH-2 原生 Obscura DOM 命令退化成 Chrome | `dom_argv` 的 Obscura 分支返回 `--headless=new --dump-dom` | check_obscura O3 |
| BH-3 `#px` 不还原 HTML 实体 | `extract_px` 去掉 `html_unescape` | check_obscura O5 |
| BH-4 collect 忽略探针 `ok=false` | `if obj.get("ok") is False:` → `if False:` | check_obscura O7 |
| BH-5 Podman 容器不再隔离网络 | `_podman_prefix` 去掉 `--network=none` | check_obscura O11 |

## §5 顺序口径

1. `canvas_px` 抽公共后端层（`resolve_browser` / `extract_px` / `dump_dom` / `run_screenshot`）→ 2. `canvas_kind` 改调公共层 → 3. `check_obscura` O1–O12（先红：函数/模块不存在）→ 4. `check_paint` 154 回归不变 → 5. `check_skip` S1b → 6. 变异 `mut_bh` 5/5 → 7. 验收图 `bar16_accept.png` → 8. gate 12 道 → 9. 文档/台账/度量/提交/推送/csiv 复评。

## §6 实现清单

1. `tools/canvas_px.py`：`resolve_browser`（chrome / obscura / podman / none / invalid）、`podman_host_root`、`container_url`、`_podman_prefix`、`podman_dom_argv`、`podman_shot_argv`、`dom_argv`、`shot_argv`、`extract_px`（统一 unescape + 正则取 `<pre id="px">`）、`dump_dom`、`run_screenshot`（Chrome / 原生 Obscura / Podman run→cp→rm）、`collect` 显式判 `obj.ok==false`、返回 `via`。
2. `tools/canvas_kind.py`：删掉重复 Chrome 调用与本地 unescape；改用 `canvas_px.dump_dom` + `canvas_px.extract_px`；显式判 `obj.ok==false`；返回 `via`。
3. `tools/check_obscura.py`：O1–O12，新增第 12 道门禁（假进程不需要真装 Obscura/Podman）。
4. `tools/check_skip.py`：S1b（obscura + podman 两种缺失后端均走不可测，不回落 Chrome）。
5. `tools/gate.py`：第 12 道 `check_obscura`；TOTAL 11 → **12** 道。
6. `.csiv/mut_bh.py` + `mut_bh_result.json`（BH-1..5）、`bar16_accept.html` + `_shot_bh.py`（→ `assets/render/bar16_accept.png`）、`_finish_bh.py` + `run_m2bh_finish.bat`。
7. Podman 落地脚本（用户机器执行）：`run_m2bh_podman_setup.bat`（检查/引导 Podman + `podman pull docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d` + 版本冒烟）、`run_m2bh_podman_live.bat`（设 `LUMEN_BROWSER=podman` 跑 `check_obscura` + `tools/obscura_live_check.py` + `_shot_bh.py`；A′ 轨期望 `TOTAL 154、红 0、skip 12`）；探针脚本 `run_m2bh_canvas_probe{,2,3,4,5}.bat` / `run_m2bh_fontdir_probe.bat` / `run_m2bh_serve_probe.bat` / `run_m2bh_chrome_baseline.bat` 与 `tools/obscura_*.py|mjs`（证据可重跑）。
8. `docs/规格卡-M2-BH-obscura.md`（本文）+ `docs/准出判据.md` **E133** + `设计概要.md` §13BE + `probe/lumen-moon/README.md` M2-BH 段 + `.csiv/layers.json` 注 + `obs_bh.json`；`.csiv/_issue_bh1.md`（B1 观测缺口）。

## §7 本轮不做

- 不把默认渲染后端改成 Obscura/Podman；默认 Chrome 保证既有门禁可复现（用户需要容器虚拟渲染时由 `run_m2bh_podman_live.bat` / `LUMEN_BROWSER=podman` 显式开启）。
- 不自动安装 Podman / 不自动 pull 镜像（需网络与 WSL2，交用户 bat）；不依赖 Docker Desktop。
- 不重写前端 Canvas 绘制层与 Pillow 侧；A′ 只在 `lumen_canvas.js` 加特性检测 compat（Chrome 分支逐字节不变，不进 154 计分）；不改 154 条判据的阈值与三态协议（只对文字面 12 条按能力门控 SKIP）。
- 不做容器内 HTTP 服务（`--network=none` 只读挂载本地探针；file:// 若被 Obscura 拒绝 → 显式 SKIP，后续段再评估本地 HTTP 回退）。
- 不加导出/错误码/盒字段/语料；不升契约版本。

## §8 撞红与回填

**实测环境**：初版时本机无 Obscura 二进制、无 Podman（只有 Docker Desktop，按用户要求不用），所以 O1–O12 走注入/假进程验证；
**第 2 轮起本机已装 Podman + Obscura 0.3.0（digest pin）并真跑**：O1–O12 全 PASS、Chrome 基线 154/154、Podman 首跑 131/23/0，
归因与 A′ 双轨落地见 `docs/问题-M2-BH-Obscura兼容性.md` 与本文 §9。

### 8.1 起点红（预置）

`tools/check_obscura.py` / `tools/canvas_px.py` 的 `resolve_browser` / `canvas_px.dump_dom` 尚不存在时：
`check_obscura` 第一条（import / 属性缺失）即红；`gate` 第 12 道红（模块不存在）。

### 8.2 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | `canvas_px.collect` 原先只检查缺屏，**没有检查探针页返回的 `{"ok": false}`**；若浏览器缺 `getImageData` 但探针仍把所有屏塞进 `screens`（或未来探针改成不 break），会拿坏读数当成功 | 代码审读发现；`canvas_kind` 同样只看缺屏；无测试红；第 2 轮真跑 `mut_bh` 发现 BH-4 MISSED：成功路径直接 `return obj`，探针的 `ok=false` 仍透传，显式判据被绕过 | 两处采集器都加 `if obj.get("ok") is False: return ok=false + 原因`，并在**成功路径显式 `obj["ok"] = True`**（探针 ok 不透传）；O7 用「十屏齐 + ok=false + why=getImageData」钉住；记台账 minor 当场关闭（191 → 192 全闭） |

### 8.3 收口读数（以实际日志/`metrics.json` 为准）

| 项 | 前（M2-BG） | 后（M2-BH） |
| :--- | :--- | :--- |
| 契约 | 1.41.0 | **1.41.0 不变** |
| `moon test` / `cmd/api` | 381 / 103 | **381 / 103 不变** |
| `check_api` / `check_paint` | 339 / 154（skip 基线 65） | **339 / 154（skip 基线 65，不变）** |
| `check_skip` | 5 项 | **6 项（+S1b）** |
| `check_obscura` | — | 第 12 道，**O1–O12** |
| gate | 11 道全绿 | **12 道全绿** |
| 变异 | `mut_bg` 4/4 | **`mut_bh` 5/5（BH-1..5）** |
| 台账 / 设计过程 | 191 全闭 / 90 | **192 全闭 / 93** |
| kb | 614 | 由 `gen_agent --rebuild` 重建（规格卡 68 + E133） |
| 真容器实测 | — | **已实测（第 2 轮）**：Podman + Obscura 0.3.0 = 131 PASS / 23 FAIL / 0 SKIP；A′ 后 154 = 142/0/12（全 `canvas-text-gap`）；Chrome 基线 154/154 |

**E133 立**：外部无头渲染后端的适配必须满足三条——默认后端回归不变；新后端只能显式注入且参数独立可判；
能力缺口（缺二进制/缺 `getImageData`/`file://` 不通）一律落到 `ok=false → SKIP`，不许回落或假绿。

## §9 第 2 轮复核拍板：A′ 双轨落地（Obscura 0.3.0 实测后）

### 9.1 实测证据（全部落盘）

- **Chrome 基线**：`.csiv/_chrome_baseline_out.txt` → `TOTAL 154 项，红 0，skip 0`；默认 Chrome 仍是 154 项计分轨。
- **Podman + Obscura 0.3.0 fetch 实跑**：154 项 = 131 PASS / 23 FAIL / 0 SKIP；23 条红逐条归因见 `docs/问题-M2-BH-Obscura兼容性.md` §3。
- **固定 digest**：`sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d`（obscura 0.3.0）；`DEFAULT_OBSCURA_IMAGE`、`run_m2bh_podman_setup.bat`、`run_m2bh_podman_live.bat` 全部改 pin digest。
- **排除的路线**：fetch 无 `--font-dir`；`file://` 字体 NetworkError（权限/开关，非能力定论）；`FontFace(ArrayBuffer)` SyntaxError；`data:` CSS check=true 但渲染仍豆腐块；**serve + `--font-dir /work/.csiv/_fonts` + `--allow-file-access` + CDP 已打通**（Host 需 `127.0.0.1:9222`、token、ws `/devtools/browser`），但 Canvas2D 的 `SimHei` / `Microsoft YaHei` 与 sans-serif 豆腐块逐项同（24px bbox `[12,46,55,59]` n=228；32px `[13,39,78,59]` n=513）→ C 通道保留给 DOM/CSS 截图，不用于 Canvas 文字。

### 9.2 决断

**D8 `lumen_canvas.js` 加 Obscura 特性检测 compat（只服务截图/几何，不进 154 计分）。**
- `COMPAT`：启动时用 24×24 离屏 canvas 探测 `roundRect` / `arcTo` / `ellipse` 是否出墨；任一不出墨 → `COMPAT=true`（Chrome 全出墨 → false，原有的 `arcTo` / `roundRect` / `ellipse` 调用序列与像素输出逐字节不变）。
- compat 分支：`rrPath()` 用 `moveTo/lineTo/arc` 手写圆角路径；`drawSel` 选中环走 `rrPath`；`ellipsePath()` 用 48 段多边形近似；`text()` 做字号 ×4/3（抵消 ~0.75×）、手算 `tabsTextW` 对齐、`top` 基线→alphabetic 换算 `y + px*S*0.95`（基于原始字号，不与 ×4/3 叠加）、粗体手动双描（不用 `bold` 关键字）；**注释明确不进入 154 项像素计分**。
- `TEXT_OK`：20px `fillText('HH', 60, 8)` + `textBaseline='top'` + `textAlign='center'`，检查墨迹 `minY ≥ 8` 且横向中心 ±6；Chrome true，Obscura 0.3.0 false。
- 导出 `compat: COMPAT, textOk: TEXT_OK`；两探针页把 `caps = {compat, text}` 写进 `#px` JSON，`collect()` 原样带回。

**D9 `check_paint` 逐判据能力门控（不再整轮 `unmeasurable=true`）。**
- `CPX/CK` 的 `caps.text is False` 时只对 12 条文字/混合面判据记 SKIP，原因串固定：
  `canvas-text-gap：Canvas2D 文字排版/字体缺口（Obscura 0.3.0；仅截图补偿，不进 154 计分）`；
- 12 条：M2-AG Image 本体铺满（第 2 轮真跑补：centerAvg ±20 被每张 Image 居中的 `IMG` 字迹污染）、M2-AG ListTile 两行/单行；M2-AH 墨迹不超声明/声明不虚高/声明 ≥ 两端 advance；M2-AI canvas 侧同构；
  M2-AK TextField 占位符按 advance 画/边框闭合 + 灰占位符 vs 墨真值；M2-AN 标题分级/代码块底比字浅 20+/节点有框有字且居中；
- 其余 142 条在 Obscura 轨真跑：几何 11 条（Image 2（圆角裁角/单调）、Dialog 亮、AD 4、AL 2、AN 圆点、AY 浅色第三色）应真绿；
- `tools/obscura_live_check.py` 判读 A′ 轨：要求 `TOTAL 154、红 0、skip 12`，且 12 条 `[SKIP]` 全部带 `canvas-text-gap`（其它 SKIP 一律判失败）。

**D10 finish 双轨。**
- `run_m2bh_finish.bat` 仍设 `LUMEN_BROWSER=podman`；`_finish_bh.py` 的 gate 步骤用 `GATE_ENV`（`LUMEN_BROWSER=chrome`，清掉 OBSCURA/PODMAN/CHROME 注入）→ 12 道门禁在默认 Chrome 计分轨跑 154/154；
- 步骤 8 跑 `obscura_live_check.py`（Podman/Obscura A′ 轨：154/0/12 全 text-gap）+ 还原 fixture + `_shot_bh.py`（Podman 截图）；
- SKIP 不计绿、不隐瞒；Chrome 轨与 Podman 轨分列打印。

### 9.3 读数预期（实跑为准）

| 轨 | 预期 | 证据 |
| :--- | :--- | :--- |
| Chrome（计分轨） | gate 12 道全绿；`check_paint` 154/154 红 0 skip 0 | `.csiv/_chrome_baseline_out.txt` |
| Podman/Obscura（截图+几何轨） | `check_paint` 154 = 142 PASS / 0 FAIL / 12 SKIP（全 `canvas-text-gap`） | `obscura_live_check.py` 判读 |
| `check_obscura` / `check_skip` | 12 项 / 6 项仍全绿（`check_skip` S1b 双后端缺失 skip 65 不变） | gate 12 道 |

### 9.4 不做

- 不把 `check_paint` 的 154 项计分改成 Obscura 的结果；不把文字补偿算进 154；不把 SKIP 当 PASS；
- 不改契约（仍 1.41.0）、不改导出/盒字段/语义/规则/错误码/12 屏；
- 不删 C 的 CDP 通道（保留给 DOM/CSS 截图：`tools/obscura_cdp_probe.mjs`、`tools/obscura_serve_probe.py`）；
- 不换 Podman 容器内渲染引擎（B 方案另开一段评估）。
