# -*- coding: utf-8 -*-
"""README：修正 M2-K 段尾数字块的归属（上一轮把 M2-L 的数塞在 M2-K 标题下），
并补 M2-L / M2-M 两段。"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\README.md"
s = io.open(P, encoding="utf-8").read()


def rep(old, new, label):
    global s
    if old not in s:
        print("MISS", label)
        return
    s = s.replace(old, new, 1)
    print("OK  ", label)


# 1) 数字块的归属：改成「截至 M2-L」，因为里面的数是 M2-L 的
rep("### 本段数字\n\n- `moon test` **126/126**、`cmd/api` **53/53**",
    "### 截至 M2-L 的数字（M2-K 段落当时没单列，这几行后来被后续段刷新过）\n\n- `moon test` **126/126**、`cmd/api` **53/53**",
    "数字块归属")

# 2) 过时的「还没做」：toggle 与 on_change 都已落地
rep("- **点一下翻转**：`dispatch` 对 `Checkbox`/`Switch` 仍 `handled=false`。要新增 state 第五段与动词\n"
    "  （`check`/`uncheck`/`togglecheck`），规划为 M2-L",
    "- ~~**点一下翻转**~~：已由 M2-L 落地（state 第五段 `checked` + 三动词 + 自动翻转）",
    "还没做：toggle")
rep("- **`on_change`** 的绑定执行、`Slider.value`、`ProgressBar` 的进度值、`tone4` 未接",
    "- ~~**`on_change`** 的绑定执行~~：已由 M2-M 落地（`Checkbox`/`Switch`，顺序 blocker→toggle→on_change→on_tap）；\n"
    "  `TextField.on_change` 仍未接（要穿 `lumen_input` 链路），`Slider.value`、`ProgressBar` 的进度值、`tone4` 也未接",
    "还没做：on_change")

# 3) 追加 M2-L 与 M2-M 两段
BLOCK = """
## M2-L 点一下真的会翻转（API 1.14.0）

M2-K 让开关**第一次有状态**，但只到首帧为止。M2-L 的病是「画出来点不动」：`dispatch` 点中
`Checkbox`/`Switch` 仍 `handled=false`，`state="checked=cb"` 被规范化吞掉且 `rejected=0`。

修法与 M2-G 的 `sel` 同构：**声明只是初值，state 是唯一真相**。`UiState` 加第五段 `checked`
（排在 `selected` 之后）+ 第六段 `unknown`；`init_checked(nodes)` 折声明；`mark_checked` 覆盖
`on_of`；`mark_view(boxes, sel, checked)` 成为视图位唯一收口。三个动词 `check`/`uncheck`/
`togglecheck`，点击走**自动翻转**（不需要写 `on_tap`：翻转是控件语义，不是页面动作）。
顺序 **blocker → toggle → on_tap**——M2-J 的 `enabled:false` 必须先吞掉这次点击。

未知段原样保留、不报错（**保留 ≠ 校验**，强诊断要改回包形状，留给后续段）。

两件流程事故换来两条纪律：① `check_api` 读的是构建产物 `assets/render/lumen_api.js`，
改源码不重建它看不见变异——已给 `gate.py` 加第 0 道 `build_js`；② 变异脚本恢复只从**内存原文**
写回（不写 `.bak`），且不许并发跑同一份源码。

## M2-M 一个控件改另一个控件（API 1.15.0）

M2-L 让开关点得动了，但点动之后什么也不发生：`on_change` 写在 schema 里、被闸门收了、
被 `on_of` 读了，**没有代码执行它**；`enabled: false` 也只能写在声明上，宿主改不了——
「勾选同意 → 提交可用」这条最普通的表单链路在结构上无法表达。

实验三条事实（`.csiv/exp_m2m.mjs` / `exp_m2m2.mjs`）：`[A]` 点带 `on_change` 的 Checkbox →
`state="checked=agree"` 而 `submit.en` 仍 `true`（`on_change` 等于没写）；`[B]` 手写 `enable:b2` →
`handled=false`（动词不存在、静默失败）；`[C+D]` 递回 `disabled=b`，没写 `enabled` 的按钮照样
`en=true` 且段被原样保留（`disabled` 段完全无效）。

- 落点：`UiState` 第六段 `disabled`（排在 `checked` 之后）+ 第七段 `unknown`；
  `init_disabled(nodes)` 折声明；`mark_view` 变**四参**；`mark_enabled` 覆盖 `enabled_of`
- schema：`Checkbox`/`Switch` 补 `enabled`（`fieldsTotal 346→348`，`tools/gen_schema.py` 幂等）。
  **不补就只能伪造**——实测不补时 `enabled: false` 被 E1a 整行拒，`disabled` 段根本立不起来
- 语义：`en` 的真相是 state 的 `disabled`；**缺段 = 全可用**（危险的默认，与 `checked` 缺段=全关相反）；
  非 `Button`/`Checkbox`/`Switch` 恒 `true`
- 为什么不能「缺段保持声明」：那样宿主永远无法把禁用的按钮**打开**，而「勾选同意 → 提交可用」
  正是本段唯一的业务价值。代价写进契约最强措辞，并由 A31（两条只差 state 的对照）显式钉住
- `on_change` 顺序 **blocker → toggle → on_change → on_tap**；**失败不回滚翻转**
  （翻转是控件语义，`on_change` 是附加副作用；宿主写错 id 不该让用户点了没反应）
- 门禁第 21 段：21a 控制变量（只改 `disabled` 段，差异键恰好 `en`）/ 21b 真执行 / 21c 禁用优先 /
  21d 副作用不漂移 / 21e 真语料零副作用 / 21f 版本与段序
- 变异 **7/7 CAUGHT**

### 两条判据是从事故里长出来的

- **E69 变异自愈必须落在启动时**：`finally` 只保护「正常返回/抛异常」。PowerShell 工具 10 分钟上限
  整体掐断进程时 `finally` 不跑，`init_disabled` 停在 `if false {`；下一个进程看到的是**看起来正常**
  的工作区，报 `[SKIP] 锚点未找到`，差一点把「MUT-3 根本没验证」记成「这处变异跑不了」。
  现在 `mut_m2m.py` 启动先 `selfheal()`（变异体在、原串不在 → 定点反向替换）；
  **不用 `git checkout`**，工作区有 370 行未提交改动，checkout 会一起丢掉。
- **E70 门禁取不到对象必须自己报红**：MUT-7 让 `enabled` 从 schema 消失 → E1a 整行拒 →
  `boxes.find(...)` 返回 `undefined` → `subB.x` 抛 `TypeError`，**红行数 0**；而变异脚本按 `rc != 0`
  记账，差一步就把「门禁崩了」记成「判据抓到了」。判据三态：绿 / 红 / **自身失效**，
  第三种必须落在红里——「失效」意味着这条不变式此刻没被验证，与「验证通过」等价危险。

### 本段数字

- `moon test` **152/152**、`cmd/api` **61/61**（`check_tests` 基线同步升到 152 / 61）
- `check_api` **21 段 RESULT OK**、`check_paint` **12 项红 0**、`gate.py` **8 道全绿**
- 11 屏 **96 盒、0 拒绝**，且 **0 个 `en=false`、0 个 `disabled` 段**（21e 钉住本段零副作用）
- 变异 **7/7 CAUGHT**（6 处由 `check_api` 抓、MUT-6 由 `moon test` 的 S27c 抓）
- 度量 `p=0.5` `c=0.98（49/50）` `d=4.91（69 条，沿用窗口）` `e=0.0（62/69 可判）`
  `τ=0.0178（29 样本）` → **`H=0.2737 healthy`**，`loopValue 0.5968`（62 闭 / 37 沉淀）

### 这一族还没做

- **`TextField.on_change`**：要穿 `lumen_input` 的受控链路（输入事件与点击事件是两条路）
- **`Slider.value` / `ProgressBar` 的进度值**：值要参与测量（改宽度），不只是标个字段
- **`Tabs.active`**：必须先让 `Tabs` 有「段」实体，等于改布局模型
- **`Dialog.on_close`**、`tone4` 接入、`sel × tone` / `disabled × selected` 的组合样式、
  `visible_when` 数据驱动可见性、密码「点眼睛看明文」、`Button.loading`
"""

s = s.rstrip("\n") + "\n" + BLOCK
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("done, len", len(s))
