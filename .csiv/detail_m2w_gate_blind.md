# 第九例「闸门认、链路不认」：`Dialog.mask`

## 事实（API 1.24.0 实测，`.csiv/exp_m2w.cjs`）

| 层 | `mask: true` |
| --- | --- |
| schema | 已定义 `KBool`；非 `Dialog` 写它 → `E1a: Text 无字段 mask` |
| 校验 | `mask: 1` / `mask: yes` → `E1b: mask 需要 true/false` |
| 盒表 | 27 字段，**没有 `mask`**；`true` / `false` / 不写三者 `JSON.stringify` 逐字节相同 |
| canvas | `lumen_canvas.js` 里 `mask` 出现 **0** 次 |
| Pillow | `paint_layout.py` 里同样没有 |

结论：用户写了 `mask: true`，闸门放行、盒里没有、屏上没变化、也不报错。

## 与前八例的关系

前八例（`Tabs.active`、`Button.loading`、`Dialog.closable`、`Text.weight`、`Image.fit`、
`Text.color`、`Divider.inset` 等）的共同点是「字段进了 node.fields 但没人读」。

本例多一层：**闸门侧完全不用改**。schema 与校验都已经对（非 Dialog 拒、非 bool 拒），
缺的只是「把值搬进盒」+「两个绘制后端真的画」。这使得它是验证
「闸门完备 ≠ 功能可用」的最干净样本——修完之后 `check.mbt` 一行没动。

## 处置

M2-W：盒加第 28 字段 `mask`（Bool，只有 Dialog 有值，不改几何），
两个绘制后端按 parent 链可达性分两趟（E93）。判据 A114–A124、31a–31j、P48–P51。

## 顺带确认（未修，留给下一段）

`Dialog.closable` 与本例同型（闸门完备、链路全缺），审计仍判 BLIND。它没有在本段一并做，
因为它不是「整屏效果」而是「局部装饰」，与本段的 E93 无关，混在一起会让变更面失控。
