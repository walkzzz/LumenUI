# E91 新反例：5 条用例「钉盒尾巴整串」

## 事实

给盒表加第 28 个字段 `mask` 之后，`moon test` 立刻红 5 条：

```
m2p_wbtest.mbt A42  0 != 4      ← count_of(g, "\"frac\":0}") 期望 4
m2p_wbtest.mbt A43  0 != 1      ← count_of(b, "\"frac\":900}") 期望 1
m2l_wbtest.mbt A25  false       ← out.contains("\"tone\":\"\",\"en\":true,\"on\":true,\"prog\":0,\"frac\":0}")
m2k_wbtest.mbt A23  false       ← 同上两个方向
m2k_wbtest.mbt A24  false       ← 同上，on:false
```

五条红的形状完全一样：把「盒的最后几个字段」拼成一个字符串去 `contains`。
这类断言的**靶子**是「某个字段的值对不对」，但它实际钉住的是「盒的尾巴长什么样」——
每加一个字段就必然全红，而红的时候代码往往是对的。

## 处置

- `m2k`/`m2l`：改成 `box_field(out, <id>, "on") == "true"/"false"`（按盒取字段，已有 helper）。
- `m2p`：`count_of(g, "\"frac\":0}")` → `m2w_field_count(g, "frac", "0")`。
  新 helper 认「值后面必须是 `,` 或 `}`」，否则 `"frac":9000` 会被 `"frac":900` 命中
  （这是计数类断言的边界问题，比尾部拼接更隐蔽）。
- `check_api` 的 22f/24f/29i/30h 同型（硬写 `n === 27`、正则要求 `frac` 收尾），
  改成「每个盒的键序列 == 契约 `array<{...}>` 列出的名字序列」（`shapeOk` + `fieldBefore`）。
  加字段从此只改契约，四处判据自动跟随。

## 为什么这是「用例写法」而不是「实现回归」

盒多一个字段是**契约变更**，本来就会让「依赖盒形状」的断言失效。实现没有错，
判据写法让它错了 —— 这正是 E91 记录的形态（「不许钉全局版本号与全局计数」的同类：
不许钉「全局字段序列」）。E91 的反例清单由此扩到 12 处（原 7 处 + 本例 5 处）。
