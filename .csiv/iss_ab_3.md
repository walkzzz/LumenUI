# D83 `E1d` 第一版写了「不动点迭代」，连带分支不可达

## 事实

`check.mbt` 的 `E1d` 第一版：

```
let gone : Array[String] = []
let mut changed = true
while changed {
  changed = false
  ...
  if in_list(gone, nd.parent) {   // ← 连带分支
    drop = true
    why = "父级已被拒，挂在上面的子节点无处可放"
  } else { match kind_of(kinds2, nd.parent) { ... } }
```

变异 AB-9「关掉 `gone` 连带」（`if false && in_list(gone, nd.parent)`）→ **A182 仍全绿**。

## 原因

所有节点的父都在**同一批** `keep` 里，所以 `A→B→C` 这种链在同一趟就同时命中 B 与 C
（B 的父是 A=叶子、C 的父是 B=叶子）。「父刚被这一轮拒掉」这个状态永远不存在。

## 修法

改成单趟 `for nd in keep`，删 `gone` / `changed` / `while`。注释写明为什么一趟就够。

复跑：`moon test` 301/301 绿；变异 AB-9 换成了「E1d 只对 Button 生效」（CAUGHT，红 A180/A182）。

## 沉淀

- 不可达分支 = 没有判据的实现。变异检验是唯一能暴露它的手段（用例只覆盖得到的行为）。
- 判据：E87（宁可少写，不写钉不住的防御）。
