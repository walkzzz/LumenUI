# -*- coding: utf-8 -*-
import io

P = "probe/lumen-moon/README.md"
ADD = r'''
### M2-T `Image.fit` / `Image.radius`（API 1.22.0）

**起点实验**（`exp_m2t.mjs`，跑在 1.21.0 上，200×120 框八组）：`fit: Cover/Contain/Fill`、
`radius: 0/16/64`、两者同写——全部 `rejected=0`、盒表与 base **逐字节相同**、盒里 25 字段
无 `fit`/`radius`、几何一律 200×120、两侧源码剥注释后 `fit:false radius:false`。
**「闸门认、链路不认」的第七例**。语料实证：`fit: Cover` 出现 3 处（`02`/`03`/`08` 屏的 hero 与
avatar）、`radius` 3 处（12/16/48），而绘制层一律固定 10px 圆角——写的和看到的，两回事。

**八条口径**：盒字段 `fit`/`radius` 插在 `src` 之后（`Box` 25 → **27 字段**）·
`fit` 存规范化小写 `cover`/`contain`/`fill`，**空串=没写**，缺省表现=铺满（与改前像素一致，不动 96 盒基线，
E86）· **`radius` 的哨兵是 `-1` 而不是 `0`**——`0` 是合法值（直角），拿 0 当哨兵则「没写」与「要直角」
不可区分（**E89**：哨兵必须落在合法域之外；对照 `weight` 合法域 100..900 所以 `wt=0` 可以用）·
两者都不改几何（布局核不读，与 E85 是分工）· 绘制只有**两档可见差异**（contain 缩进居中 / 其余铺满），
**`cover` 与 `fill` 逐像素相同**，不承诺可区分（纯色占位块没有宽高比，同 D27），但盒里可辨 ·
圆角钳到 `min(w,h)/2` 是绘制层边界纠正，盒里保留声明值（同 drag 两段式）· 不进状态串 ·
版本 1.22.0、`dispatchRules` 36 → **37 条**。

**实现**：`Box` 加两字段；新增 `fit_of`（`Image` 才读）/ `radius_of`（`int_field(...,"radius",-1)`）；
`emit` 补两行；`layout_json` 在 `src` 后插两段；5 处盒字面量补字段（`layout.mbt` 3 + `scroll.mbt` 2）。
两侧绘制重写：canvas `case 'Image'` 两档 + `Math.min(r0*S, Math.min(iw,ih)/2)` 钳位；
Pillow `Image` 分支 `_fit`/`_r0`/`_rd` 钳位 + contain 居中。

**本段数字**：`moon test` **215/215**（双后端）· `cmd/api` 72/72 · `check_tests` 215/72 ·
`check_api` **159 项 / 28 段** RESULT OK（新增 28a–28j 十条）· `check_paint` **47 项**红 0 ·
11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 · 变异 **10/10 CAUGHT**（首跑 9/10）·
`c=1.0`（16/16）· `H=0.3626 healthy`。

**先红是真的**：A86/A87 在实现前跑出真断言红（`false is not true`）：写 `fit`/`radius` 的盒与
不写的盒**不可能**逐字节相同。206 tests / 2 红。

**A93 首跑 `Error`，被删**：想用 `ListTile` 带 `fit` 测「非 Image 恒哨兵」，但 `fit` 在 `ListTile` 上
**解析层就拒**，这种声明造不出来（与 M2-S A81 同型）。改由 `check_api` **28f 遍历真实 96 盒**断言
「所有非 Image 盒 `fit=="" && radius==-1`」——更宽、且不依赖非法声明。

**MUT-5 首跑 MISS，是「无效变异」**：变异体是 Pillow 侧圆角不钳位（`radius:128` 在 40 框上溢出），
门禁全绿。真因：**PIL 的 `rounded_rectangle` 自己把 radius 钳到半边**，不钳位画出来的像素与钳位
**完全相同**——行为没变，任何断言都看不见。这不是判据松（E83），也不是门没跑到（E88），是第三种：
**底层库把变异兜住了**。处置：迁到 canvas 侧（`rr()` 自绘弧不钳位会画出 128 半径的弧），
靶门改 `check_api`，28i 增 `jsClamp` → 全量 10/10。Pillow 侧钳位代码保留（正确的边界处理），
注释写明「不可观测，不在这儿装判据」——**不假装有判据**。

**像素判据踩了一个陷阱**：`check_paint` 的 `near()` 用 `NEAR_TOL=26`，而 `MUTED=(229,231,235)` 与
`WHITE=(255,255,255)` **正好差 26**——用 `near()` 写「角上留白还是填充」，两者会被判成同一个，
四条断言全部形同虚设还全绿。本段四条一律**精确比较**，背景取 `PAGE=(248,250,252)`。
**容差不是越大越安全**：容差一旦 ≥ 两个目标色的真实距离，判据就退化成「永远过」。

判据纪律新增两条：**E89**（哨兵必须落在合法域之外）· **E90**（变异必须先证明「行为确实变了」；
底层库兜住的变异是无效变异，既不算 CAUGHT 也不算 MISS）。

'''
s = io.open(P, encoding="utf-8").read()
if "### M2-T" in s:
    print("已存在，跳过")
else:
    out = s.rstrip("\n") + "\n" + ADD
    io.open(P, "w", encoding="utf-8", newline="\n").write(out)
    print("已追加 M2-T，行数", len(out.splitlines()))
