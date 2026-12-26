# 规格卡 · M1-D 事件执行器

日期：2026-12-26 ｜ 前置：`docs\规格卡-M1-C-单趟解析与命中测试.md` ｜ API 版本 `1.3.0`

## 一、M1-C 停在哪

命中测试只回答「点到了谁」，之后什么都不发生：`on_tap` 在语法里是个字符串，没人执行；页面想动一下就得自己写 `switch`，语义立刻分裂成两份（MoonBit 一份、页面一份）。

M1-D 把这一环收进库里：**点 → 谁处理 → 执行什么 → 状态变什么 → 新几何是什么**，一次调用给齐。

## 二、契约

```
lumen_dispatch(source, state, x, y) -> {
  hit, id, kind, handler, action, handled, state, boxes
}
```

- `state`：紧凑状态串，当前只有 `hidden=a,b`；空串 = 无状态。
- **库不持有状态**：宿主必须把回包的 `state` 递回下一次调用。这样库仍是纯函数，页面刷新/多实例不会串味。
- 动作语法：`verb:target`，动词只认 `hide` / `show` / `toggle`。
- 隐藏语义：**连同整棵子树摘掉**（子不挂在已隐藏的父上，避免孤儿盒）。
- 不认识的动作一律 `handled:false`，状态原样吐回。

## 三、两条踩出来的坑（都是用例先红、再改实现）

### 1. 字段值带引号，动作串变成 `"hide:confirm"`

第一版直接把字段原值当动作执行，动词比对永远失败，`handled` 恒 false。字段解析保留引号（`check.mbt` 里本来就有 `unquote`），执行前必须剥掉——我一开始又写了一份同名 `unquote`，编译直接报「重复声明」，正好证明该复用而不是重写。

### 2. 开关不能把自己关掉

第一版用例 `A11` 让按钮 `toggle:ok` 隐藏自己：点一次 → 按钮没了 → 第二次没得点 → 永远回不去。这不是实现 bug，是**用例前提错**。改成「开关按钮 + 面板」（`toggle:panel`），按钮常驻，面板可隐可回，往返才成立。

## 四、CR-003：`on_tap` 提升为通用字段

冒泡要有意义，祖先得能接点击；但原 schema 里 `on_tap` 只挂在 Button / ListTile 上，容器（Row/Column/Card…）一律 `E1a` 拒绝——实测 `Row { on_tap: ... }` 直接被拒，等于冒泡这条路根本走不通。

改动：`on_tap` 移进 `common`（20 个组件都可点），Button/ListTile 里的重复定义删掉。

- `schema\lumen-schema.json` → 重新生成 `schema_gen.mbt`（fieldsTotal 288 → 306，二次生成 SHA 相同）
- 逐行闸门仍是 **62/63**（语料没有容器 `on_tap`，唯一失败仍是 E1a：Text 无 padding）
- 8 屏盒数不变（`on_tap` 不参与尺寸计算）

## 五、CR-004：语料里的动作名改成可执行动词

`05_dialog` 原本写 `on_tap: "do_delete"` / `"close_confirm"` —— 语义名，没有动词前缀。M1-D 之后这种写法**能点但不会执行**（`handled:false`），门禁专门钉住「不许瞎猜语义」。

为了让语料本身可点，把「取消 / 删除」都改成 `hide:confirm`（两个按钮的交互结果确实一样：关掉这个对话框）。`on_close` 与 `row1` 的 `close_confirm` 保持原样，作为「裸动作名不执行」的活样本。

## 六、判据与实测

| 编号 | 判据 | 实测 |
|---|---|---|
| D1 | 命中并执行 | 05_dialog 点「删除」→ `handler=ok`、`action=hide:confirm`、`handled=true`、`state=hidden=confirm`，盒子 8→4 |
| D2 | 状态递回不重复执行 | 用 `hidden=confirm` 再点同一点 → `handled=false`、state 不变 |
| D3 | 点空白不改状态 | `(5000,5000)` → `hit=false`、`handled=false`、`state=""` |
| D4 | 冒泡到祖先 | 按钮无 `on_tap`、Row 有 → `handler=acts`（A10） |
| D5 | 开关往返 | `toggle:panel` 点两次 → state 回到 `""`，面板盒回来（A11） |
| D6 | 裸动作名不被解释 | 8 屏逐屏点最深盒：凡 `handled=true` 的动作都必须匹配 `^(hide\|show\|toggle):` |
| D7 | 版本 | 产物 `1.3.0` == 契约 `1.3.0` |

`moon test` **55/55**、`cmd/api` **13/13**、`check_api.mjs` **RESULT OK**（8 段判定）、`check_tests.py` rc=0、`check_pages.py` errors=0、`paint_layout.py` 8/8 越界 0。

## 七、页面

`play.html` 点击 → `lumen_dispatch` → 用回包 `boxes` 重画、把 `handler/action/handled/state` 写进诊断区；`?tap=x,y` 可脚本复现一次点击。截图 `canvas_dispatch.png`：点「删除」后对话框整棵子树消失，只剩 4 盒，状态栏 `state=hidden=confirm`。

## 七·补 覆盖率暴露的两处空白

第一轮变更集覆盖率只有 **cΔ=0.60**（`show` 动词、藏父连藏子两条分支根本没用例）。
补 A12（`show` 恢复）与 A13（`hide` 父节点时子树整体消失）后 **cΔ=1.00**，`d=5.15`、`p=1.0`。
这条说明「用例数量」不等于「变更被覆盖」——覆盖率按变更集算才看得见空洞。

## 八、还没做（别当成已有）

- 状态只有「隐藏集合」一种。真实交互还要选中态、输入值、列表数据——那需要真正的状态模型，不是再加一个字符串键。
- 没有 `on_close` / `on_long_press` / 输入事件；`on_close` 仍是死字段。
- 没有动画（`enter/exit` 字段仍只被解析，不被播放）。
- 每次 `dispatch` 都从头重挂 + 全量重排（8 屏量级没事，大屏会有性能债）。

