# ISS-M2Z-7（minor）审计脚本按单字段独立变体测，跨字段依赖的字段会误报 REJECT

## 现象

审计首跑：`Tabs.active (3/32)` 判 **REJECT**（`REJECT: 1`）。而同组的 `Tabs.count` 判 VISION、`Tabs.on_change` 判 SKIP。

## 根因

`exp_m2z_audit.mjs` 的测法是「在基线声明上**只改一个字段**，看盒变不变」。`BASE['Tabs']` 原本是 `Tabs { id: "k" }` 不带 `count`，于是 `active: 3` / `active: 32` 两个变体都被新的 `E3` 拒 —— `rejected > 0` 就被记成 REJECT。

这个 REJECT 说的是**我们的新约束生效了**，不是「字段没接通」。审计脚本没有「本轮新增了跨字段约束」这一层知识。

## 处置（两步，第一步做错了）

1. 先给基线补 `count: 3` —— 还是 REJECT。因为 `twoInts` 给 `active` 的候选是域内首尾（3/32，收窄后 3/31），`31 >= 3` 仍越界。
2. 改成 `count: 32`（取到上界），`active` 的 3 与 31 都满足 `active < count` → **VISION**。

顺带逼出了 ISS-M2Z-3（`active` 域上界 32 根本取不到）。

## 沉淀

「最小合法声明」的语义是「**让这个组件的每个字段都能被单独测到**的最小形态」，不是「最简单的形态」。基线必须满足同一组件内的跨字段约束，否则审计会把「约束生效」误读成「链路断了」。
