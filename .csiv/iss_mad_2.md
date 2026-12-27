# D90：canvas 绘制层只有「Tabs 的段」被像素判据覆盖

## 事实

M2-AD 建起了从 canvas 缓冲读像素的能力（`tools/canvas_px.py`），但这一轮**只接了 Tabs 段**：

- `check_paint` P1–P83 全部跑在 `paint_layout.py` 产出的 PNG 上；
- P84–P89 是 canvas 侧唯一的像素判据，全部针对 `parent == Tabs` 的 `Button`（字/描边/选中环）。

也就是说，`lumen_canvas.js` 里这 30 个 kind 的绘制分支——Card 的圆角与阴影、
Image 的 fit/radius、ProgressBar 的分数段、Mask 的双层叠加、ScrollView 裁剪、
Palette 的 12 语义色、Text 的字重与色、Dialog 的居中与 `closable` 叉——
**至今没有任何一条判据读过浏览器真正画出来的像素**。

它们被检查的方式只有三种，都不是像素：

1. `check_api`（248 项/36 段）：调用契约与记账；
2. `check_pages`（3 页 0 错）：页面能加载、不抛错；
3. `check_paint`：Pillow 侧像素 —— 证明的是「参考实现画对了」，不证明「浏览器也画对了」。

MAC-8 已经用一次实证说明这个缺口有多贵：`edge` 恒 `true` 时，判定表、API、Pillow 像素
**全绿**，浏览器里那 1px 边照样在。同一类「判定对了但没照判定画」的缺陷，
在另外 30 个分支上目前一条都抓不到。

## 为什么本段不扩

每扩一个 kind 都需要三件事同时具备：该 kind 在 8 档或真语料里有**边界样本**（例如
Image 的 `fit` 四态在 canvas 侧没有单独成屏）、该 kind 的像素口径要在两侧**同构**、
以及噪声可分离（字体、抗锯齿、`shadowBlur` 在 canvas 与 Pillow 上不是同一套）。
这是逐 kind 的活，不是一次能铺开的。本段先把「链路 + 口径 + 变异能打红」这三件立住，
后面按 kind 铺就是同一套模板。

## 严重度

minor：现有 30 个分支都有 Pillow 侧像素判据兜着（同一份绘制意图），
积分风险在「两份实现分叉」而非「规则本身错」。但覆盖面账要记清——
现在不能声称「canvas 绘制层有像素判据」，只能说「canvas 侧的 Tabs 段有」。
