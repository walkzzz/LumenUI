# 规格卡 M2-AE：`skip` 协议——把「不可测」与「失败」分开（D89 收口）

- 阶段：M2-AE
- 上游：M2-AD（canvas 侧像素判据链）收口时记下的 D89
- 契约：**不动库、不升版**（`API_VERSION` 仍 `1.31.0`，盒字段 31，`dispatchRules` 49，无新错误码）
- 变的是：`check_paint` 的输出协议、`gate` 的判读、`mut_mad` 的判定，以及 `canvas_px` 的一个注入点

---

## §1 起点审计

### 1.1 现状：三类消费者都只认「红 / 绿」二元

M2-AD 之后，`check_paint` 有 89 条判据，其中 P84–P89 依赖外部浏览器。`canvas_px.collect()`
在拿不到观测时统一返回 `ok=false`，而三类消费者都把它当「红」：

| 消费者 | 读什么 | 现在的行为 | 问题 |
| :--- | :--- | :--- | :--- |
| `check_paint` | `p84..p89 = False` | 打 `[FAIL]`，`红 6`，退 3 | 与「像素真错」在输出里**字形相同** |
| `gate.py` | 只看 `rc` | `[FAIL] check_paint rc=3` | 分不清「该修产品」还是「该装环境」 |
| `mut_mad.py` | `[FAIL]` 行数 | 有 `[FAIL]` → CAUGHT | 见 1.2 |

### 1.2 后果：变异检验会自欺

`mut_mad.py` 的判定是「有 `[FAIL]` 即 CAUGHT，无 `[FAIL]` 即 SURVIVED」。
若某次运行环境里 chrome 不可用，则**每一次变异都跑在 `ok=false` 上**，
14 条变异会输出 14 个 CAUGHT —— 而这 14 个 CAUGHT 与「变异真的被抓住」**完全无法区分**。

这是 M2-V 那条教训（「红是因为产物没同步」）的同类：**红的成因不可辨时，红就不可信**。
当时那次的处置是当场重跑并写进复盘；这次要把它做成协议。

### 1.3 影响面

- `tools/canvas_px.py`：需要一条「强制不可测」的路（既是测试手段，也是真实需求——
  CI 上 chrome 装在别处时要能指路）。
- `tools/check_paint.py`：需要三态与 `skip` 计数。
- `tools/gate.py`：需要把 `skip` 与「红」分开报。
- `.csiv/mut_mad.py`（及其后继）：需要第四种判定 `UNCLEAR`。

**不受影响**：`moon test`、`check_api`、`check_tests`、`check_pages`、`check_ledger`、
`build_viewer` —— 这几道没有外部观测依赖。

---

## §2 决断

### 2.1 三态，不是两态

每条判据的结论只有三种：**PASS / FAIL / SKIP**。

- `FAIL` = 观测到了，而且不对 → 该修产品；
- `SKIP` = 没能观测（工具缺失、页面没跑完、缺屏）→ 该修环境或该记「不可测」；
- 不存在第四种。尤其**不存在「跳过 = 通过」**。

### 2.2 `SKIP` 不退出 0

`check_paint` 在有 `SKIP` 时仍退 3。理由：不可测的判据**没有被验证过**，
把它当通过等于把「没测」写成「测了没问题」——这正是 D89 要防的东西。

但它**不计入红**：`红 k` 只数 `FAIL`。`skip s` 单独一列。这样「6 条红」与
「6 条不可测」在输出里是两行不同的字，人一眼分得开，脚本也分得开。

### 2.3 输出协议**向后兼容**

`TOTAL` 行现在是：

```
TOTAL 89 项，红 0；dan_off 底色=... pri_off 底色=...
```

改成：

```
TOTAL 89 项，红 0，skip 0；dan_off 底色=... pri_off 底色=...
```

- 前缀 `TOTAL <n> 项，红 <k>` 原样不动 —— 12 个历史段的复盘、`mut_mac.py` 的记录、
  `gate` 的 tail 打印都靠这半句；
- `skip` 是**追加字段**，老解析器（只认 `红 k`）读到的语义不变；
- 顺序固定为 `红` 在前 `skip` 在后，避免「先出现哪个就先匹配」的解析歧义。

判据行的字面也分开：不可测打 `[SKIP] <name>（原因）`，不打 `[FAIL]`。
于是「`[FAIL]` 行数 = 红数」这条老关系仍然成立——`mut_mad.py` 的历史逻辑不会静默错位。

### 2.4 浏览器路径可注入

`canvas_px._chrome()` 增加环境变量 `LUMEN_CHROME`：

| 值 | 行为 |
| :--- | :--- |
| 不设 / 空 | 按内置候选列表找（现状） |
| `none` / `off` / `0` | **强制判为不可测**（测试用，也用于「这台机器就是没有」的显式声明） |
| 其它非空 | 当作 chrome 可执行文件路径，存在则用，不存在则报 `chrome-missing` 并带出该路径 |

理由有两层：① 没有这条注入，「不可测」这个分支**永远无法被测试**，
它就只是一段没跑过的代码；② CI 上 chrome 常不在 `Program Files`，硬编码候选是脆的。

### 2.5 `mut_mad` 的判定升级为四态

| 判定 | 条件 | 含义 |
| :--- | :--- | :--- |
| `CAUGHT` | `skip == 0` 且 有 `[FAIL]` | 变异被抓住 |
| `SURVIVED` | `skip == 0` 且 无 `[FAIL]` | 判据不够 |
| `UNCLEAR` | `skip > 0` | 这次跑没测全，结论不可用 |
| `BUILD-ERR` | 没有 `TOTAL` 行 | 变异写坏了 |

`UNCLEAR` 与 `SURVIVED` 必须分开：前者说「不知道」，后者说「知道了、是绿的」。
把「不知道」算成 SURVIVED 会让人去补判据（错方向）；算成 CAUGHT 会让人以为抓到了（更糟）。

---

## §3 契约

| 项 | 值 | 变了吗 |
| :--- | :--- | :--- |
| `API_VERSION` | `1.31.0` | 没变 |
| 盒字段 | 31 | 没变 |
| `dispatchRules` | 49 | 没变 |
| 错误码家族 | `E0/E1a/E1b/E1c/E1d/E2/E3/E-SELGROUP` | 没变 |
| `check_api` | 248 项 / 36 段 | 不应变 |
| `check_paint` 项数 | 89 | 不变（本段只改输出协议，不加判据） |

---

## §4 预置判据（S1–S5，挂在**新的第 9 道** `tools/check_skip.py`）

本段不加 `P` 编号（`P` 是绘制判据）；协议自检用 `S` 编号。

| 编号 | 判什么 | 起点预期 |
| :--- | :--- | :--- |
| S1 | `LUMEN_CHROME=none` 跑 `check_paint`：rc=3、有 `skip 6`、`[SKIP]` 恰好 6 行、**没有** `[FAIL]` | 红（现在既没有 `LUMEN_CHROME`，也没有 `skip`） |
| S2 | 默认环境跑 `check_paint`：rc=0、`红 0`、`skip 0` | 红（没有 `skip` 字段） |
| S3 | 把 `skip 6` 的尾行喂给 `gate` 的判读函数 → 报「不可测 6 项」而不是「红」 | 红（gate 没有这个函数） |
| S4 | 把 `skip 6` 的输出喂给 `mut_mad` 的判定函数 → `UNCLEAR`（不是 CAUGHT / SURVIVED） | 红（没有这个函数） |
| S5 | 老格式尾行（无 `skip` 字段）→ 解析为 `skip=0`，不抛错 | 红（同上） |

S3/S4/S5 是**纯函数级**（喂字符串），不启 chrome，跑一次约 1 秒；
S1/S2 各跑一次 `check_paint`（S1 因强制不可测，约 10 秒；S2 含 chrome，约 80 秒）。

**起点全红**：`tools/check_skip.py` 尚未存在，`gate` 第 9 道尚未挂。

---

## §5 顺序口径

1. 写 `tools/check_skip.py`（S1–S5）→ 跑 → 红（工具与协议都不存在）；
2. `canvas_px` 加 `LUMEN_CHROME` 注入 → S1 的「不可测」分支第一次可跑；
3. `check_paint` 加三态与 `skip` 计数 → S1/S2 转绿；
4. `gate` 抽出 `parse_total()` 并在 `main` 里区分「红」与「不可测」→ S3 转绿；
5. `mut_mad`（及本段新建的 `mut_mae.py`）抽出 `verdict_of()` → S4/S5 转绿；
6. 变异检验（打协议自身）；
7. 门禁 9 道、度量、台账、复盘、文档。

---

## §6 实现清单

1. `tools/canvas_px.py`：`_chrome()` 读 `LUMEN_CHROME`（`none`/`off`/`0` → 强制不可测；
   其它非空 → 当作路径）；`why` 里带出实际查找过的路径。
2. `tools/check_paint.py`：`SKIPS = {}`（name → 原因）；判据可注册为 `skip(name, why)`；
   `bad` 只数非 skip 的 FAIL；打 `[SKIP]`；`TOTAL` 行追加 `，skip s`；
   rc 语义 = 有 FAIL → 3，否则有 SKIP → 3，否则 0。
3. `tools/check_skip.py`（新）：S1–S5。
4. `tools/gate.py`：`parse_total(line) -> (n, red, skip)`；第 9 道 `check_skip`；
   末行 `TOTAL 9 道，红 k，不可测 s`（无 skip 时保持 `（全绿）` 措辞）。
5. `.csiv/mut_mae.py`（新）：4–6 条变异打协议本身（`verdict_of` 抽自 mut_mad）。
6. `.csiv/obs_mae.json` + 度量。
7. `docs/准出判据.md` **E104**：观测失败必须与判据失败在协议上分开。
8. `probe/lumen-moon/README.md` `### M2-AE`；`设计概要.md` §13AB；规格卡 §8/§9 回填。
9. 验收图 `assets/render/skipproto_accept.png`（三格：失败 / 不可测 / 全绿 的实际终端输出）。

---

## §7 本轮不做

- **不动 `check_api` / `check_tests` / `check_pages` 的输出协议**：它们没有外部观测依赖，
  现在也没有「不可测」分支，改了只是空转。
- **不改 12 个历史段的复盘与变异记录**：协议向后兼容，旧字面仍成立（§2.3）。
- **不把 `skip` 铺到 Pillow 侧判据**：Pillow 侧若缺字体，现在的行为是画错而不是测不到，
  那是另一个问题（且没有样本），不为没有样本的分支造语义。
- **不给 `check_paint` 加 `--strict-skip` 之类的开关**：`SKIP` 一律退 3，不留松弛口。
- **不把 `SKIP` 写进台账**：它是「这一次观测的状态」，不是「产品缺陷」；
  真要记的是「为什么这台机器测不了」，那属于环境问题，写进复盘即可。

---

## §8 撞红与回填

（收口后回填）

### 8.1 先红形态

第一次跑 `python tools\check_skip.py`（S1–S5 已写完、实现全未做）——**崩栈**，退 1：

```
AttributeError: module '_gate_probe' has no attribute 'parse_total'
```

崩栈是红，但不是**可读的**红：五条判据只跑到第 2 条就停，S4/S5 连名字都没打出来。
于是把 S3/S5 段包进 try（失败时 `d3 = d5 = "缺 parse_total / status_of：…"`），
再跑，得到干净的先红 **4 红 1 绿**：

```
[FAIL] S1 强制不可测：rc=0、[SKIP]=0、[FAIL]=0、skip=缺
[PASS] S2 采集可用：ok=True、屏 9/9
[FAIL] 缺 parse_total / status_of：AttributeError("module '_gate_probe' has no attribute 'parse_total'")
[FAIL] 缺 parse_total / status_of：AttributeError("module '_gate_probe' has no attribute 'parse_total'")
[FAIL] S4 mut 判定：抛错 AttributeError("module '_mut_probe' has no attribute 'verdict_of'")
TOTAL 5 项，红 4，skip 0
```

两处值得记：

- **S1 的 `rc=0` 是「还没接上」的样子**：`check_paint` 那时还不认 `LUMEN_CHROME`，
  所以「强制不可测」等于什么都没发生，89 项照常全绿。
- **S2 一开始就绿是对的**：它是守卫（防「为了让 S1 过而把采集弄坏」），不是目标行为。
  先红时有一条绿，说明判据不是「一串同义反复」——这条在 M2-AD 的 P88 上也被证实过。

红线是「红因落在设计要的那一点上」：S1 红在 `rc=0/[SKIP]=0/skip=缺`，S3/S4/S5 红在
**函数不存在**，而不是红在「断言写错了」。三处都点名了缺什么。

## 8.2 判据自身的修正

实现过程中改了三处**判据/文案**本身（不是实现）：

1. **判据名去掉 `or cpx_why`**。M2-AD 用 `{[…] or cpx_why}` 把采集失败原因塞进判据名，
   三态一上来就变成「原因打印两遍、且把 `< 20` 从中间切开」。改为读数取不到留空 `[]`、
   原因只在 `[SKIP]` 后缀出现一次。记成 **D91**（nit）并当场关闭。
2. **S3 与 S5 拆成两条独立判据**。初版把 `parse_total` 的三条样本放在同一个 try 里，
   而 S5（老格式 → skip=0）是**向后兼容**这件事的唯一直接证据，混在 S3 里会一红两红、
   分不清是「切错」还是「不兼容」。
3. **`gate.status_of` 只看 `TOTAL` 行**，不看 `[SKIP]` 行数。理由：`TOTAL` 是协议里
   声明的事实，`[SKIP]` 行是实现细节；让 gate 依赖行数会把「输出格式」变成第二份契约。

## 8.3 变异

`.csiv/mut_mae.py`，六条全打在本段新写的代码上，**6/6 CAUGHT**，红因逐条对上：

| 变异 | 改什么 | 实测红因 |
| :--- | :--- | :--- |
| MAE-1 | `_chrome()` 的 `env = …` 改成 `env = ""`（注入被绕过） | S1 `rc=0、[SKIP]=0、[FAIL]=0、skip=0` |
| MAE-2 | `[SKIP]` 行改打成 `[FAIL]`（三态塌成两态） | S1 `rc=3、[SKIP]=0、[FAIL]=6、skip=6` |
| MAE-3 | 收尾 `return 0 if not bad`（skip 退 0） | S1 `rc=0、[SKIP]=6、[FAIL]=0、skip=6` |
| MAE-4 | `TOTAL` 不输出 `，skip s` | S1 `skip=缺` |
| MAE-5 | `gate.status_of` 的 skip 分支改成 `if False` | S3 状态 `fail/fail/ok` |
| MAE-6 | `verdict_of` 的 UNCLEAR 分支改成 `if False` | S4 `SURVIVED/CAUGHT/SURVIVED/BUILD-ERR` |

MAE-1 的第一版设计是「把 `("none","off","0")` 判断改成 `if False and …`」——**被否**：
`none` 会落到「其它非空值当路径」分支，`os.path.exists("none")` 为假，照样返回 `None`，
不可测仍然成立、S1 仍然绿，这一条会 SURVIVED。改成直接抹掉环境变量读取才真正打断注入。
**变异写法本身也要过一遍「它到底改了什么」** —— 这是 M2-AC 那条「无效变异」教训的第二次应用。

另有一条不做的：`check_paint` 的 89 项里那 6 条已由 `mut_mad` 的 MAC-13/14 打过观测面，
本段不重复打。

## 8.4 §6 计划 vs 实际

§6 的 9 项，**9 项全落地，另有 2 项计划外**：

| # | 计划 | 状态 | 落点 |
| ---: | :--- | :--- | :--- |
| 1 | `check_paint` 三态（`[SKIP]` + `TOTAL … skip s` + 有 skip 退 3） | ✅ | `tools/check_paint.py` 收尾段 |
| 2 | `canvas_px._chrome()` 支持 `LUMEN_CHROME` | ✅ | `none/off/0` 强制不可测；其它非空当路径；`why` 带出取值 |
| 3 | `gate.parse_total` / `status_of` | ✅ | 老格式 → skip=0（S5 钉住） |
| 4 | gate 第 9 道 `check_skip` | ✅ | `TOTAL 9 道，红 0，skip 0（全绿）` |
| 5 | `mut_mad.verdict_of` 四态 | ✅ | `UNCLEAR` 在 `skip>0` 时优先于 CAUGHT/SURVIVED |
| 6 | `.csiv/mut_mae.py` 4–6 条协议变异 | ✅ | 6 条，6/6 CAUGHT |
| 7 | E104 | ✅ | `docs/准出判据.md`（四条子规则 + 违反清单 + 实测证据） |
| 8 | README `### M2-AE`、设计概要 §13AB、本卡 §8/§9 | ✅ | 2018→2091 行；3366→3518 行 |
| 9 | 验收图 `assets/render/skipproto_accept.png` | ✅ | 三格（见 §8.7） |
| +1 | **计划外**：`mut_mad` 的 `== k/n CAUGHT ==` 追加 `，u UNCLEAR`，结果 JSON 增 `unclear` 字段 | ✅ | 否则 UNCLEAR 判出来在汇总行看不见 |
| +2 | **计划外**：D91（判据名内嵌原因）记账并关闭 | ✅ | `.csiv/iss_mae_1.md` |

## 8.5 门禁与度量

| 命令 | 结果 |
| :--- | :--- |
| `python tools\gate.py` | **TOTAL 9 道，红 0，skip 0（全绿）** |
| `python tools\check_skip.py` | TOTAL 5 项，红 0，skip 0 |
| `python tools\check_paint.py` | TOTAL **89 项**，红 0，skip 0（项数未变） |
| `LUMEN_CHROME=none python tools\check_paint.py` | TOTAL 89 项，红 0，**skip 6**，rc=3 |
| `python tools\check_tests.py` | 301 个用例（0 新增） |
| `node tools\check_api.mjs` | 248 项 / 36 段，未变 |
| `python tools\check_ledger.py` | RESULT OK，126 条 / 116 闭 |
| `.csiv/mut_mae.py` | **6/6 CAUGHT** |
| `度量.py` | `H=0.3488 healthy`、`e=0.0093`（1/107 = 84.9%）、`loopValue 0.7845` |

覆盖率：不适用（MoonBit 侧 0 行变更，`API_VERSION` 未动）。

## 8.6 台账动作

- **关闭 D89**：`关闭问题.py --match '无法区分' --resolution "已修：三态 + LUMEN_CHROME 注入 +
  第 9 道 check_skip（S1 用例钉住）+ verdict_of 四态 + mut_mae 6/6 + E104"`。
- **新增并关闭 D91**（nit）：判据名内嵌原因 → 三态下重复打印。`CSIV_FOUND_AT=pre-release`
  写入，`found_phase` 正确。
- 台账 **126 条 / 116 闭 / 10 开**；发现阶段可判覆盖率 107/126 = 84.9%。
- `repair_ledger.py --rebuild` + `check_ledger.py` 复查（`关闭问题.py` 不写 `closed_at`，
  这是共享技能本体的既有缺口，本段按既有绕过路径处理，未改技能）。

## 8.7 收口读数

- 契约：API **1.31.0** / 盒字段 **31** / 规则 **49** / 错误码 8 个 —— **全都没动**（不升版）。
- `check_paint` **89 项**（项数不变，只改输出协议）；`gate` **9 道**；`check_skip` **5 项**。
- 变异：`mut_mae` **6/6**；`mut_mad` 未重跑（协议向后兼容，14 条历史记录仍有效，由 S5 保证）。
- 度量：`H=0.3488`、`e=0.0093`、`τ=0.5622`（承继）、`loopValue 0.7845`。
- 验收图 `assets/render/skipproto_accept.png`：三格 —— ①正常（89 项全 PASS，尾行 skip 0）
  ②`LUMEN_CHROME=none`（6 条 `[SKIP]` + 尾行 skip 6 + rc=3）③`check_skip` 五项全 PASS
  与 gate 九道全绿。

## §9 本段三件事

1. **「看不见」和「看错了」必须有不同的名字**。这一段没有一行代码改变渲染结果，
   改的全是我们**怎么说**：`SKIP` 既不算通过也不算失败，但它一定让整条命令退非 0。
   三条不许（skip 算通过 / skip 算红 / 两者挤进一个桶）各自对应一种具体的失真——
   洗绿、淹没、曲线同时失真。

2. **冷分支不写用例，就等于没写**。「不可测」那条路在正常机器上永远走不到，
   而它恰好是唯一能防住「工具坏了却显示全绿」的东西。所以本段最要紧的一行不是三态输出，
   是 `LUMEN_CHROME=none` 这个注入开关：**它把一段死代码变成了常年被跑的门禁**。
   六个变异全打在协议上、6/6 CAUGHT，证明的是「这条冷分支真的被钉住了」。

3. **改输出协议要先读一遍老消费者**。`mut_mad` 只数 `[FAIL]` 行、`gate` 只看 rc——
   这两条都不是坏设计，它们是在「只有两态」的前提下正确的。三态之所以能加进去而不推翻它们，
   靠的是 `[FAIL]` 行数 = 红数这个关系**继续成立**，以及尾行只追加不改位。
   协议升级的代价不在写的一方，在读的一方。
