import io

p = r'D:\forMoonbit365\LumenUI\docs\规格卡-M2-V-palette.md'
s = io.open(p, encoding='utf-8').read()
assert '## §6' not in s

s += """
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
"""
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('lines =', len(s.splitlines()))
