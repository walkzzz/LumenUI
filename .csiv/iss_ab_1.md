# D81 `lumen_check` 调用面不回 nodes：`E1d` 的「拒完树里剩几个」在 JS 侧看不见

## 事实

`probe/lumen-moon/cmd/api/api.mbt:109-114`：

```
pub fn lumen_check(source : String) -> String {
  let r = @lib.check_file(split_lines(source))
  "{\"mounted\":" + r.mounted.to_string() + ",\"rejected\":" + ...
```

返回 `{mounted, rejected, deferred, diags}`，**没有 `nodes`**。而 `check_file` 的返回值有 `nodes`。

## 后果

写 `check_api.mjs` 第 36 段时按 MoonBit 用例（A180/A182 断言 `r.nodes.length()==2`）写了
`g.nodes.length === 2`，直接 TypeError：

```
TypeError: Cannot read properties of undefined (reading 'length')
    at tools/check_api.mjs:3397
```

只能改成判 `mounted===2`。两者在**本段**等价（被拒的行不扣 mounted 正是 D78 的病），
但「拒完之后树里还剩哪些节点」这一面在调用面上不可观测——宿主若想知道「为什么少了一个盒子」，
拿不到「谁被拒了」的树，只有 `rejected` 计数与 `diags`（含行号）。

## 目前不算阻塞

`diags` 带 `code` 与 `line`，宿主可以定位到行；缺的是「拒后的树」。真需要时再加 `nodes` 字段
（属于调用面变更，要升版本），本段不擅自加。

## 结论

记 open / minor。加字段要走契约升版，不能在 M2-AB 里顺手做。
