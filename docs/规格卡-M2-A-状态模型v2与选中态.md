# 规格卡 M2-A：状态模型 v2 与选中态

> 日期：2026-12-26 · 前置：M1-D（事件执行器，`991ee5e`）
> 一句话：**点一下不只是「改隐藏集合」，还要能「亮起来」**，并且一个动作串里能同时做几件事。

## 一、要解决的问题（M1-D 之后的事实）

M1-D 的 `lumen_dispatch` 只有一种状态：`hidden=a,b`。这足以开关对话框，但撑不起最常见的 UI 形态——**标签栏 / 分段控件**：

1. 点标签要「亮这个、灭那个」，隐藏集合表达不了「亮」；
2. 一次切页不是单个动作（选中 + 换面板是两件事），单个 `verb:target` 不够；
3. 面板如果不是一个容器，藏标题文本只会让标题消失、列表行还杵在屏幕上（见第七节的实拍）。

三条都是「真跑起来才发现」的，不是推演出来的。

## 二、状态串 v2（对外契约）

```
v1（M1-D）：hidden=a,b
v2（M2-A）：hidden=a,b;selected=x
```

- 分号分隔键值段，键只有 `hidden` / `selected`，值用逗号分隔；去重、顺序即插入顺序；
- 没有的键不写，空状态就是空串（不留 `hidden=;selected=` 这种尾巴）；
- **v1 仍可读**：`hidden=a,b` 单独出现照旧生效（老宿主不用改），这是 E20。

## 三、动词表

| 动词 | 形式 | 语义 |
|---|---|---|
| `hide` | `hide:target` | 把 target 加进隐藏集合（连同整棵子树） |
| `show` | `show:target` | 从隐藏集合里去掉 target |
| `toggle` | `toggle:target` | 有则去掉，无则加入 |
| `select` | `select:target` | 选中 target，并**把同一父下的兄弟踢出选中集合** |
| `tselect` | `tselect:target` | 已选中则取消，否则选中（同样同父互斥） |
| `unselect` | `unselect` | 清空选中集合 |

动作串用 `;` 串联，从左到右执行，**原子性**：任何一步走不通，整串都不执行、状态原样返回。
理由很直白：执行一半的界面比不执行更难查，宁可全不做。

`select` 的互斥范围是「同父兄弟」，不是全局：左侧导航选中和右侧列表选中要能同时存在（S02 用例钉住这一点）。

## 四、实现（MoonBit 侧改了什么）

1. `layout.mbt`
   - `Box` 增 `sel : Bool`，`layout_json` 输出 `"sel":true|false`；
   - 新增 `mark_selected(boxes, selected)`：**布局是纯几何，选中是视图属性**，事后标一遍，不往 `emit` 的每一层递归里塞参数。
2. `event.mbt`
   - `UiState { hidden, selected }` + `parse_state` / `encode_state`；`parse_hidden` / `hidden_state` 保留为 v1 兼容入口；
   - `apply_step` 认 6 个动词，`apply_action` 负责 `;` 串联与原子性；
   - `dispatch` 全程带状态：解析 → 过滤 → 布局 → 标选中 → 命中 → 执行 → 重新布局并标选中（**连点空这一路也标**，否则空白点击会把界面画回无选中态）。
3. `cmd/api`：`API_VERSION` → `1.4.0`；`lumen_dispatch` 的 `state` 字段即 v2 串，`boxes` 带 `sel`。
4. `corpus.mbt`：新增第 9 屏 `09_tabs`（3 个标签 + 3 个面板容器），语料从 63 行涨到 78 行。

## 五、用例（先红后绿）

| 用例 | 钉住什么 | 首跑结果 |
|---|---|---|
| A14 | `select:b1` 写入 `selected=b1`，盒表里只有一个 `sel:true` | 红（版本 + 无 sel） |
| A15 | 同父兄弟互斥，跨组不互斥 | 红 |
| A16 | `select:b1;frobnicate:x` 整串不执行 | 红 |
| A17 | 09_tabs 点第二标签：面板容器整体换掉 | 红 |
| A18 | `unselect` 清空选中，状态回空串 | 绿（旧实现把未知键丢弃，恰好也回空串——但语义不同，v2 才真有 unselect） |
| A19 | 点回来面板必须还原 | 红（见第七节坑 1） |
| S01/S02 | 状态串往返、同父互斥、跨组共存 | 绿 |

## 六、门禁

`tools/check_api.mjs` 从 8 段扩到 9 段，新增：

```
PASS 选中态随状态进来：sel=tab_a
PASS 点标签换面板：handler=tab_b state=hidden=panel_c,panel_a;selected=tab_b，盒 15→8
PASS 选中态互斥：同父兄弟只剩一个亮
PASS 点回原标签：面板往返可逆
PASS 多动作串原子执行：一步失败就全不做
PASS v1 状态串仍可读（hidden= 单独出现也能继续点）
PASS 无选中时 sel 全为 false（不默认选一个）
```

同时把 9 屏逐字段比对加上 `sel`（少一个字段就红），逐行闸门口径从 62/63 抬到 77/78。

## 七、三个真缺陷（都是「跑出来才看见」）

1. **`tab_a` 漏写 `show`**：切到「已支付」再点回「全部」，面板不回来。
   门禁 `FAIL 面板往返不可逆` 直接打红 → 补 `show:panel_a`，并沉淀成 A19 与 E21。
2. **面板只是平铺兄弟**：`hide:pa_b` 只藏标题文本，下面两行订单还在屏幕上（`tabs_a.png` 首版肉眼可见）。
   → 面板改成 `Column` 容器，藏容器即藏子树，盒数 15→8。沉淀成 E22。
3. **选中态画不出来（渲染替身两处）**
   - Pillow 侧先用淡底铺满再画文字 → 标签文字被盖掉；改成只描边 + 底部粗线；
   - Canvas 侧把选中层写在 `drawKind` 末尾，而每个 `case` 都 `return`，**这段代码永远执行不到**，截图里根本看不出选中 → 拆成 `drawKind` + `drawSel` 两个函数。
   这两条只影响「可见性证据」，不影响几何，但**没有它们就等于没验证**。

另有一处是自己作出来的：`assets/render/lumen_api.js` 是构建产物副本人肉拷贝，改完语料忘了重拷，看到的是旧版语料（"back" 状态里 `pa_a` 还在）。这类「产物副本」每次都要重拷，已经写进 README 的复现步骤。

## 八、度量

| 项 | 值 |
|---|---|
| `moon test` | **68/68**（`cmd/api` 24） |
| `check_api.mjs` | 9 段 `RESULT OK`，`rc=0` |
| `check_tests.py` / `check_pages.py` / `paint_layout.py` | 全绿；9 屏 78 盒，越界 0 |
| 双后端一致性 | 9/9 屏逐字段一致（含 `sel`） |
| 变更集覆盖 | `cΔ=1.00`、`d=5.08`、`p=1.0`；`H` 仍 `null`（缺 `e`/`τ`/`tfb`/`f`，不冒充有数） |
| 覆盖率采集 | 两段式采集先清 `_build/moonbit_coverage_*.txt`，各自出 xml 后用 `tools/merge_coverage.py` 合并 |

**采集方式本身也修过**：第一版 `cΔ=0.6667`，查下去不是用例不够，而是 `moon test` 与 `moon test -p cmd/api`
两段把不同 build 的计数文件混进同一次 `moon coverage report`，报 `counter length mismatch`——这条错误被
`2>/dev/null` 吞掉，残缺 xml 留在原地，`event.mbt` 整个类都不在里面。修法见上一行；修好后同一份代码
`cΔ=1.00`。**度量工具链出错时和「覆盖不足」长得一模一样，只看数字会误判。**

## 九、还没做（别当成已有）

- 状态里没有「输入值 / 滚动位置 / 悬停」；`select` 只有单值，没有多选集合；
- 选中态只有一种视觉（描边 + 底线），没有按组件区分的选中样式（Tabs 组件自带的 `active` 字段仍未被使用）；
- 每次 dispatch 仍是全量重挂 + 重排；大屏性能债没还；
- `enter/exit` 动画仍只被解析、不播放；`on_close` / 长按 / 输入事件仍无执行器。

