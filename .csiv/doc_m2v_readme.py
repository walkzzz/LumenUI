# -*- coding: utf-8 -*-
"""M2-V：README 追加 M2-V 小节 + 更新总览数字。"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\README.md"
s = io.open(P, encoding="utf-8").read()
assert "### M2-V" not in s

s = s.rstrip("\n") + "\n" + r'''
### M2-V 语义色板与「未知名不再静默」（API 1.24.0）

**这一段修的是我们自己造的缺陷**。M2-S（1.21.0）做 `Text.color` 时，`named_ink` 里本来有六条映射，
为了让变更覆盖率从 0.806 到 0.9623，删掉了「语料还没用到」的四条
（`primary`/`on_surface`/`outline`/`surface`），注释写的是**「永不执行的分支就是永远没被检验的代码」**。

这句话对，但用错了地方：那四条是**可达但没人测**，不是不可达。删掉后
`Named("primary")` 过闸门、进 `node.fields`、不生效、**不报错**——
于是在 1.23.0 的全量审计里，`Text.color` 这个「已经做完、有 18 条用例」的字段**仍判 BLIND**。
本项目第八例「闸门认、链路不认」，与前七例的区别是：**前七例是漏做，这一例是做过又拆掉**。

**口径：能过闸门的名字 ≡ 真能解析的名字。** E87 原来只要求「色值只有一份」，本段加严成
「**名字的可见集合**也只有一份」——两份一旦分开，漂移方向**永远**是「闸门更松」，
因为加名字时只改闸门那一处不会报错、也不会让任何用例红。

落成三段，各管一件事：

```moonbit
pub fn palette() -> Array[(String, String)]      // 12 条，唯一来源
fn named_ink(name) -> String                     // 遍历 palette()，找不到 ""
pub fn is_named_color(name) -> Bool              // 遍历 palette()，check.mbt 调它
```

12 个名字：`primary` `on_primary` `secondary` `surface` `on_surface` `surface_variant`
`on_surface_variant` `outline` `error` `on_error` `danger` `warning`。
**值与两侧绘制层既有常量逐条对齐**（起点实测 canvas 与 Pillow 都含全部 12 个色值，没有新造色）：
`primary=#2563eb`(`PRIMARY`)、`on_surface=#111827`(`INK`)、`secondary=#4f46e5`(`SEL`)、
`surface_variant=#eef2ff`(`SECOND_BG`)、`on_surface_variant=#6b7280`(`MUTED_INK`)、
`outline=#cbd5e1`(`LINE`)、`error`/`danger=#dc2626`(`DANGER`)、`warning=#f59e0b`(`TONE.warning`)。
`danger` 与 `error` 同值但两个名字都收（语料用 `error`、判据用 `danger`）。

**未知名从「静默」改为「拒绝」**：`Named("nope")` → `check_file` 拒（**E1b**，诊断既含「色板」
也含那个名字）；`Named` 无引号 / `Named()` 空名 → 也拒。`ink_of_raw` 的函数级回落仍是 `""`（不猜）——
函数级是「拿到字符串怎么解析」，声明级是「这个声明合不合法」，两层职责不同。

**语义升级两处，必须写明**：① `A73` 从「`Named("nope")` 回落空串」改为「被闸门拒」；
② `check_api` **27d** 只测「合法但解不出的引号色值」（`"red"`、`"#12345"` 仍为空串）。
判「是升级还是放松」的标准：改前那条断言，如果实现里永不修 `named_ink`，它会**一直绿**——
一条永远绿的断言，守的是「缺陷别好」。

**盒表逐字节不变**：`layout_*.json` 12 个文件一个字节没动。纯语义加严，不适用 E86 的重打基线；
反过来它也是一个自检——**色板扩展不许改变任何几何**，变了就说明有别的耦合。

**本段数字**：`moon test` **231/231**（双后端）· `cmd/api` 72/72 · `check_tests` 231/72 ·
`check_api` **180 项 / 30 段** RESULT OK（新增 30a–30i 九条）· `check_paint` 47 项红 0（本段不动绘制）·
11 屏 96 盒 0 拒绝 · `gate.py` 8 道全绿 · 变异 **11/11 CAUGHT** · `c=1.0`（14/14）·
merged 覆盖 1262/1395 = 0.9047 · `H=0.3438 healthy`。

**审计复测（E92 的机器判据）**：

| 版本 | BLIND | VISION | SKIP |
| --- | --- | --- | --- |
| 1.23.0 | 18 | 47 | 10 |
| 1.24.0 | **15** | **50** | 10 |

`Text.color` 转 VISION，`Divider.color` 与 `Icon.color` 一并转。

**E92 两次现身**：① 起点缺陷本身就是「用删功能补覆盖率」；② 首轮覆盖率 `c=0.9286`（13/14），
唯一缺口 `check.mbt:194`（`Named()` 空名的诊断）——因为空名只在 `check_api` 的 30e 里测过，
覆盖率只统计 `moon test`。删掉那行诊断也能到 1.0，但那等于把「写了空名字也没反馈」变成永久行为。
动作是**补用例 A113**（补后 14/14）。判据：**覆盖率缺口优先用用例补；只许删「永远执行不到的代码」；
c 上升的同时 BLIND 不许增加。**

**变异首跑 11/11，但一条红因是错的**：MUT-9（`is_named_color` 恒 false）的第一红是
`01_login: js 与 native 不一致（js 9 盒 / native 10 盒）`——变异只重建 js 产物，
落盘 json 还是旧版，这条红**与变异内容无关**（任何改盒表的变异都会撞上）。
先试「连 native 一起重建」仍红（`check_api` 比的是落盘 json，要跑 `regen_layouts`），
最后**显式排除噪声**：只认目标判据红行，噪声单列计数。重跑后每条第一红都落在靶子上。
**噪声混进证据比没有证据更糟——它会让一条 MISS 看起来像 CAUGHT。**

**MUT-5/MUT-6/MUT-11 只有 `check_api` 抓到、`moon test` 全绿**：门要挂在真能看见它的地方（E83）。
反过来说，只写 wbtest 不写 check_api，这三条会全部假存活。

**E91 又中招三处**：`m2k_wbtest.mbt:24` / `m2l_wbtest.mbt:18` 的 `lumen_version() == "1.23.0"`、
`check_api` 29i 的 `apiVersion === '1.23.0' && dispatchRules.length === 38`。
三条红**没有一条指向本段的风险**。修法里还有一个坑：把等值改成 `>=` 时**不能拿字符串比**——
`'1.9.0' >= '1.24.0'` 在字典序下是 `true`，钉死至少会红，字典序会**假绿** → 补 `s30Ge()` 三段数字比较。
**同一个纪律沉淀一段又踩两次，说明「写进文档」不等于「有人会读」**，真正的解法是机器判据（30i 的做法）。
'''

# 更新文首总览里的用例数与段数（若有）
s = s.replace("`moon test` **223/223**", "`moon test` **231/231**")
s = s.replace("`check_api` **170 项 / 29 段**", "`check_api` **180 项 / 30 段**")

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("README 行数", len(s.splitlines()))
