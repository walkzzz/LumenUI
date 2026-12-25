# 规格卡 · M0-D 页面内运行（MoonBit 在浏览器里算布局）

日期：2026-12-25 ｜ 依赖：M0-C（`docs\规格卡-M0-C-Canvas渲染.md`）｜ 上游阶段：M0

## 一、这一步要解决的真问题

M0-C 的画法链是「MoonBit 在 node 里算 → 吐 JSON → 写进 `screens.js` → 页面照着画」。
页面本身**不运行任何 MoonBit 代码**，所以「MoonBit 能不能在浏览器里跑」这件事一直没被验证。
M0-D 只做一件事：让 `cmd/web` 的 js 产物**在页面里现场执行**，布局由 MoonBit 在浏览器内算出，
再由 Canvas 作画。这不是重构，是把一个未验证的假设变成事实或反例。

## 二、两条候选路线（都做了实验，不只挑能用的说）

### 路线 A：wasm-gc 当库用 —— 否

`moon build --target wasm-gc --release` 可产出 `main.wasm`（1,757,225 B），但模块面不适合当库：

```
IMPORTS  __moonbit_fs_unstable.{begin_read_string_array, finish_read_string, string_array_read_string,
                                string_read_char, begin_read_string, args_get, finish_read_string_array}
         __moonbit_time_unstable.{instant_now, instant_elapsed_as_secs_f64}
         spectest.print_char
EXPORTS  [_start]            ← 只有这一个，没有任何业务函数
```

`_start` + fs/time/spectest 意味着它是个 WASI 风格的**命令**，不是可嵌入的**库**。
要在浏览器里用，得自己写 glue 实现 fs/time/spectest 并设法拿到结果（没有导出符号可取）。
判据：**不采用**。理由是这不是「难」，是「出口被封住」——没有导出面就没有调用面。

### 路线 B：js 后端产物直接在页面里跑 —— 是

`moon build --target js --release` → `_build\js\release\build\cmd\web\web.js`（9,594,127 B）。
实测该文件的性质：

- **非 ESM、非 CJS**：首行即 `function _M0DTP311...`，全文件无 `export` / `module.exports` / `require(`
  → 就是一个普通脚本，`<script src>` 可以直接加载，不需要打包器。
- **唯一宿主依赖**：`const cryptoObj = globalThis.crypto;`（第 607 行）——浏览器原生就有。
- **入口在文件末尾**：一个自执行 IIFE，`for` 遍历 `corpus()`、调 `mount_nodes`/`layout_screen`/
  `layout_json`，每屏一行 `println`；而 `println` 落地为 `console.log(input)`。
- 无 `process` / `require` / `window` 依赖，故在页面里不会因为缺 node 环境而崩。

于是唯一的技术断点是**怎么把结果从 console 拿到 JS 手里**。三条路里选最不侵入的一条：

| 方案 | 代价 | 结论 |
|---|---|---|
| 给 MoonBit 加 js FFI 写 `globalThis` | 要碰 `extern "js"` 的 ABI，尚未验证 | 备选 |
| 改产物或加导出符号 | 手改生成物 = 伪造证据 | 否决 |
| **加载前劫持 `console.log` 收行** | 零改动 MoonBit 源码，产物原样 | **采用** |

劫持是显式的、可复核的：`live.html` 里先 `window.__LUMEN_LINES = []` 并替换 `console.log`，
再 `<script src="moon_live.js">`，`live.js` 解析 `SCREEN|名字|盒数|JSON` 行交给绘制层。
若 MoonBit 没跑起来，页面会显式打印「MoonBit 没有产出任何行」——**失败是可见的，不会静默空白**。

## 三、实现

| 文件 | 角色 |
|---|---|
| `assets\render\lumen_canvas.js` | 纯绘制层：`LumenCanvas.mount(docs)`，零布局逻辑（从 `viewer.js` 抽出） |
| `assets\render\viewer.js` | 离线路径薄壳：读 `window.LUMEN_SCREENS` 交给绘制层 |
| `assets\render\live.html` | 在线路径：劫持 `console.log` → 加载 `moon_live.js` → 绘制 |
| `assets\render\live.js` | 解析捕获行 → `LumenCanvas.mount` → 回写统计与 `document.title` |
| `assets\render\moon_live.js` | `cmd/web` 的 js 产物副本（构建时 `Copy-Item`，不手改） |

拆分动因：M0-C 时 `viewer.js` 一个文件既是绘制又是入口，M0-D 要复用同一份绘制代码喂两种数据源，
必须先把「几何→像素」与「数据从哪来」切开。这是为了让两条路径**画的是同一套代码**，否则对比没有意义。

## 四、判据与实测

| 编号 | 判据 | 阈值 | 实测 |
|---|---|---|---|
| D1 | 页面内由 MoonBit 现算布局 | 加载后 `__LUMEN_LINES` 含 8 行 `SCREEN\|` | PASS（8 行） |
| D2 | 与 M0-C 结果一致 | 屏数 8、盒合计 62 | PASS（8 / 62） |
| D3 | 几何无越界 | 越界 0 | PASS（0） |
| D4 | 失败可观测 | MoonBit 未跑时页面显式报错 | PASS（代码路径 + 文案存在） |
| D5 | 离线路径不回归 | `viewer.html` 仍出 8 屏 | PASS（截图复核） |
| D6 | 绘制耗时可见 | 页内报出「N 次重绘共 X ms」 | 实测 200 次共 **19.7 ms** ≈ 0.012 ms/屏（DPR2） |

证据：`assets\render\canvas_live.png`（在线）、`assets\render\canvas_8screens.png`（离线回归）。

## 五、截图逮到的真问题（不是推测）

**D-REG-01（已修）**：抽出 `lumen_canvas.js` 后第一次截离线页，画面**全白**。
原因：`viewer.html` 仍只引 `screens.js` + `viewer.js`，新 `viewer.js` 依赖 `window.LumenCanvas` 未定义，
`Cannot read properties of undefined` 直接中断脚本，页面只剩标题。
修法：`viewer.html` 补 `<script src="lumen_canvas.js">` 且置于 `viewer.js` 之前。
**这条的价值在于**：它证明「截图是有效判据」——如果只跑 `moon test`（41/41 全绿）和
`build_viewer.py`（8/8 逐盒一致），这个白屏一个字都不会报出来，因为两者都不碰页面。

按定律 7「只修代码 = 白修」，处置落到了门禁而不是只改一行 HTML：
新增 `tools\check_pages.py`，自动检查①每个 `<script src>` 的文件是否存在、②依赖 `LumenCanvas` 的脚本
之前是否已加载 `lumen_canvas.js`、③`live.html` 的加载顺序。已做正反两向验证：
正常页面 `errors=0 rc=0`；故意造一个缺 `lumen_canvas.js` 的页面，脚本报
`viewer.js 依赖 window.LumenCanvas，但 lumen_canvas.js 未在其之前加载` 并 `rc=2`。

## 六、已知缺口（不粉饰）

1. **靠 `console.log` 传递结果不是稳定接口**。若 MoonBit 改 `println` 落地方式或产物改成 ESM，
   本页静默失效（但会显式报「没有产出」，不会骗人）。长期做法是给 `cmd/web` 加导出符号 + 真 FFI。
2. **没有函数级调用面**：现在只能「跑完整 main 拿 8 屏」，不能「传一段 Lumen 源码进去拿一屏」。
   后者需要 js 导出函数，是 M1 的事。
3. **05_dialog 的覆盖层尺寸未定**：Dialog 算 360×122，画布却按背景列 360×136，底部留 14 px 空白；
   且 Dialog 宽度撑满全屏没有 max-width。属视觉规格缺失，不影响 D1–D5。
4. **wasm-gc 路线未作废到底**：本轮只证明「现状产物不能当库」，没证明「MoonBit 永远出不了 wasm 库」。
   若 M2 真要 wasm，需另开实验（`moon.pkg` 的 link/exports 配置或上游支持）。
5. **D6 的 0.012 ms/屏不是帧率**：这是在离屏画布上把同一批盒「原地重绘 200 次」的 CPU 时间，
   同位置重复绘制会被浏览器缓存掉不少光栅化成本，且**不含上屏合成**。它只能证明「绘制调用不是瓶颈」，
   `60 fps` 这条 M0 出关判据仍未测——要测必须在真窗口里用 `requestAnimationFrame` 长跑并计丢帧，属于 M2。

## 七、复现

```powershell
cd probe\lumen-moon
moon build --target js --release
moon test                                   # 41/41，M0-D 不改 MoonBit 代码
Copy-Item "_build\js\release\build\cmd\web\web.js" ..\..\assets\render\moon_live.js -Force

$chrome="C:\Program Files\Google\Chrome\Application\chrome.exe"
& $chrome --headless=new --disable-gpu --force-device-scale-factor=2 --window-size=1560,1250 `
  --screenshot="D:\forMoonbit365\LumenUI\assets\render\canvas_live.png" `
  "file:///D:/forMoonbit365/LumenUI/assets/render/live.html"
```

判读：截图上必须出现 `屏数 8 · 越界 0 · 盒合计 62 · 布局来源 MoonBit(js 产物在页面内运行)`。
双击 `live.html` 也能看（无同源限制，纯本地脚本）。

## 八、口径提醒

M0-D 让「布局核在浏览器里跑」，**不等于**「MoonBit 有 UI 后端」：绘制仍是 Canvas2D 由 JS 调用，
输入事件、原生窗口、60 fps 全部未测。R1 未解除，M0 kill 条件（「画不出带文字 8 组件屏」）的否定项
**不能**由本卡单独支撑。
