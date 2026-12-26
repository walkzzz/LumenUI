Problems
--------
加第 29 个盒字段 `elev` 时，`Box` 是带 28 个字段的 struct 字面量构造，
所有复制点必须同时补 `elev: b.elev`。

实测复制点共 **5 处**：
- `layout.mbt`：`with_values` / `with_drag` / `mark_selected`
- `scroll.mbt`：`scroll_by` / 另一处（M2-W 记过「scroll.mbt 5 处」）

本次的失误过程（值得记）：
1. 我按 M2-W 的备注只 grep 了 `layout.mbt`，用 PowerShell 按 `\r\n` 做 replace，
   三处成功 → 以为齐了。
2. `moon test` 报 `scroll.mbt:141 / 175` 的 `Record fields elev are undefined`。
   原因：`scroll.mbt` 是 LF 行尾，`-replace "…,`r`n"` 静默不匹配（不报错、不提示）。
3. 改用 Python 写幂等脚本 `.csiv/fix_m2y_copies.py`（按 `\r?\n` 匹配）→ 全 5 处补上，
   但 layout.mbt 被重复插入，出现连续两行 `elev: b.elev,`，再手动收掉。

Impact
------
- 若行尾不匹配却「看起来成功了」，最坏的形态不是编译失败（那是好事），
  而是**某处漏改但编译通过**——那时该盒的 `elev` 会是别的盒的值（复制点都是整struct 复制）。
  本次因为 MoonBit 的 struct 字面量必须写全字段，编译期直接拦住了，属于「运气好」。

Fix
---
1. 编译期强制是主防线：`Box` 新增字段后，任何漏写的字面量都编不过（本次有效）。
2. 辅助防线：`.csiv/fix_m2y_copies.py` 幂等（按 `\r?\n` 匹配、可重复跑）。
3. 纪律补一条进项目：**跨文件批量替换一律走 Python 脚本，不用 PowerShell 的 `-replace`
   带 `\r\n`**——Windows 上同一仓库里 CRLF/LF 混存时它静默失效。

关闭条件：5 处齐、`moon test` 270 绿、`git diff` 里 scroll.mbt 只有 2 行 `elev` 新增。
