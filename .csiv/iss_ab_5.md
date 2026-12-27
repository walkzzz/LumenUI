# D85 `Tabs.on_change` 在 11 屏真语料里 0 使用

## 事实

M2-AB 接好了 `Tabs.on_change`（切段之后执行、来源读父），用例 A176/A183/36c/36d 都绿。
但跑 `lumen_corpus()` 的 11 屏，`on_change` 出现在 `Tabs` 上的次数是 **0**。

## 原因

`09_tabs` 需要的是「切到哪段就显示哪个面板」——这**按段不同**，而动作串是静态的、
没有条件语义（`on_change` 无法读「现在选中谁」再分支）。所以面板显隐只能写在每段的 `on_tap` 上：

```
Button { id: "tab_b", parent_id: "tabs", ..., on_tap: "show:panel_b;hide:panel_a;hide:panel_c" }
```

`on_change` 真正合适的场景是「切段即做一件与哪段无关的事」（例如切段时把内容区滚回顶部），
11 屏里没有这种需求。

## 后果

- 能力有了，但没有一条真语料在用它 —— 与 M2-AA 之前 `Tabs` 组件本身「11 屏 0 使用」同型的问题。
- 不是缺陷，是**能力边界**：动作语言没有条件/变量，按段分支只能落在段上。

## 结论

记 open / minor。若将来要「切段时刷新内容区」，正确做法是让内容区订阅 `state.selected`
（渲染层读 state），而不是给动作语言加条件——这属于 1.31+ 的规格，不在本段。

## 证据

`cd .csiv && node exp_mab.cjs` 第 6 组：`Tabs{on_change:"hide:t2"}` 在 1.29.0 下 `handled=false`；
`grep -c on_change corpus.mbt` → 0 处出现在 Tabs 上。
