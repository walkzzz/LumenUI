#!/bin/bash
set -u
cd /d/forMoonbit365/LumenUI
cat >> "docs/规格卡-M0-B-布局核.md" <<'MD'

## 附：CR-002 / B13 Dialog 覆盖层尺寸（2026-12-25 追加）

问题（M0-D 截图暴露）：`05_dialog` 的 Dialog 算成 `360×122`，与背景列同宽、贴左上角，
当成「一块普通容器」在排版，而不是「覆盖在内容之上的对话框」。同时画布高 136、Dialog 高 122，
底部空 14 px，视觉上像「卡片没画满」。

规则（B13）：
1. Dialog 宽 = `min(父可用宽, max_width)`，`max_width` 缺省 **320**，可由字段覆盖；
2. Dialog 在 **Stack 父**里水平居中：`x = 父内容区 x + (父内容宽 - 对话框宽) / 2`；
3. 同样竖直居中：`y = 父内容区 y + (父内容高 - 对话框高) / 2`，且不得高于父内容区顶（钳到 `y_min`）；
4. 父级宽度不足 `max_width` 时不得溢出，取父宽（这条用窄父级用例钉住）。

实测（`layout_05_dialog.json`）：

| 盒 | 改前 | 改后 |
|---|---|---|
| Dialog confirm | x=0 y=0 w=360 h=122 | **x=20 y=7 w=320 h=122** |
| Row acts | x=24 y=54 w=312 | x=44 y=61 w=272 |
| Button cancel / ok | 120 宽，贴左 | 120 宽，居中行内 |

用例：**L20**（`moon test` 42/42）
- 断言 `d.w == 320`、`d.x == root.x + (root.w - d.w)/2`、`d.y == root.y + (root.h - d.h)/2`；
- 反向：`max_width: 600` 在 360 宽的父级里仍得 360，不许撑出去。

仍然缺的：`mask: true` 没有画遮罩（背景 `ListTile` 被对话框自身白底盖住，但不是半透明蒙层），
这属于绘制层，不是布局；记在视觉缺口里，等 M1 组件视觉规格一起补。
MD

echo "---- 追加完成 ----"
tail -6 "docs/规格卡-M0-B-布局核.md"
