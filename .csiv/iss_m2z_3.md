# ISS-M2Z-3（minor）`Tabs.active` 的 schema 域上界写成 32，任何 `count` 下都取不到

## 事实

`schema/lumen-schema.json` 从 M0 起就是 `active: KInt 0..32`——与 `count: 1..32` 的上界「对齐」。

但 `active` 的合法性由跨字段约束决定：必须 `active < count`，而 `count <= 32`，所以 **`active` 最大只能取到 31**。`active: 32` 在任何 `count` 下都非法，却因落在域内而先被 `E1b` 放过、再由 `E3` 拒掉。

两个错误码说的是两件不同的事：`E1b` =「值不合法」，`E3` =「组合不合法」。一个**永远取不到**的值不该占着 `E1b` 的合法域。

## 怎么发现的

写审计脚本时给 `Tabs` 的基线补 `count` 才能测 `active`（否则 `active` 单写被 `E3` 拒、审计报 REJECT）。补 `count: 3` 后 `active` 的两个候选值（`twoInts` 取域内首尾 = 3/32、收窄后 3/31）仍越界——逼出「32 这个值根本无从满足」的结论。

## 处置

1. `schema`：`active` 上界 32 → **31**，并把理由写进该字段的 `note`（下一个读 schema 的人不用翻规格卡）。
2. 契约第 47 条：改成 `active`（`0..31`），并写明「域边界应由『能被某种合法组合取到』定义，不是跟相邻字段的上界对齐」。
3. 回归：`A160`（`count:2, active:5` → `E3`）不变；`A161` 第三断言（`active: 33` → 只有 `E1b`、不叠 `E3`）不变。
