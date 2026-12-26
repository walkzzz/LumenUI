# M2-V 过程中：E91 的反例又被写了两处

判据 E91（M2-U 沉淀）说的是：**判据不许钉全局版本号与全局计数**——一升级就误红，
改着改着就变成「为了让它绿而改断言」。

M2-V 一升级到 1.24.0，立刻红了三处，全是历史遗留的钉死写法：

```
$ moon test --target js
[walkzzz/lumen-moon] test cmd/api/m2k_wbtest.mbt:24 ("A23 ...") failed
[walkzzz/lumen-moon] test cmd/api/m2l_wbtest.mbt:18 ("A25 ...") failed
$ node tools/check_api.mjs
FAIL 29i 契约不同步：v=false 字段=27 规则=39 38条=true
```

- `m2k_wbtest.mbt:24` / `m2l_wbtest.mbt:18`：`assert_true(lumen_version() == "1.23.0")`
- `check_api.mjs` 29i：`contract.apiVersion === '1.23.0' && dispatchRules.length === 38`

## 为什么这算问题而不是「正常的维护成本」

E91 已经写明这类断言的**红不是因为功能坏了**，而是因为断言记录了「当时的快照」。
它的风险不是多改几行，而是养成一种习惯：版本一升就来改断言。改到第三次，
遇到真红（比如颜色错了）也会下意识先改断言——那时判据就死了。

而且这三处的**红没有一条指向 M2-V 的真实风险**。
M2-V 的真实风险是「未知名静默」，29i 一个字都没提。

## 修法（已落地）

- `m2k_wbtest.mbt` / `m2l_wbtest.mbt`：只断形状（`contains(".")`、`length >= 5`），
  并注明「真正防漂移的是 check_api 的版本一致性段」。
- 29i：`n === 27 && dispatchRules.length >= 38 && r38 含 align/free`，
  **不读 apiVersion 的等值**，只输出当前值供人看。
- 30h：用 `s30Ge()` 做数字比较——注意 `'1.9.0' >= '1.24.0'` 在字符串字典序下是 `true`，
  所以「改成 >=」时**不能直接拿字符串比**，否则新的写法比钉死更糟（假绿）。

## 顺带一条判断

同一个纪律（E91）在 M2-U 沉淀、M2-V 又踩两次，说明**沉淀进文档不等于有人会读**。
真正的解法是把它变成机器判据——这次 30h/29i 改完后，下一段升级不会再红；
但如果下一段新写的判据又钉死版本号，仍然会重演。
这也是为什么 E92 要写成「机器化判据」（30i 从契约抠名字做同源比对），而不是再写一段散文。
