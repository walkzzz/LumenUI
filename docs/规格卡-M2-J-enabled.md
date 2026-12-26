# 规格卡 M2-J：`Button.enabled` —— 禁用的按钮必须真的不能点

- 版本：v1（2026-12-26）
- 阶段：M2-J（API 1.11.0 → 1.12.0）
- 上游事实：`.csiv/exp_m2j.mjs` 四项实测（下方 §1 原文照录）

---

## 1. 现象：`enabled` 是「声明了、闸门收了、一个使用者都没有」

`schema/lumen-schema.json` 的 `Button` 有四个字段：`label` / `variant` / `enabled` / `loading`。
`enabled` 是 `KBool`，闸门会校验「必须是 true/false」，写错整行被拒——**所以它看起来是生效的**。

实测（`.csiv/exp_m2j.mjs`，原样输出）：

```
=== 一、点击后的可观察结果 ===
enabled: false  点中=true handler="del" handled=true  state="hidden=tip"
enabled: true   点中=true handler="del" handled=true  state="hidden=tip"
不写             点中=true handler="del" handled=true  state="hidden=tip"
loading: true   点中=true handler="del" handled=true  state="hidden=tip"

=== 二、盒表里有 enabled 痕迹吗 ===
盒的全部字段： id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec,tone
含 enabled/en 字样的字段： parent
```

四条事实：

1. `enabled: false` 的按钮**照样执行动作**（`handled=true`、`state=hidden=tip`），与 `true`、与不写**完全无差**；
2. 盒表里**没有任何 `enabled` 痕迹**，绘制层无从灰化；
3. `enabled:false` 与 `true` 的盒 JSON **逐字节相同**——视觉无别；
4. **最严重的一条**：父节点有 `on_tap` 时，点禁用子按钮 → handler **冒到父**：

```
点禁用按钮 → 点中=true id=del handler="card" handled=true state="hidden=tip"
```

禁用的「删除」按钮不仅自己没被禁用，还变成「点它就点了父卡片」的陷阱。

## 2. 为什么必须收口

`enabled` 与 `tone`（M2-H）、`selected`（M2-I）不是同一类问题：

| | 症状 | 后果 |
| --- | --- | --- |
| `tone`（D26） | 有人写、没人搬 | **看起来**不对（危险按钮是蓝的） |
| `selected`（M2-I） | 两个入口两个答案 | **首帧**不对（点一下自己会好） |
| `enabled`（本段） | 声明了、没有任何使用者 | **行为**不对，而且**越用越危险**：禁用态本来的用途是「提交中/无权限/前置条件不满足」，这些场景下按钮一旦能被点，就会真的提交、真的删除 |

而且第 4 条事实让问题升级：不是「按钮自己没被禁用」，是「点它等于点父容器」。
宿主把整个卡片做成可点（`Card{on_tap}`）是常见写法，里面放一个禁用的删除按钮更是常见写法——
两者组合就是一个**误触即删**的结构。

## 3. 目标

1. `Box` 增加 `en : Bool`，由 `enabled_of(node)` 派生：**只有 Button 读 `enabled`**，不写或写 `true` → `true`，写 `false` → `false`；非 Button 恒 `true`。
2. `layout_json` 每个盒吐 `,"en":true|false`（与 `tone` 同样一律吐，不做「非 Button 就不吐」）。
3. 命中链上（叶到根）**遇到第一个 `en == false` 的盒即停**，**不冒泡给祖先**：
   - `hit=true`、`id`/`kind` 为被拦下的那个盒；
   - `handler=""`、`action=""`——**没执行就是没执行**，不许报成「它处理了」；
   - `handled=false`；
   - **新增 `blocked=true`**，与「点中但没有动作的元素」区分开。
4. `Dispatch` 增加 `blocked : Bool`；未命中 / 命中了但没人接 / 正常执行 三种情况 `blocked=false`。
5. 绘制层按 `en=false` 灰化（两份后端同一张规则）。
6. 契约 `apiVersion` 1.11.0 → **1.12.0**。

## 4. 非目标

1. **不做 `loading`**。它与 `enabled` 同族，但语义不同（提交中：要显示进度、要保持几何、通常也吞点击）。
   本段只在规格与诚实边界里记下，不假装一起解决。
2. **不做「禁用要连带子孙」**。规格卡初稿写「`Button` 是叶子（`containers` 不含它），不存在子孙」——
   **实测推翻了这句**：往 `Button` 里挂 `Text`，`rejected=0`、无任何诊断（`.csiv/exp_m2j_gate.mjs`）。
   `containers` 不含 Button 只影响布局语义，闸门并没有拦「Button 下面有子」。
   所以这不是空问题，但本段仍不做连带禁用：**Button 能挂子本身就是闸门缺口（另记 D32）**，
   一段里同时改两件事会让判据互相干扰。本段只让**被点中的那个盒**自己禁用生效。
3. **不改 `on_tap` 的归属口径**（它仍在 `common`，所有组件都能写）。只让「可禁用」这件事专属于 Button。
4. **不做禁用原因的提示**（`disabled_hint`、tooltip）。灰化 + 不可点是本段全部。
5. **不禁止 `enabled` 写在非 Button 上**——闸门现在就不管（`enabled` 不在 `common`，写在 `Text` 上会被 E1a 未知字段拒，实测确认）。这条是「本来就不用做」，不是「留个口子」。

## 5. 测试清单（先红后绿）

| 编号 | 层 | 断言 | 预期红灯 |
|---|---|---|---|
| S23 | 白盒（布局） | `enabled_of` 三态：`false`→false、`true`→true、不写→true；非 Button（Text/Column）恒 true；`copy_box`/`with_view` 两处复制不丢 `en` | 红（`Box` 没有 `en` 字段，编译期就该红） |
| S24 | 白盒（事件） | 点禁用按钮 → `hit=true`、`handled=false`、`blocked=true`、`handler=""`、`state` 不变；点可用按钮 → `blocked=false`、`handled=true` | 红 |
| A21 | API | 父 `Card{on_tap}` 内放禁用按钮，点它 → `blocked=true`、**父动作不执行**（`state` 不变） | 红（现在冒到父并执行） |
| 门禁 | `check_api.mjs` 第 18 段 | 18a 禁用不执行 / 18b 不写与 true 等价 / 18c 不冒泡 / 18d 盒表有 `en` 且非 Button 恒 true / 18e 真语料无副作用 | — |

## 6. 风险与回退

- **风险**：把「遇到 `en=false` 就停」实现成「跳过它继续往上找」，会退化成第 4 条事实（冒到父），
  而且**看起来是修了**（禁用按钮自己不执行了）。判据 18c 专门抓这个。
- **风险**：`Box` 加字段会碰两处复制（`copy_box` 平移、`with_view` 落 `vis`/`clip`）。
  M2-H 的教训：漏一处就是「滚动后禁用按钮又能点了」。判据 18d + 构造语料覆盖。
- **风险**：11 屏语料**一处 `enabled` 都没写**，所以真语料判据**测不出任何东西**（这是 M2-H D28 的原样重演）。
  18e 只能证明「没副作用」，不能证明「功能对」；功能靠 S23/S24/A21 的构造语料。
- 回退方式：删 `Box.en` 与 `dispatch` 里那一段（`blocked` 恒 false），其余不动。

## 7. 诚实边界

- **`en` 对非 Button 无语义**，但 `bool` 没法表达「无」。所以一律吐 `true`，绘制层不许因为 `en=true` 就以为
  「这个组件支持禁用」——**支持禁用的只有 Button**，写进契约。
- **拦不住宿主绕过**：宿主自己拿盒表画，不调 `lumen_dispatch`，那禁用与否由宿主决定。库只保证
  「走 `dispatch` 就拦得住」。
- **`loading` 未做**：`loading: true` 的按钮现在仍然可点、仍然执行（实验第 4 行）。这是明知的口子，
  写在这里而不是假装没有。
- **不校验 `enabled` 只出现在 Button 上**：`enabled` 不在 `common`，写在 `Text` 上会被 E1a 拒（实测
  `E1a:Text 无字段 \`enabled\``）、写 `"no"` 被 E1b 拒——这条是闸门已经做到的，不是本段的功劳。
- **`Button` 可以挂子（新发现，D32）**：实测 `Text{parent_id: "b"}` 挂在 Button 下 `rejected=0`。
  `containers` 不含 Button 只影响布局语义，闸门不拦。所以「禁用一个按钮，它下面的子还活着」是真实存在的
  组合，本段**明确不处理**——见 §4.2 的理由。这条记进台账与诚实边界，不假装 Button 是叶子。
- **`en` 的默认值对绘制层是陷阱**：非 Button 恒 `true`，所以绘制层不能靠 `en` 判断「这个组件支持禁用」。
  想画「禁用样式」必须先看 `kind == "Button"`。

## 8. 实测结果

### 8.1 落点（改了什么）

| 文件 | 改动 |
| --- | --- |
| `probe/lumen-moon/layout.mbt` | 新增 `fn enabled_of(node)`（只看 Button、`!= "false"` 即 true、非 Button 恒 true）；`Box` 加 `en : Bool`；构造处 `en: enabled_of(node)`；`layout_json` 末位吐 `,"en"`；`mark_selected` 重建处补 `en: b.en` |
| `probe/lumen-moon/scroll.mbt` | `copy_box` 与 `with_view` 各补 `en: b.en`（不补就会在滚动后丢掉禁用态） |
| `probe/lumen-moon/event.mbt` | `Dispatch` 加 `blocked : Bool`；`dispatch` 的 `Some(h)` 分支在 `find_handler` **之前**做「命中链叶到根扫第一个 `!b.en`」，命中则就地构造 blocked 派发并 `return`：`hit=true`、`id`=blocker、`kind`=它、`handler`/`action` 空串、`handled=false`、`state` 逐字节不变 |
| `probe/lumen-moon/cmd/api/api.mbt` | `lumen_dispatch` 回包吐 `,"blocked"`；`API_VERSION` 升 `1.12.0` |
| `schema/api-contract.json` | `apiVersion` 1.12.0、`boxes` 末位加 `en`、`dispatchShape` 8→9 字段（`handled` 后插 `blocked`）、`note` 重写 |
| `assets/render/lumen_canvas.js` | 加 `DIS_BG/DIS_INK/DIS_LINE`；Button 分支最前加 `if (b.en === false) {…return;}` |
| `tools/paint_layout.py` | 同上（`en is False` 早返回），并把 `DANGER` 那行被误删的换行修回 |
| `probe/lumen-moon/corpus.mbt` + `screens_lumen/04_settings.lumen` | `Text{padding:16}` → `Row{padding:16}` + 内嵌 `Text`（见 8.6，这是修缺陷不是放宽） |

### 8.2 为什么升 1.12.0

两处破坏性变更：`boxes` 末位多一个字段、`dispatchShape` 中间插一个字段。任何按字段下标解包回包的宿主都会错位，
所以必须升 minor。`en` 对非 Button 恒 `true`、`blocked` 在未命中/正常执行时恒 `false`，旧宿主读不到这两个字段也能工作。

### 8.3 先红后绿（不挑肥拣瘦）

首轮 12 条新判据里 3 条走过红灯，按「判据红过就算红」计入 `p=9/12=0.75`：

| 判据 | 首轮 | 谁的问题 |
| --- | --- | --- |
| A21 | `2 != 1` | **我的**：数回包里 `"en":false` 出现次数，而回包合法地同时含派发结果与整份盒表（E55 第四次） |
| 18c | 抛异常：`Cannot read properties of undefined` | **我的**：语料把声明侧字段写成 `tone`（内部画法字段），被 E1a 整行拒——与 M2-I 的 S22 同一坑第二次 |
| 18e | `rejectedScreens=1` | **真缺陷**：`04_settings` 第 3 行长期被 E1a 拒（见 8.6）。不是本段引入的，但判据红了就算红 |

修完：`moon test` 122/122、`moon test -p cmd/api` 51/51。

### 8.4 门禁（第 18 段 18a–18e）

    PASS 18a 禁用不执行：点 sub → hit=true blocked=true handled=false，state 原样未变
    PASS 18b 不写 ≡ true：两者都 handled=true/blocked=false/state=hidden=tip，盒 en 都 true
    PASS 18c 不冒泡：点禁用 del（父 card 有 on_tap）→ blocked@del，父 card 动作未执行
    PASS 18d en 口径：Column/Text 恒 true，Button 才读 enabled，回包 boxes 同步带 en
    PASS 18e 真语料无副作用：11 屏 0 拒绝、合计 96 盒、无一个 en=false

18b 是**反向判据**：只测「禁得住」会漏掉「把一切都禁掉」这种收过头。18e 同理钉真语料。

### 8.5 变异检验：4 处全 CAUGHT

`python .csiv\mut_m2j.py`：

| 变异 | 结果 | 被谁抓住 |
| --- | --- | --- |
| MUT-1 去掉 `!b.en` 判断 | CAUGHT | A21 / S24 |
| MUT-2 ★遇禁用不挡、继续往上冒泡 | CAUGHT | A21 / S24，**并用 `.csiv\verify_mut2.py` 单点复验**：18c 报出 `["del",false,true,"card","hidden=cardtip"]`——`handler=card`、父动作真的执行了 |
| MUT-3 `enabled_of` 恒 true | CAUGHT | A21 / S23 |
| MUT-4 `copy_box` 的 `en` 写成常量 | CAUGHT | S23b |

MUT-2 单独复验的理由：MUT-1 与 MUT-2 的失败输出一模一样（都让 A21/S24 红），如果只看那张表，就无法区分
「18c 真的在拦冒泡」还是「18c 只是被 S24 带着一起红」。复验证明 18c 自己会红，而且红得精确到 `handler=card`。

### 8.6 顺带修掉的真缺陷（D33，本段最值钱）

第 18e 段上线首日就抓到：`04_settings` 第 3 行 `Text{…, padding: 16}` 每天被 E1a 拒，而**三处口径都把它当成了基线**：

- 门禁第 4 段逐屏比 js/native 一致 —— 两边都少同一行，一致得完美；
- 逐行统计 `100/101` 被写成「与 P8 一致」；
- `T09` 的注释直接写「失败行数仍应停在 1（E1a Text 无 padding）」，`assert_true(bad <= 4)`。

修法是修语料（`padding` 交给 `Row` 容器承载），并把三处判据全部改成「为 0」：`102/102`、`bad == 0`、`rejectedScreens == 0`。
盒数 94 → 96（补回被丢的 `Text` +1、新增承载 padding 的 `Row` +1）。

### 8.7 绘制层两侧同表（第 7 道门禁）

禁用是**优先级判断**（压在 tone 分派之前），只改一侧就会静默漂移：JS 灰了、Pillow 还红着，而两侧各自的用例都是绿的。
所以新增 `tools\check_paint.py`：同一份盒表、读 Pillow 画出来的**像素**。

    PASS 可用 Danger 仍是红底
    PASS 禁用 Danger 是灰底
    PASS 禁用 Danger 不再是红
    PASS 可用 Primary 仍是蓝底
    PASS 禁用 Primary 是灰底
    TOTAL 5 项，红 0；dan_off 底色=(241, 245, 249) pri_off 底色=(241, 245, 249)

### 8.8 视觉验收

`assets\render\enabled_accept.png`（1180×860）：左栏四种 tone × 可用/禁用（禁用的「删除」不再是红的），
右栏卡片内一个禁用的「删除订单」，页脚机读证据：

    点禁用删除  hit=true id=del blocked=true handled=false handler="" action="" state=""

### 8.9 度量与台账

`p=0.75`、`c=1.0`（15/15 可测行）、`d=5.8`（沿用上期：台账无 `at` 字段，统计窗口不可定）、
`e=0.0`（50/58 已标阶段，覆盖 86.2%）、`τ=0.0221h`（21 个 major+ 样本）、`tfb`/`f` 缺 → `H=0.3061`、`band=healthy`、
`weightRenormalized=true`；`--verify-history` 4 条全部可复算。

台账 58 条、closed 51 / open 7。本段新登 3 条（D33 major SETUP、D32 major GATE、A21 minor VERIFY 已闭）、
关闭 2 条（D33 与 A21 那条）。

