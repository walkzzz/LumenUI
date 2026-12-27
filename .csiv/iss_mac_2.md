# M2-AC 变异检验：9/10 CAUGHT，唯一 SURVIVED 是 canvas 描边降级（D87）

`.csiv/mut_mac.py`，10 条，每条只改一处，跑 `python tools/check_paint.py`（83 项）。

| 变异 | 改什么 | 结果 | 谁抓的 |
| :--- | :--- | :--- | :--- |
| MAC-1 | Pillow `tabs_fit` 恒 `True` | **CAUGHT** | P78（96/16 中部蓝 92≠0）、P80、P81 |
| MAC-2 | Pillow `tabs_fit` 恒 `False` | **CAUGHT** | P77（字形跨度 0.0）、P80、**P76（M2-AA 三段文字）** |
| MAC-3 | Pillow `_edge` 恒 `True` | **CAUGHT** | P81（96/32 主色 220 ≠ 0） |
| MAC-4 | Pillow `_put` 绕过 `_fits` | **CAUGHT** | P78、P80、P81 |
| MAC-5 | Pillow 选中环不降级 | **CAUGHT** | P81（非白 0.16 ≠ 0） |
| MAC-6 | canvas `tabsFit` 恒 `true` | **CAUGHT** | P82（15 组，6 一致） |
| MAC-7 | canvas 阈值 `w-4`（差 4px） | **CAUGHT** | P82（15 组，12 一致） |
| MAC-8 | canvas `edge` 恒 `true` | **SURVIVED** | 无判据 —— **D87** |
| MAC-9 | Pillow `TAB_PAD` 8→16 | **CAUGHT** | P82（15 组，13 一致） |
| MAC-10 | Pillow `TAB_EDGE_MIN` 8→4 | **CAUGHT** | P81（96/16 有主色了） |

## 三条值得记的

1. **MAC-2 打中了 M2-AA 的老判据**（P76「三段文字都到像素」）。这是好事：它证明新规则不是
   在旧判据之外另起一套，而是**旧判据也在看着同一条链路**。一个变异同时惊动上一段的守卫，
   比只惊动本段的守卫更有说服力。
2. **MAC-9/MAC-7 只能被 P82 抓**，因为两侧同值时像素完全一样——阈值是「判定表」的属性，
   不是画面的属性。这也是为什么 P82 值得单独存在：它是唯一能看见「8 与 4 的差别」的地方。
   为了让这两条真能被抓，`FIT_CASES` 里补了 `(12,6)`、`(20,14)`、`(32,14)` 三组
   ——把余量卡在 4~8 之间的边界组。第一版 12 组时 MAC-7 是绿的。
3. **MAC-10 第一轮 SURVIVED**：`TAB_EDGE_MIN 8→4` 时 P81 仍绿，因为 P81 只看了 96/32（3px）。
   补上「96/16（6px）也无描边」后转 CAUGHT。**判据只覆盖一个档位 = 只钉住一个阈值的一半**。
4. **MAC-8 诚实记 MISS**：canvas 侧描边降级没有任何像素判据（`check_paint` 只跑 Pillow）。
   这与 D79（canvas `overlayTabs` 只有调用记账）是**同一条账**，合并为 D87，不假装修好。
   能抓它的东西需要 headless chrome 抓 canvas 像素——那是另一条工具链，本段 §7 已声明不做。
