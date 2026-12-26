# -*- coding: utf-8 -*-
"""README 追加 ### M2-S 段。"""
import io

P = "probe/lumen-moon/README.md"
SEC = r'''
### M2-S `Text.weight` / `Text.color`（API 1.21.0）

**起点实验**（`exp_m2s.mjs`，跑在 1.20.0 上）：`weight:400`/`700`、`color:Rgb(214, 48, 49)`/
`Named("error")`/`Named("on_surface_variant")` 五种写法 `rejected=0`、盒表与 base **逐字节相同**、
两侧源码剥注释后**零处**读这两个字段。闸门收、解析器存、布局核不读、绘制不画——
「收了没人读」的第六例。语料里 12 处 `weight`、6 处 `color` 一直被整条丢掉。

**一个决定口径的事实**：`color` 在 `node.fields` 里是**未解引原文**（`Rgb(214, 48, 49)` 就是一串文本），
所以语义色只能在**库侧**解析，绘制层认不出这三种写法。

**七条口径**：盒字段名 `wt`/`ink`（插在 `size` 之后）· **`wt=0` 是「没写」的哨兵**，
绘制层 `w = wt==0 ? 400 : wt`（缺省填 400 会给全部 96 盒多插 `wt:400`，像素回归全失效，E86）·
`ink` 存规范化 `#rrggbb`，`Named` 库侧折成具体值、绘制层不许持有声明名（E87）·
显式 `ink` 覆盖 `tone` · **只有两档渲染**（`>=600` 算粗，两侧都没有可变字重字体，写「9 档」是空诺，同 D27）·
`wt`/`ink` 不进状态串 · 版本 1.21.0。

**实现**：`Box` 加 `wt`/`ink`；新增 `wt_of` / `ink_of` / `ink_of_raw` / `named_ink` / `hex2` /
`first_quoted` / `rgb_ink` / `str_starts`；`emit` 填两行；`layout_json` 插两段；5 处盒字面量补字段
（`layout.mbt` 3 + `scroll.mbt` 2）。**踩坑**：`raw.trim()` 返 `StringView` 需 `.to_owned()`、
`String` 无 `char_at`（用 `has_prefix`）、`split` 返 `Iter[StringView]`；
`layout_json` 插段吃掉上一字段的闭引号 → `"ink":"#d63031,"sel":false` 让 `JSON.parse` 崩在
position 219，靠 `.csiv/peek_m2s.cjs` 打印原始串定位。

**本段数字**：`moon test` **204/204**（双后端）· `cmd/api` 72/72 · `check_tests` 204/72 ·
`check_api` **149 项** RESULT OK（新增 27a–27j 十条）· `check_paint` **43 项**红 0
（`tx_red` / `tx_plain` / `tx_bold` 三条：红字带红 ≥30 / 无 `color` 同带红 ≤2 / 加粗笔画 ≥ 常规 ×1.15）·
11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 · 变异 **10/10 CAUGHT**（首跑 8/9）·
`c=0.9623`（51/53）· `H=0.3521 healthy`。

**先红这次是真的**：A68/A69 在实现前跑出真断言红（`assert_true` 假）：写 `color`/`weight` 的屏与
不写的屏**不可能**逐字节相同。188 tests / 2 红。

**MUT-7 又一次 MISS，又是通道问题**：`b.wt * 0`（拿到字重但永远常规）。① 靶门绑在 `check_paint`，
而它只渲 Pillow 替身、不执行 `lumen_canvas.js`；② 27i 原判据「源码出现过 `b.wt`」对 `b.wt * 0` 仍真。
修法：27i 加 `wtPass`（`case 'Text'` 块体内 `b.wt` 必须原样作 `text()` 末参，`/,\s*b\.wt\)/`）、
靶门改 `check_api` → 10/10。新增 **MUT-10**：`hex2` 钳位上下限写反，由 `moon test` 的 A85 抓。

**覆盖率第一版 0.806 是假低**：删掉 `named_ink` 里四条没人用的映射与重复钳位的 `hex_digit`
（不可达代码不该存在）→ 0.8679；再补 A80–A85 六条**畸形 `color`**（空串 / `Named` 无引号 /
三位色值 / 通道不足 / 非整数 / 越界钳位）→ **0.9623**。剩 2 行是 coverage 行号映射噪声
（同一 `match` 两臂被 A72 与 A81 钉住）：**行计数与断言冲突时以断言为准**。
A81 还教了一件事：`color: Named`（无引号）**闸门就会拒**，造不出这种声明 → 降为函数级断言
`ink_of_raw("Named") == ""`。**声明级非法用函数级用例，值级畸形才用声明级用例**。

判据纪律新增三条：**E86**（补字段不许动既有盒，未写必须有哨兵）·
**E87**（语义色在库侧解析，绘制层只吃具体值）·
**E88**（变异必须挂在真的执行到被改代码的那道门上）。

'''
s = io.open(P, encoding="utf-8").read()
if "### M2-S" in s:
    print("已有，跳过")
else:
    io.open(P, "w", encoding="utf-8", newline="\n").write(s.rstrip("\n") + "\n" + SEC)
    print("已追加 README M2-S，总行数", len((s.rstrip("\n") + "\n" + SEC).splitlines()))
