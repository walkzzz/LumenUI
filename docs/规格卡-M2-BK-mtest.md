# 规格卡 M2-BK：接入 mtest 测试框架（native 薄壳 `cmd/mtest` + `mtest_suite` 34 用例 + 第 13 道门禁）

> 阶段：M2-BK ｜ 契约：**1.43.0 不变**（盒 40 字段 / `dispatchRules` 53 / 导出 13 / 语义 15 / 错误码 10 / 12 屏全部不变；
> 本段是测试层接入，不碰库、盒表、绘制与既有 393 个 `moon test` 用例）
> 目标一句话：把 `walkzzz/mtest@0.1.90` 接进 `walkzzz/lumen-moon`——模块内新增 native 薄壳 `cmd/mtest`（只转调 mtest CLI）、
> 黑盒注册包 `mtest_suite`（导出 `pub fn mtest_register`，34 个用例 / 7 个 suite / 12 个声明标签 / 1 个 lazy 夹具）
> 与 `mtest.toml`（strict config + strict markers + block policy），再由第 13 道门禁 `check_mtest.py`（M1–M8）钉住。

## §1 起点与查证

- 当前测试面只有 MoonBit 原生 `moon test`：根包 284 + `cmd/api` 109 = **393** 个 `test "..." {}` 块（check_tests / gate 已钉住总数），
  没有任何 `walkzzz/mtest` 依赖、没有 `mtest_register` 包、没有 `mtest.toml`、没有 mtest 门禁。
- `mtest` 0.1.90 的发现约定（查证 MTestFramework 源码 `cmd/cli/main.mbt`）：`mtest <paths...>` 扫描包内 `.mbt` 是否出现
  行首 `pub fn mtest_register`，生成 `mtest_runner_tmp` 包并按 `moon run` 调用它；依赖包里的可执行包不能直接 `moon run`
  （USAGE_GUIDE §66），必须在**本模块**放一个可执行薄壳 `cmd/mtest` 转调 `walkzzz/mtest/cmd/cli` 的 `run_cli`。
- `mtest` 0.1.90 的能力面（本段用到）：`TestRegistry`（`add_case` / `add_parametrized_cases` / `add_parametrized_lazy`）、
  `CaseMeta`（`with_suite` / `with_tags` / `with_description`）、`Fixture`/`FixtureRegistry`（`with_value` + `lazy_fixture`）、
  `mtest.toml`（`[run] strict_config/strict_markers/markers`、`[policy]` block 门禁）、CLI 子命令（`list` / `fixtures` / `markers` /
  `-k` / `-m` / `-q` / `--junit-xml`）。
- 约束：根包 `moon.pkg` 与 `cmd/api` 不出现在 mtest 依赖链里（不能把 `walkzzz/mtest` 拖进 js/wasm 构建）；
  现有 `moon test` 393 与 12 道门禁必须逐项不回归；零警告。

## §2 决断

**D1 依赖与边界：`walkzzz/mtest@0.1.90` 只进本模块 `moon.mod`，库/API 包零改动。**
- `probe/lumen-moon/moon.mod` 的 `import` 增加 `"walkzzz/mtest@0.1.90"`（传递依赖 hongweifei/lua、mizchi/webdriver 由 moon 解析）。
- 根包 `walkzzz/lumen-moon` 与 `cmd/api` 的 `moon.pkg` 不引入 mtest；契约版本仍 **1.43.0**、不新增导出/字段/规则、不改绘制/语义。
- 既有 393 个 `moon test` 用例保持原样（mtest 接入是并行层，不替代 `moon test`）。

**D2 本模块 native 薄壳：`probe/lumen-moon/cmd/mtest`。**
- `moon.pkg`：`import { "walkzzz/mtest/cmd/cli" @cli, "moonbitlang/core/env" @env }`，`pkgtype(kind: "executable")`，`supported_targets = "+native"`。
- `main.mbt`：`async fn main { @cli.run_cli(@env.args()[1:]) }`——只做转调，不含任何 Lumen/mtest 业务逻辑。
- 入口：`moon run cmd/mtest --target native -- <args>`（模块根 = `probe/lumen-moon`）。

**D3 黑盒注册包：`probe/lumen-moon/mtest_suite`（导出 `pub fn mtest_register`）。**
- 只依赖 `walkzzz/mtest`、`walkzzz/lumen-moon`（@lib 公开 API）与 `walkzzz/lumen-moon/cmd/api`（@api 的 13 个 JSON 导出）；
  不复制库内实现，不把 `supported_targets` 收窄（避免 mtest 生成 runner 时出现 wider-target 警告）。
- **34 个用例**，按 7 个 suite 分组：
  - `lumen.contract`（4）：`contract/version`（1.43.0）、`contract/corpus_12`（12 屏 + `lumen_corpus` 名称）、
    `contract/check_render_agree`（12 屏 check/render mounted/rejected 同源 + render 含 `pr` 字段）、`contract/semantics_shape`（15 字段、无 pressed/pr、focused 只看 focus）。
  - 默认 suite（6）：`contract/version_from_fixture[lumen_version]`（`lazy_fixture` + 值夹具）+ `state/parse_roundtrip[state=…]` 5 条
    （mtest `add_parametrized_cases` 组合参数化）。
  - `lumen.render`（12）：12 屏一屏一用例——`view_state` 首帧无 fo/hv/pr、`layout_json` 的 `"pr":false` 计数 = 盒数、
    末位 `"barH":0,"fo":false,"hv":false,"pr":false`、`lumen_render` 版本 1.43.0。
  - `lumen.state`（1）：`state/hover_press_first_wins`——hover/press 精确键名、逗号列表先到者赢、重复段先到者赢、
    未知段保留、`with_focus` 保持 hover → press → focus 规范顺序。
  - `lumen.pointer`（4）：`pointer/hover_projection`（hv 只标可悬停、几何不变、段保留）、`pointer/press_projection`（pr 只标可按下、几何不变、段保留）、
    `pointer/hover_press_parallel`（fo/hv/pr 同盒与分行、input/key 保留 press、key 规范顺序）、`pointer/pure_view_bits`（纯视图位、JSON 尾字段、pr:true 恰 1）。
  - `lumen.interaction`（4）：`interaction/dispatch_checkbox_toggle`（中心命中 Checkbox 翻转 checked）、`interaction/key_enter_activate`（Enter 按焦点激活）、
    `interaction/input_value`（value 段 + 盒 label 回显）、`interaction/semantics_focus_only`（语义 focused 只看 focus）。
  - `lumen.api`（3）：`api/json_exports_contract`（13 导出 JSON 冒烟）、`api/key_press_state_order`（JSON 层 hover→press→focus 与 fo/hv/pr 各 1）、
    `api/dispatch_press_projection`（press=cb 唯一 pr、state 保留、cb 盒）。
- 12 个标记：`contract/render/api/semantics/state/pointer/hover/press/interaction/dispatch/keyboard/input`；
  夹具 1 个：`lumen_version`（Session 作用域、值 provider = `@api.lumen_version()`，被 `lazy_fixture` 用例消费）。

**D4 配置：`probe/lumen-moon/mtest.toml`。**
- `[run]`：`verbose=false`、`tb="short"`、`reruns=0`、`workers=1`、`strict_config=true`、`strict_markers=true`、`markers=[12 个声明标签]`。
- `[policy]`：`stage="block"`、`min_pass_rate=1.0`、`max_failures=0`、`max_flaky=0`。
- 缓存/临时目录（`.mtest_cache/`、`mtest_runner_tmp/`）进 `.gitignore`，不提交。

**D5 第 13 道门禁：`tools/check_mtest.py`（M1–M8），`tools/gate.py` 12 → 13 道。**
- M1 原生 `moon check --target native` 零警告 + `cmd/mtest --version` == `mtest 0.1.90`。
- M2 `list` 正好 34 条（`render/` 12 条；20 个关键用例/参数化/夹具条目齐；无 Warning）。
- M3 `-q --junit-xml=…` → rc=0、`34 run, 0 failed`、`gate: ALLOW`、无 `[warning]`/`scope-error`/`plugin-error`。
- M4 JUnit XML：`tests=34 failures=0 errors=0 skipped=0`、34 个 testcase、7 个 suite（含 default/lumen.state）、关键 testcase 在。
- M5 `fixtures`：`fixtures: 1 defined, 1 used, 0 unused` + `unused: none`。
- M6 `markers`：12 个声明标签计数逐项相等（strict_markers 生效）。
- M7 `list -k pointer` 正好 4 条；`-q -m press` → `5 run, 0 failed` + `gate: ALLOW`。
- M8 `list --trace-config`：`config_keys=11`，`strict_config=true` / `strict_markers=true` / 12 个 markers / `policy.stage=block` / `min_pass_rate=1.0` / `max_failures=0` / `max_flaky=0` 逐项在（防 mtest.toml 静默解析失败）。
- 既有 12 道门禁不改顺序/判据；`gate.py` 末尾追加 `check_mtest`（第 13 道）。

**D6 零回归与口径。**
- `moon test` 仍 **393/393**（根 284 + cmd/api 109）；`check_tests` / `check_api` 351 / `check_paint` 158（红 0 skip 0）/ `check_skip` 6（基线 69）/
  `check_phase` 5 / `check_agent` 11 / `check_obscura` 12 全部不变；契约 1.43.0 不变。
- js release 构建不因 mtest 依赖受影响（`cmd/mtest` 是 `supported_targets="+native"`，`mtest_suite` 不被 js 产物引用）。
- `test` 套件不写盘、不联网；mtest 的 `.mtest_cache` 与临时 runner 由脚本/ignore 清理。

**D7 不做。**
- 不把 393 个既有 `moon test` 块迁成 mtest 注册（黑盒包是并行验收层；白盒测试留 `moon test`）。
- 不引入 Playwright / webdriver / Podman 用例（mtest 的 playwright 插件不启用）；不替换 gate 里任何既有像素/契约判据。
- 不修改 mtest 上游源码、不 vendoring MTestFramework、不提交 `.mtest_cache` / `mtest_runner_tmp`。
- 不升级契约版本（1.43.0 不变），不新增库导出/盒字段/规则条数/错误码/语料。

## §3 契约

| 项 | 前（M2-BJ） | 后（M2-BK） |
| :--- | :--- | :--- |
| `apiVersion` | 1.43.0 | **1.43.0 不变** |
| 导出 / 盒字段 / 语义 / 规则 / 错误码 / 12 屏 | 13 / 40 / 15 / 53 / 10 / 102 盒 | **全部不变** |
| 依赖 | moonbitlang/parser | **+ walkzzz/mtest@0.1.90**（只进 moon.mod） |
| 测试层 | `moon test` 393 | **393 不变 + mtest 34 用例（7 suite / 12 标签 / 1 夹具）** |
| 门禁 | 12 道 | **13 道**（+`check_mtest.py` M1–M8） |

## §4 预置判据

### 4.1 mtest_suite（34 用例）

| suite | 数 | 判什么 |
| :--- | :--- | :--- |
| `lumen.contract` | 4 | 1.43.0 / 12 屏语料 / check-render 同源 / 语义 15 字段（无 pressed、pr、focused 只看 focus） |
| default | 6 | `lumen_version` lazy fixture 1 条 + `state/parse_roundtrip` 参数化 5 条（`add_parametrized_cases`） |
| `lumen.render` | 12 | 每屏首帧无 fo/hv/pr、JSON 尾字段、pr:false 计数 = 盒数、api render 版本 |
| `lumen.state` | 1 | hover/press 解析口径 + unknown 保留 + `with_focus` 规范顺序 |
| `lumen.pointer` | 4 | hv/pr 投影（禁用/加载/无动作/Text/不存在/隐藏全不标）、并行、纯视图位、JSON 尾 |
| `lumen.interaction` | 4 | dispatch 翻转、key Enter、input value、语义 focused |
| `lumen.api` | 3 | 13 导出 JSON 冒烟、key 的 hover→press→focus、dispatch pr 投影 |

### 4.2 门禁与变异

| # | 判什么 | 防的假绿 |
| :--- | :--- | :--- |
| M1 | native 编译零警告 + `--version == mtest 0.1.90` | 薄壳没接上 / 版本漂 / 编译警告 |
| M2 | `list` 34 条（render 12，关键条目齐） | 包没被发现 / 用例丢失 / 参数化未展开 |
| M3 | `-q --junit-xml` → rc=0、`34 run, 0 failed`、`gate: ALLOW`、无 warning/scope/plugin | 用例失败 / 门禁 Block / 噪声警告 |
| M4 | JUnit XML 结构 tests=34 failures=0 errors=0 skipped=0、7 suite、关键 testcase | 报告写坏 / 用例名或 suite 漂 |
| M5 | `fixtures: 1 defined, 1 used, 0 unused` | 夹具没注册或没人消费（lazy fixture 失效） |
| M6 | 12 个标记计数逐项相等 | 标签漂 / strict_markers 失效 |
| M7 | `list -k pointer` = 4；`-q -m press` = 5 run 0 failed ALLOW | 过滤/标签选择没接上 |
| M8 | `list --trace-config`：config_keys=11 / strict_config / strict_markers / 12 markers / policy 8 项 | mtest.toml 静默解析失败 / 严格配置没生效 |
| BK-1 | suite hover 投影断言写错 | check_mtest M3 |
| BK-2 | cmd/mtest 薄壳不再转调 CLI | check_mtest M1 |
| BK-3 | lumen_version 夹具值改成 9.9.9 | check_mtest M3 |
| BK-4 | mtest.toml 声明标签 press 写成 pressed | check_mtest M3 |

## §5 顺序口径

1. `moon.mod` 加 `walkzzz/mtest@0.1.90` → 2. `cmd/mtest` 薄壳 → 3. `mtest_suite` 注册包（fixtures + 34 用例）→
4. `mtest.toml` → 5. `.gitignore` 忽略缓存/临时 runner → 6. `tools/check_mtest.py`（M1–M8）→ `tools/gate.py` 追加第 13 道 →
7. `moon test` 393 不回归 + js release 不回归 + 零警告 → 8. 变异 `mut_bk` 4/4 →
9. 文档/判据 E136/设计过程/度量/gen_agent → gate 13 道 → 验收图 `bar19_accept.png` → commit/push → csiv 复核。

## §6 实现清单

1. `probe/lumen-moon/moon.mod`：import `walkzzz/mtest@0.1.90`。
2. `probe/lumen-moon/cmd/mtest/{moon.pkg,main.mbt}`：native 薄壳，转调 `walkzzz/mtest/cmd/cli`。
3. `probe/lumen-moon/mtest_suite/{moon.pkg,suite.mbt}`：`pub fn mtest_register`；34 用例 / 7 suite / 12 标签 / `lumen_version` 夹具。
4. `probe/lumen-moon/mtest.toml`：`[run]` strict_config/strict_markers/markers + `[policy]` block。
5. `.gitignore`：`probe/lumen-moon/.mtest_cache/`、`probe/lumen-moon/mtest_runner_tmp/`。
6. `tools/check_mtest.py`（新，第 13 道，M1–M8）+ `tools/gate.py`（12 → 13 道，文档头同步）。
7. `.csiv/mut_bk.py` + `mut_bk_result.json`（4 刀，BK-1..4）。
8. 文档：本文 + `docs/准出判据.md` **E136** + `设计概要.md` §13BH + `probe/lumen-moon/README.md` M2-BK 段 +
   `.csiv/obs_bk.json` + `.csiv/layers.json` 注。
9. `.csiv/bar19_accept.html` + `assets/render/bar19_accept.png`（`_shot_bk.py`）；`_finish_bk.py` + `run_m2bk_finish.bat`。

## §7 本轮不做

- 不迁移 393 个 `moon test` 块到 mtest；不启用 Playwright/webdriver/Podman mtest 插件；不改 mtest 上游。
- 不新增/修改库 API、盒字段、规则、错误码、语料、渲染像素；契约保持 1.43.0。
- 不把 `.mtest_cache`、`mtest_runner_tmp`、mtest 依赖 vendoring 进仓库。
- 不改既有 12 道门禁的判据与顺序（只在末尾追加第 13 道）。

## §8 撞红与回填

**实测环境**：moon 工具链 + Windows native；`walkzzz/mtest@0.1.90` 已缓存；无新镜像/浏览器需求。

### 8.1 起点

`mtest_suite` / `cmd/mtest` / `mtest.toml` / `check_mtest` 尚不存在时：根包无 `mtest_register`、`moon run cmd/mtest` 找不到包、gate 只有 12 道。

### 8.2 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | `mtest.toml` 首版把 `markers` 写成多行数组；mtest 0.1.90 的 TOML 解析是行式子集，解析失败后**静默回退空配置**（`config_keys=0`，`strict_markers` 没生效） | `list --trace-config` 显示 `config_keys=0`；`check_mtest` 首版 M1–M7 仍全绿（假绿） | 把 `markers` 改单行数组（`config_keys=11`）；`check_mtest` 增补 **M8**（`--trace-config` 逐项断言 strict_config/strict_markers/markers/policy）；M1–M8 全 PASS；台账未新增（自检期发现，未进正式 gate） |
| B2 | `mut_bk` 的 BK-4 首版在 `mtest.toml` 数组元素后加行内注释（并曾用多行数组），触发同一 TOML 解析失败 → 静默空配置 → 变异逃逸 | `mut_bk` 首轮 3/4（BK-4 MISSED/BAD-MUT） | BK-4 改为合法单行元素替换 `"press"` → `"pressed"`（无注释、不改行数）；重跑 `mut_bk` **4/4 CAUGHT**；产品代码零改动；台账未新增（自检期发现） |

## §9 收口读数（以 `.csiv/_finish_bk.log` / `metrics.json` 为准）

| 项 | 前（M2-BJ） | 后（M2-BK） |
| :--- | :--- | :--- |
| 契约 | 1.43.0（盒 40 / 规则 53） | **1.43.0 不变**（库/盒表/绘制/语义/错误码/12 屏零改动） |
| `moon test` / `cmd/api` | 393 / 109 | **393 / 109 不变**（根 284 + cmd/api 109；既有白盒测试原样） |
| mtest | — | **34 用例 / 7 suite / 12 标签 / 1 lazy 夹具**；`34 run, 0 failed`、`gate: ALLOW`；JUnit `tests=34 failures=0 errors=0 skipped=0`；`fixtures: 1 defined, 1 used, 0 unused` |
| 门禁 | 12 道 | **13 道**（+`check_mtest` M1–M8 全 PASS）；`check_api` 351 / `check_paint` 158（红 0 skip 0）/ `check_skip` 6（基线 69） |
| 变异 | `mut_bj` 4/4 | **`mut_bk` 4/4 CAUGHT**（BK-1..4；restore_ok=true） |
| 台账 / 设计过程 | 193 全闭 / 99 | **193 全闭 / 102**（本轮 3 条） |
| kb | 644 | **654**（`gen_agent.py --rebuild`：rules 15 / kb 654 / 字段 40 / 导出 13 / 错误码 10） |
| 验收图 | `bar18_accept.png` | **`assets/render/bar19_accept.png`**（`.csiv/bar19_accept.html`） |
| 度量 / csiv | H=0.3814 healthy | **H=0.3817 healthy**（p=1、c=1、d=3.71、e=0、tau=0.5622；csiv-runtime `release-readiness` PASS） |
