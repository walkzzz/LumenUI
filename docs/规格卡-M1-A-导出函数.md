# 规格卡 · M1-A 导出函数（把布局核变成可调用的库）

日期：2026-12-25 ｜ 依赖：M0-D（`docs\规格卡-M0-D-页面内运行.md`）

## 一、为什么这件事必须做

M0-D 证明了「MoonBit 代码能在页面里跑」，但那是**跑一遍 main**：产物没有导出符号，
页面只能劫持 `console.log` 去猜它打印了什么。这有三个硬伤：

1. 不能「传一段源码进去拿一屏」，只能吃内置语料；
2. 宿主与产物的耦合点是 `println` 的实现细节，随时会断；
3. 没有任何类型契约，JS 侧拿到的是字符串，出错只能在运行时炸。

M1-A 的目标只有一个：**给布局核装上导出符号**，让「一段 DSL 文本 → 一屏盒表」变成一次函数调用。

## 二、试错记录（先说错的，再说对的）

| # | 写法 | 结果 |
|---|---|---|
| 1 | `link(js, exports=[...])` | [E4192] unexpected token `,` —— `link(` 认，参数得是命名对象 |
| 2 | `link(js: { exports: [...] })` | [E4192] unexpected token exports |
| 3 | `link(js: { "exports": [...] })` | [E4192] Unexpected key 'link' |
| 4 | `options(link: { "js": { "exports": [...] } })` | **通过**（但警告：`link.js.exports` 已废弃，建议用 `#export_name`） |
| 5 | `pkgtype(kind: "foreign_library")` + `options(link: {...})` | `pkgtype` 必需；只留 `options(link: { "js": { "format": "iife" } })` 时不报 Warning [0027] |
| 6 | `pkgtype(kind: "foreign_library")` + 每函数 `#export_name("lumen_…")` + `options(link: { "js": { "format": "iife" } })` | **M2-BE 收尾起采用**：`moon build --release` 零警告；13 个导出仍挂 `globalThis.lumen_*`（`check_api` 40b 实测） |

关键点：配置要包在 `options(...)` 里；`exports` 只能导出**本包内** `pub fn`
（文档原话：依赖包的导出不会传到下游产物，要暴露就给依赖写一层包装函数）。

## 三、产出与契约

`cmd\api`（`pkgtype(kind: "foreign_library")`）导出三个函数，构建自动生成 `api.d.ts`：

```
export function lumen_corpus(): MoonBit.String;                 // [{"name","source"}]
export function lumen_check(source: MoonBit.String): MoonBit.String;   // {mounted,rejected,deferred,diags[]}
export function lumen_layout(source: MoonBit.String): MoonBit.String;  // [{"id","kind","x","y","w","h","depth","label",...}]
```

实现要点（都在 `cmd\api\api.mbt`）：
- `lumen_layout` 走 `mount_nodes(split_lines(src))` → `layout_screen` → `layout_json`，
  与 native 后端**同一套代码**，所以两端可比（不是两份实现互相对照）。
- `split_lines` 是新增能力：此前 `mount_nodes` 只吃 `Array[String]`，JS 传进来的是整段文本。
  实测 `String::split` 产出 `StringView`，要 `part.to_owned()` 才能入 `Array[String]`（旧写法 `to_string()` 现报 Warning [0020]）。
- `jesc` 自己写，不引 JSON 库：只处理 `" \ \n \r \t`，字符遍历用 `for c in s` 拿 `Char` 再 `c.to_int()`。

## 四、格式选型：esm 还是 iife（这条决定页面能不能双击打开）

| 格式 | 产物尾部 | `file://` 直接打开 | 结论 |
|---|---|---|---|
| `esm`（默认） | `export { ... as lumen_layout }` | **不行**：Chrome 对 `file://` 的模块脚本做 CORS 拦截（origin null） | 留给打包器/HTTP 场景 |
| `iife` | `globalThis.lumen_layout = ...` | **可以**：普通脚本，双击即开 | **采用** |

代价是污染 `globalThis`（三个函数名）。在「本地探针 + 手工验证」这个阶段，
双击能打开比命名空间干净更重要；将来接打包器再切回 esm。

## 五、判据与实测

| 编号 | 判据 | 阈值 | 实测 |
|---|---|---|---|
| A1 | 有导出符号 | `api.js` 尾部出现 `globalThis.lumen_layout` | PASS |
| A2 | 与 native 逐字段一致 | 8/8 屏、每盒 id/kind/x/y/w/h/depth/label 全等 | **PASS（62 盒）** |
| A3 | 闸门仍有效 | 未知组件 E1c、不闭合 E0 均 `rejected>0` | PASS |
| A4 | 与 P8 口径对齐 | 63 行逐行判定后 62 通过 1 失败 | PASS |
| A5 | 页面真调用 | `live.html` 统计行写明「iife 导出函数 lumen_layout」 | PASS（8 屏 / 62 盒 / 越界 0，MoonBit 现算 17.9ms） |
| A6 | 能算任意源码 | `play.html` 打开 `#07_error` 得 4 盒、诊断 mounted 4 | PASS |

门禁脚本：`node tools\check_api.mjs`（A2–A4 全自动，`rc=0` 才算过）。
它同时是定律 7 要求的「沉淀」：把「导出符号是否真被调用」从人工核对变成可复跑的判定。

## 六、页面改造

| 文件 | 变化 |
|---|---|
| `assets\render\live.html` / `live.js` | 去掉劫持 `console.log`；改为 `window.lumen_corpus()` + `window.lumen_layout(source)` |
| `assets\render\play.html` / `play.js` | **新增**：左源码右布局，带诊断面板；支持 `#屏名` 直达 |
| `assets\render\lumen_api.js` | `cmd/api` 的 iife 产物副本（9.94 MB，构建物，已 gitignore） |
| `tools\check_pages.py` | 规则从「必须加载 moon_live.js」改为「必须加载 lumen_api.js 且消费脚本在其后」 |

`moon_live.js`（cmd/web 的 console 版产物）保留但页面不再依赖，作为 M0-D 的历史路径。

## 七、已知缺口

1. **布局仍只在 JS 后端可调用**：native 侧没有等价 C ABI，跨界一致性靠 `check_api.mjs` 比对落盘 JSON 维持。
2. **`lumen_layout` 不收错误码**：源码有错时它返回「能布局的部分」，错误只从 `lumen_check` 拿；
   宿主必须两次调用。合并成一次调用（返回 `{boxes, diags}`）是 M1-B 的事。
3. **`globalThis` 污染**：iife 的代价，接打包器时改 esm。
4. **无版本协商**：`api.d.ts` 有类型但没版本号，宿主无法判断产物新旧。

## 八、复现

```powershell
cd probe\lumen-moon
moon build --target js --release
Copy-Item "_build\js\release\build\cmd\api\api.js" ..\..\assets\render\lumen_api.js -Force
cd ..\..
node tools\check_api.mjs        # A2–A4，必须 RESULT OK
python tools\check_pages.py     # 页面装载顺序，必须 errors=0
# 截图
& $chrome --headless=new --force-device-scale-factor=2 --window-size=1560,1520 `
  --screenshot="$PWD\assets\render\canvas_live.png" "file:///D:/forMoonbit365/LumenUI/assets/render/live.html"
& $chrome --headless=new --force-device-scale-factor=2 --window-size=1400,900 `
  --screenshot="$PWD\assets\render\canvas_play.png" "file:///D:/forMoonbit365/LumenUI/assets/render/play.html#07_error"
```

## 九、测试收集陷阱（本轮最重要的发现之一）

`cmd/api` 声明 `pkgtype(kind: "foreign_library")` 后，**默认 `moon test` 不收集它的测试**：

```
$ moon test
Total tests: 42, passed: 42, failed: 0      ← 当时对外报的"全绿"
$ moon test -p walkzzz/lumen-moon/cmd/api
Total tests: 4, passed: 4, failed: 0        ← A01–A04 其实从没跑过
```

这条陷阱有两层伤害：
1. **「全绿」掩盖了未测**：A01–A04 断言的是导出函数的契约（JSON 盒数、错误码、语料换行转义），
   恰恰是最该测的地方，却是唯一没跑的地方；
2. **变更覆盖率被系统性低估**：`cΔ` 只有 **0.2143**，因为 `api.mbt` 的新增行一条都没被执行。
   补跑后同一变更集升到 **0.9048**（38/42 可判语句），跨过 0.6 阈值——这说明此前的低分
   不是「代码没测」，而是「测试没跑」。

处置（定律 7：只修代码 = 白修）→ 门禁 `tools\check_tests.py`：

| 规则 | 判定 |
|---|---|
| 默认包集 | 0 失败，且用例数 ≥ 46（低于基线即报「用例被删或包被漏收集」） |
| `cmd/api` | 必须能被 `-p` 跑起且 ≥ 4 个用例 |
| 登记完整性 | 仓库内所有含 `*_test.mbt`/`*_wbtest.mbt` 的包都必须在检查表里（排除 `.mooncakes` 与 `_build`） |

正反双向实测：正常 `rc=0`；临时把 `api_wbtest.mbt` 改名后
`FAIL 默认包集只有 42 个用例，低于基线 46` + `FAIL cmd/api 只有 0 个用例`，`rc=2`。

覆盖率口径也随之固化（`.csiv/cov_m1a3.sh`）：
`moon test --enable-coverage` + `moon test -p walkzzz/lumen-moon/cmd/api --enable-coverage`
→ `moon coverage report -f cobertura -o .csiv/coverage.xml`（`-o` 不能省，否则 stdout 为空）。
变更集用 `git diff <上一提交>..HEAD` 固定，避免「已提交所以 diff 为空、cΔ 不可测」。
