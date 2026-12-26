# 规格卡 M2-V：语义色板完整性与「未知名不再静默」（API 1.24.0）

> 状态：规格已定，实现与回填见 §6。
> 方法论：CSIV `controlled-sdd-tdd-cybernetics-engineering`。

## §1 目标与非目标

**目标**：修一条**我们自己造的**「闸门认、链路不认」。

- `named_ink` 的色表从 2 个名字补到一套完整色板（12 个），且**校验也用这一份**；
- `Named("不存在的名字")` 由 `check_file` **拒**（带诊断），不再静默等价于「没写」。

**非目标**：

- 不做主题注入 / 换肤（色板仍是常量，不是运行时可换的 theme 对象）；
- 不做 `Divider.color` / `Icon.color` 两个字段的落地（它们共用这套色板，留给下一段）；
- 不改 `Rgb`/`Rgba` 的解析（`rgb_ink` 一行不动）。

## §2 起点事实（实测）

1. **M2-S 为了提覆盖率删掉了色表里的四条映射**（`primary`/`on_surface`/`outline`/`surface`），
   理由写在代码注释里：「永不执行的分支就是永远没被检验的代码」。
2. 在 **API 1.23.0** 上重跑全量审计（`.csiv/exp_m2r_audit.mjs`），`Text.color` **仍判 BLIND**：

   | 变体 | 盒里 `ink` |
   | --- | --- |
   | `Named("primary")` | `""` |
   | `Named("danger")` | `""` |
   | 不写 | `""` |

   三者逐字节相同。**`Text.color` 是 M2-S 已经做过的字段**（1.21.0，18 条用例），它不该是 BLIND。
3. 现状 `named_ink` 只认 `on_surface_variant` 与 `error` 两个名字，其余一律 `""`。
   `Named("primary")` 通过闸门、进 `node.fields`、不生效、**不报错**。

## §3 口径（拍板）

### 3.1 色表是单一来源，**校验也用这一份**

```
palette() -> Array[(String, String)]   // 12 条，唯一来源
named_ink(name)   = palette() 里找，找不到 ""
is_named_color(n) = palette() 里找，找到 true
```

`check_file` 校验 `KColor` 时调 `is_named_color`。
**这是 E87 的升级**：E87 只要求「色值只有一份」，本段要求「**能通过闸门的名字**与
**真能解析的名字**也必须是同一份」——否则两者会漂移，而漂移的方向永远是「闸门更松」，
于是又回到「写错了没反馈」。

### 3.2 色板与绘制层常量对齐

| 语义名 | 值 | 对齐的绘制常量 |
| --- | --- | --- |
| `primary` | `#2563eb` | canvas `PRIMARY` |
| `on_primary` | `#ffffff` | `WHITE` |
| `secondary` | `#4f46e5` | `SEL` |
| `surface` | `#ffffff` | `WHITE` |
| `on_surface` | `#111827` | `INK` |
| `surface_variant` | `#eef2ff` | `SECOND_BG` |
| `on_surface_variant` | `#6b7280` | `MUTED_INK` |
| `outline` | `#cbd5e1` | `LINE` |
| `error` | `#dc2626` | `DANGER` |
| `on_error` | `#ffffff` | `WHITE` |
| `danger` | `#dc2626` | `DANGER`（与 `error` 同值，名字是两种叫法） |
| `warning` | `#f59e0b` | `TONE.warning` |

**`error` 与 `danger` 同值但两个名字都收**：语料用 `error`、判据与稿子用 `danger`，
两个都在用；同值不影响判据（审计用 `primary` vs `danger` 比，值不同）。

### 3.3 未知名：从「静默」改为「拒绝」

| | 改前 | 改后 |
| --- | --- | --- |
| `Named("primary")` | 通过，不生效，不报错 | 通过，`ink=#2563eb` |
| `Named("nope")` | 通过，不生效，不报错 | **拒绝**，诊断「语义色 `nope` 不在色板内」 |
| `Named`（无引号） | 通过，不生效 | **拒绝**，诊断「`Named(...)` 缺名字」 |

这直接把 A73（`Named("nope")` 回落空串）从「声明级断言」改成「闸门拒绝」。
**A73 的行为是被改变的量**，必须在 §6 里写明：不是判据松紧的问题，是**语义升级**——
静默回落等于把「支持这个颜色」的承诺撤得毫无痕迹。

`ink_of_raw` 对未知名的**函数级**回落仍是 `""`（不猜、不编色），这条不变：
函数级是「拿到一个字符串怎么解析」，声明级是「这个声明合不合法」，两层职责不同。

### 3.4 版本

`apiVersion` 1.23.0 → **1.24.0**；盒**仍 27 字段**（不改形状）；`dispatchRules` **38 条不变**，
但 `renderShape` 的 `note` 或规则 38 后面追加第 **39** 条讲色板与拒绝。

## §4 判据（准出）

| 编号 | 断言 | 属于 |
| --- | --- | --- |
| A106 | `Named("primary")` 的 `ink == "#2563eb"`（真断言红：起点是 `""`） | 色板生效 |
| A107 | 12 个名字**全部**解析出非空 `#rrggbb` | 色板完整 |
| A108 | `Named("nope")` 被 `check_file` 拒，诊断含「色板」 | 未知名可观 |
| A109 | `Named`（无引号）被 `check_file` 拒 | 畸形可观 |
| A110 | 盒里只出现 `#rrggbb`，不出现声明名（E87 不变） | 单一来源 |
| A111 | `ink_of_raw("nope") == ""`（函数级仍不猜） | 回落不变 |
| A112 | 语料 6 处 `Named(...)` 全部仍通过（不许误伤） | 反向 |

门禁（`check_api` 第 30 段 30a–30h）：

| 编号 | 断言 |
| --- | --- |
| 30a | `palette()` 12 条、名字唯一、值全是 `#rrggbb` |
| 30b | 12 个名字逐个进盒（`Text.color`），值等于色板 |
| 30c | 未知名被拒（`rejected>=1`），诊断文本含名字与「色板」 |
| 30d | `Named` 无引号被拒 |
| 30e | 语料 6 处 `Named` 全通过、`ink` 非空（不误伤） |
| 30f | 盒里不出现色板名（E87） |
| 30g | 色板与绘制层常量一致（逐条比对 primary/secondary/error/on_surface_variant/outline/surface_variant） |
| 30h | 契约同步：版本 `>= 1.24.0`、第 39 条规则讲色板与拒绝（**不钉精确条数**，E91） |

## §5 变异（实现后）

| 编号 | 变异 | 靶门 |
| --- | --- | --- |
| MUT-1 | `named_ink` 退回只认 2 个名字 | 30b |
| MUT-2 | `primary` 的值写成 `#0000ff`（与绘制层常量不一致） | 30g |
| MUT-3 | `is_named_color` 恒 true（未知名不拒） | 30c |
| MUT-4 | `check_file` 的 KColor 不调 `is_named_color`（退回静默） | 30c |
| MUT-5 | `palette()` 里 `danger` 掉成 `#000000` | 30a/30g |
| MUT-6 | `Named` 缺名字时不当错（`None => None`） | 30d |
| MUT-7 | `is_named_color` 恒 false（连合法名字也拒） | 30e（语料被误伤） |
| MUT-8 | `named_ink` 遍历时不比较名字（拿第一条） | 30b |

**预判**：MUT-8 有 E90 风险——若第一条恰好是 `primary`，则 `Named("primary")` 仍对，
只有别的名字会错；30b 逐个查 12 个名字，能抓。

## §6 回填（实现与实测）

### 6.1 规格与实际的差异（先写差异，再写结果）

§4/§5 是动工前的预判，保留了没改；下面是落地时的偏离，逐条说明为什么。

| 项 | 规格（§4/§5） | 实际 | 为什么 |
| --- | --- | --- | --- |
| 用例数 | A106–A112 七条 | **A106–A113 八条** | 首轮覆盖率报 `check.mbt:194` 未覆盖（`Named()` 空名的诊断），原因是空名只在 `check_api` 的 30e 里测过、覆盖率只统计 `moon test` → 按 E92 **补用例 A113**，不是删那行诊断 |
| 门禁段 | 30a–30h 八条 | **30a–30i 九条** | 加了 30i「同源性」：从契约第 39 条**抠出名字串**做正反两向抽样（12 名全可解析 + 4 个近似错名全被拒）。这是把「校验与解析同源」变成机器判据，而不是靠人看两份表 |
| 30c/30d 的编号 | 30c 未知名被拒、30d 无引号被拒 | 30d 未知名、30e 坏写法 | 30c 先被「别名同义」（danger≡error、on_primary≡surface≡on_error）占用了——别名写歪不会有人发现，直到某天把 danger 用在按钮上、按钮变绿，值得单独一条 |
| 错误码 | 规格写 `E1a` | 实测 **`E1b`** | `KColor` 分支的 msg 走 `spec` 校验包装成 E1b。按「断言错误码前先实跑」纪律改成 E1b（改前没跑过就写 E1a，这正是要防的） |
| 变异数 | MUT-1–8 八条 | **MUT-1–11 十一条** | 补了三条真会发生的走形：`primary` 近色漂移 `#2563ee`（肉眼几乎看不出、常量对不上）、`on_primary` 用 `#fefefe`（别名漂移）、`is_named_color` 恒 false（**过严**，连语料一起拒——只防「放水」不防「过严」，等于只测了一半） |
| MUT-8 的 E90 预判 | 「若第一条恰好是 primary 则 MUT-8 会漏」 | 预判**不成立**，MUT-7（比 `pair.1` 不比 `pair.0`）首跑就 CAUGHT | 12 个名字逐个查，不论第一条是谁，只要比错列就有一个名字解析不出 → 30a 直接红。预判偏保守，没坏处 |

### 6.2 结果（附实测）

**用例**：`moon test` **231/231**（wasm-gc 与 js 双后端），`cmd/api` **72/72**。

**门禁**：`check_api` **180 项 / 30 段** RESULT OK（原 170 项 / 29 段 + 第 30 段 9 条 + 27d 未增减）；
`check_paint` 47 项不动；`check_pages` pages=3 errors=0；`gate.py` 8 道全绿。

**盒表**：`layout_*.json` **逐字节不变**——纯语义加严，不适用 E86 的「重打基线并逐屏解释」。
这也是本段一个可用的自检：色板扩展不许改变任何几何，变了就说明有别的耦合。

**色值与绘制层对齐**（起点实测，12/12 两侧都命中既有常量，没有新造色）：

    primary #2563eb | canvas Y | pillow Y
    on_primary #ffffff | Y | Y
    secondary #4f46e5 | Y | Y
    surface #ffffff | Y | Y
    on_surface #111827 | Y | Y
    surface_variant #eef2ff | Y | Y
    on_surface_variant #6b7280 | Y | Y
    outline #cbd5e1 | Y | Y
    error #dc2626 | Y | Y
    on_error #ffffff | Y | Y
    danger #dc2626 | Y | Y      ← 与 error 同值、两个名字都收（语料用 error、判据用 danger）
    warning #f59e0b | Y | Y

**语料**：11 屏、`Named(` 出现 **6 处**（`on_surface_variant` ×5 + `error` ×1）、拒绝 **0**、
有 `ink` 的盒 **7**。语料实际用到的色只有三个：`#6b7280` `#d63031` `#dc2626`。

**语义升级两处（必须写明，不是判据松紧）**：

1. `A73`：`Named("nope")` 从「回落空串」改为「闸门拒绝」。
   理由：静默回落等于把「支持这个颜色」的承诺撤得毫无痕迹——声明照旧通过、照旧不生效、照旧不报错。
2. `check_api 27d`：原来测「`Named("nope")` 与 `"red"` 都回落空串」，现在只测
   「**合法但解不出**的引号色值」（`"red"`、`"#12345"` 仍是空串）。
   **不是判据放松**：那个名字的静默被更严的规则接管了，比回落空串强。

**变异**：`mut_m2v.py` **11/11 CAUGHT**，且每条的第一红都落在靶子上。

| 编号 | 变异 | 第一红 |
| --- | --- | --- |
| MUT-1 | 色表删掉 `primary`（**M2-S 缺陷复现**） | 30a / A106 |
| MUT-2 | 色表删掉 `warning` | 30a / A107 |
| MUT-3 | `primary` 映射到黑 | 30b / A106 |
| MUT-4 | `primary` 近色漂移 `#2563ee` | 30b / A106 |
| MUT-5 | `danger` 用 `#ef4444`（与 error 不再同义） | 30c（moon test 全绿） |
| MUT-6 | `on_primary` 用 `#fefefe` | 30c（moon test 全绿） |
| MUT-7 | `named_ink` 比 `pair.1` 不比 `pair.0` | 27c / A106 |
| MUT-8 | `is_named_color` 恒 true（放水） | 30d / A108 |
| MUT-9 | `is_named_color` 恒 false（过严） | 好源码被误拒 / A106 |
| MUT-10 | `check.mbt` 不查名字（退回 1.23.0） | 30d / A108 |
| MUT-11 | `Named` 无引号放行 | 30e |

**MUT-5 / MUT-6 / MUT-11 只有 `check_api` 抓到、`moon test` 全绿**：门要挂在真能看见它的地方
（E83）。反过来说，如果本段只写 wbtest 不写 check_api，这三条变异会全部假存活。

**变异首跑的一个真问题**：MUT-9 的第一条红是「js 与 native 盒表不一致」——
变异只重建了 js 产物，落盘的 `layout_*.json` 还是旧版。
那条红与变异内容无关（任何改变盒表的变异都会撞上），拿它当 CAUGHT 是站不住的
（E88/E90）。改成**只认目标判据红行**、产物同步类红单列计数，重跑后 11/11 且红因干净。

### 6.3 覆盖率

    merged 1262/1395 = 0.9047    （M2-U 后 1253/1387）
    c = 1.0  （14/14 可测新增行；共 80 新增行，66 行落在采不到的位置）

首次测到 `c = 0.9286`（13/14），唯一未覆盖是 `check.mbt:194`。
按 E92 补用例 A113 后 `c = 1.0`。**这一处就是 E92 的活教材**：缺口出现时，
删掉那行诊断也能让覆盖率上去，但那等于把「写了空名字也没反馈」变成永久行为。

### 6.4 审计复测（E92 的机器判据）

| 版本 | BLIND | VISION | SKIP |
| --- | --- | --- | --- |
| 1.23.0（M2-U 收尾） | 18 | 47 | 10 |
| 1.24.0（本段收尾） | **15** | **50** | 10 |

`Text.color` 转 VISION，`Divider.color` 与 `Icon.color` 一并转（三者都是 `color` 字段，
现在所有 kind 的 `Named` 都过同一份色板校验、也都能出色）。
**c 上升而 BLIND 下降**，E92 的判据成立。

### 6.5 度量

    H = 0.3438   band=healthy   （M2-U: 0.3626）
    p=1.0  c=1.0  d=4.91(carried)  e=0.0135  tau=0.0164  tfb/f 无数据（权重重归一）
    loopValue.rate = 0.7024（84 闭 / 59 有沉淀）

H 略降是因为 `d`（缺陷密度，carried）与 `e`（逃逸率，分母变大）两个负向项微升，不是能力回退。

### 6.6 遗留

- `Divider.color` / `Icon.color` 虽已从 BLIND 转 VISION，但**没有专门的断言**
  （转 VISION 是因为审计脚本按 `color` 字段统一判，不是因为我们测了这两个 kind 的绘制）。
  下一段若要收口它们，需要各自的盒表 + 像素判据。
- canvas 侧仍无像素判据（长债）。本段的色板正确性只有「盒 `ink` 值」与「绘制层常量文本比对」两层，
  没有一条断言说「画出来的像素是这个色」。
