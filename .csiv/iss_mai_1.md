## 现象

`Button.loading` 从 M0 起就在 schema 里（`Button` 四个字段之一），闸门会校验它是 `KBool`，
**但没有任何读者**。M2-J 规格卡 §70/§106 把这条明确记成「明知的口子」并留到后面，
审计的 BLIND 清单里它一路从 15 条降到 9 条仍在列。

## 实测（`.csiv/exp_mai.mjs`，api.js 真跑，2026-12-27）

语料：`Column root` + `Button busy{loading:true, on_tap:"hide:tip"}` + `Button idle{on_tap:"hide:tip"}`
+ `Button off{enabled:false, on_tap:"hide:tip"}` + `Text tip`。先取 `lumen_render` 的初态再递回
（`S0`，否则 `enabled:false` 的 disabled 段不生效，会读出一个假的「禁用也能点」）。

| 盒 | en | hit | blocked | handled | handler | state |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `busy`（loading:true） | true | true | **false** | **true** | busy | `hidden=tip`（**执行了**） |
| `idle`（对照） | true | true | false | true | idle | `hidden=tip` |
| `off`（enabled:false） | false | true | **true** | false | — | `disabled=off`（不变） |

盒表 31 字段，`busy` 与 `idle` 的**键序列完全相同**（`sameBoxShape=true`），
里面没有任何 loading 相关键（`hasLoadingKey=false`）。

## 危害

1. **点两次提交两次**：`loading` 的存在意义就是「请求已发出、别再来一下」，
   而现在它既不拦点击也不改画面——写 `loading: true` 与不写完全等价。
2. **绘制层看不见**：盒表里没有这个量，canvas / Pillow 两侧都没有可画的东西，
   宿主也无法自己补救（它只知道源码，不知道盒在哪）。
3. 与 D25/D26/D29 同族（「闸门认、链路不认」），但这一族的旧账已经从 15 条清到 9 条，
   `Button.loading` 是其中**语义最清楚、危害最直接**的一条：`enabled` 只是「一直不许点」，
   `loading` 是「现在别点」，后者在真实产品里每天都在用。

## 为什么当初没做（M2-J §70 的原话）

「它与 `enabled` 同族，但语义不同（提交中：要显示进度、要保持几何、通常也吞点击）」——
三条都不是「不做」的理由，是**设计没定**的理由。本段把它定下来：

- 吞点击 → 与 disabled 同一出口（`blocked`），不新增第二套拦截语义；
- 保持几何 → 盒尺寸不变，只换盒内画什么；
- 显示「进行中」 → 静态弧（3/4 圈），不做动画（项目至今不做动画，`enter/exit` 也只解析不播放）。
