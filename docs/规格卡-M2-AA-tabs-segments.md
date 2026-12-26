# 规格卡 M2-AA：`Tabs` 有「段」实体（API 1.29.0）

> 里程碑：M2-AA · 契约版本 1.28.0 → **1.29.0** · 上游欠账：M2-Z §13W.10 第 1、2 条
> 一句话：**`Tabs` 从叶子变容器，段 = 真子节点。**「第 N 段高亮」第一次有东西可以指着说。

---

## 1. 起点审计（先量，不先猜）

`.csiv/exp_maa.cjs` 在 API **1.28.0** 上实跑，六项结果：

| 测什么 | 实测 |
| :--- | :--- |
| `Tabs` 挂 2 个子 | `check` **rej=0**、`render` **rej=0**，盒表只有 `root` + `bar` 两盒，**两个子盒根本不存在** |
| 对照：同样两子挂 `Row` | `root` + `bar` + `t1` + `t2` 四盒，`t1@12,12 120x44`、`t2@132,12 120x44` |
| `Tabs` 单盒几何 | 不写 / `count:3` / `count:3,active:1` → **都是 `336×40`**（`count` 不改几何，M2-Z 已定） |
| 点 `Tabs` 的 `(280,30)` | `hit=false`——`Tabs` 不可点，也没有「第几段」可回 |
| `Tabs` 上写 `on_change` | `check` **rej=0**（`KBind` 收下），`dispatch` **不执行**（没有点击通路） |
| 11 屏语料 | 97 盒，`kind=Tabs` **0 个**；`09_tabs` 源码里 `Tabs` 出现 **0 次**（是 `Row` + 3 个 `Ghost Button` 手搭的） |

**这条起点比 M2-Z 记的更狠。** M2-Z 记的是「`Tabs` 收了 `count` 没人读」；实测是：

> **`Tabs` 收下子节点、不排、不报错、不下盒表——`rej=0` 而子彻底消失。**

写下的结构被静默吞掉，比「声明了没生效」更坏：前者连「有这个结构」都查不到。
这是「闸门认、链路不认」的**第十三例**，也是第一次出现在**结构层**（前十二例都在字段层）。

## 2. 为什么必须让「段」变成真盒

推一遍就知道没有别的解法：

1. 段要有文字。文字要画在某个位置。
2. `Box.label` 只能装一段文字、只有一个位置。
3. 所以 **N 段文字 = N 个盒**。
4. 盒表与节点一一对应（E 系列一直按这条验），所以 **N 个盒 = N 个节点**。
5. 节点只能是 `Tabs` 的子。→ **`Tabs` 必须是容器**。

绕开它的两条捷径都不成立：
- **把段名拼成一条字符串塞进 `label`，让绘制层按 `|` 切**：两侧各写一遍切分规则（E87 的反面），切错一个字节就两端不一样，且盒表里查不到「第 3 段在哪里」。
- **给 `Tabs` 派生 N 个合成盒（没有对应节点）**：盒数 ≠ 节点数，E 系列判据全部失效；且这 N 个盒的 id 从哪来（`bar#1`？）又是一套新规则。

## 3. 契约变更（1.28.0 → 1.29.0）

| 变更 | 内容 |
| :--- | :--- |
| `containers` | `Column, Row, Stack, ScrollView, Dialog, Card` → **加 `Tabs`** |
| `Tabs.count` | 语义收窄：**可选**；写了必须等于子节点数，不等 → **`E3`（跨字段）** |
| `Tabs.active` | 语义收窄为**初值**：写了 → 第 `active` 个子盒 `sel=true`；`state` 的 `selected=` 由 `mark_selected` 覆盖它（同父互斥已有） |
| `Box.tabs` | **段数 = 子节点数**（不再只来自声明）。无子 → `-1`（哨兵保留，E89） |
| `Box.tab` | `active` 的解析值；无子或无 `count` 且无 `active` → `-1` |
| 契约条数 | `dispatchRules` 不变（无新动词）；`renderShape.boxes` **31 字段不变**（段是节点，不是字段） |

**为什么一个盒字段都不加**：E86「补字段必须先证明不补就做不到」。这里不补就做得到——段是节点，节点自有盒，盒自有 `label` 与 `sel`。**加字段才是错的**（那会变成「段名在父盒里、几何在子盒里」的两处真相）。

## 4. 预置判据（八条，实现前全部先红）

| 编号 | 判据 | 先红形态（预期） |
| :--- | :--- | :--- |
| P1 | `Tabs` 挂 3 子 → 盒表 5 盒；三段宽度 `L(i+1)-L(i)`，且首尾相接、总和 = 内宽 | 盒表 2 盒（子消失） |
| P2 | `active: 1` → 第 1 个子盒 `sel=true`、其余 `false` | 无子盒可判 |
| P3 | `count: 2` 而子数 3 → `E3` 拒，诊断点名 `count` 与实际子数 | `rej=0` |
| P4 | 无子的 `Tabs` → `tabs=-1`、高仍是 40、不崩 | 今天是 40 高但不进容器分支（改后容易崩，要钉住） |
| P5 | 点第 2 段中心 → 命中第 2 个子（且 `handled=true`，若它有 `on_tap`） | `hit=false` |
| P6 | `Tabs` 滚出视口 → 父 `vis=false` 且**三个子也 `vis=false`**（裁剪沿 parent 链传播） | 无子盒 |
| P7 | 两侧像素：段边界线在 `x + w*i/n`；指示条落在第 `tab` 段 | pillow 侧画在单盒上（1.28.0 的口径） |
| P8 | `09_tabs` 改写后：3 个 `Button` 在盒表、可点、切面板后 `state` 往返一致 | 语料里 0 个 `Tabs` |

## 5. 布局口径（写死，两侧同一套）

1. **`Tabs` 高 = 40**，不受子撑高；宽满内容区（容器口径）。
2. **子高 = 40 − 4**：底部留 4px 给基线（2px）与指示条（2px），**指示条最后画也不被文字盖**。
3. **等分用边界式**（E97）：`L(i) = x0 + (inner_w * i) / n`，`R(i) = L(i+1)`。不许累加式——累加式只在 `inner_w % n ≠ 0` 时暴露。
4. **`pad` 只作用一次**：`x0 = x + pad`，`inner_w = w - 2*pad`。
5. **绘制顺序**：父（白底 + 底部基线 + 段分隔）→ 子（文字）→ **指示条**（`tab` 段底部 2px）。
   —— 指示条必须最后画：若子是 `Primary` 有底色，先画会被盖掉。
6. **缺省链**：`count` 不写 → 段数 = 子数；`active` 不写 → `tab = 0`（有子时）；无子 → 两者 `-1`。

## 6. 实现清单

| 文件 | 改动 |
| :--- | :--- |
| `schema/lumen-schema.json` | `containers` 加 `Tabs`；`Tabs.count`/`active` 的 `note` 改写；`version` → 1.29.0 |
| `tools/gen_schema.py` | 重跑生成 `schema_gen.mbt` |
| `probe/lumen-moon/layout.mbt` | `sizeof` 的 `h` 分支加 `Tabs`（固定 40）；子定位（等分 + 子高 40−4 + `sel` 派生）；`tabs_of` 改为「子数优先」；5 处盒复制点 |
| `probe/lumen-moon/check.mbt` | `E3` 扩展：`count` ≠ 子数 → 拒 |
| `probe/lumen-moon/corpus.mbt` | `09_tabs` 改写成真 `Tabs` + 3 `Ghost Button` |
| `assets/render/lumen_canvas.js` | `case 'Tabs'`：白底 + 基线 + 分隔；**指示条移到最后**（新增 `drawTabsBar` 事后层） |
| `tools/paint_layout.py` | 同上（pillow 侧同步） |
| `tools/check_api.mjs` | 第 35 段 35a–35k |
| `tools/check_paint.py` | 像素项：分隔线位置 + 指示条段位 |
| `probe/lumen-moon/m2aa_wbtest.mbt` | A165–A17x |
| `cmd/api/api.mbt` | `API_VERSION = "1.29.0"` |

## 7. 本轮**不**做（写清楚，不留暗账）

1. **`on_change` 仍不执行**：段的点击走子自己的 `on_tap`。`on_change` 要「点击后自动把新 active 写进 state」，这需要一个新动词（`tabto:`）与 active 的 state 段——排在 **M2-AB**。
2. **非容器挂子仍然静默丢弃**（`Text { parent_id: <Button> }` 之类）。`E1d`（非容器不许挂子）会一次性收口 D32，但它会动到已有语料与断言，单独一段做。
3. **段文字不自动省略号截断**：超长标签仍按 `Text` 的既有口径（不截断），窄段会溢出。样本缺，先记着。
4. **`Tabs` 的键盘/无障碍**：整个项目都没有，不在本段。
5. **窄段降级（D80）**：段宽 < ~24px 时段盒自身的 Ghost 描边糊成一片、`label` 溢出。
   降级要同时定三件事——阈值取多少、降成什么（不画描边 / 只画指示条 / 文字省略号）、
   两个后端各降一版且判它们降得一样（E87）。三件都需要样本与判据，单开一段做。
   本段只在验收图第 ⑧ 格如实标出「那不是分隔线」，不在这里假装解决。

## 8. 撞红与偏差（收口回填）

本段共八次撞红/纠错，四条进台账（D77–D80），四次当场修掉。逐条如下。

### 8.1 D77：`E3` 的第一条规则自己违反 P8（已修，已关闭）

M2-Z 立的「有 `active` 无 `count` → 拒」拿**跨行事实**做**单行判定**。`09_tabs` 一改成真
`Tabs { active: 0 }`（段是子节点，`count` 本来就不该写），`check_api` 的逐行闸门当场红成 **101/102**。

处置：撤掉该条。`active` 只跟**有效槽位数**比（有子 = 子数、无子 = `count`），两者都无时
`active` 是无意义声明、不拒、盒表给 `-1`。`m2z_wbtest.mbt` 的 A159 改写为
「A159 active 无 count 不拒（1.29.0 撤销，D77）」，断言 `rejected == 0`、无 `E3`、
且 `tabs == -1 && tab == -1`。

### 8.2 D78：起点缺陷本体（已修，已关闭）

`Tabs` 挂子 `rej=0` 而子盒不存在（见 §1）。修法即本段主体：`Tabs` 进 `containers`、
`tabs_of` 子数优先、结构层判 `count`/`active` 与子数一致、`09_tabs` 改写真 `Tabs` + 3 段。

### 8.3 判据自己错：`band_ink` 数不到三段文字

第一版按「暗像素（`sum < 330`）」数文字，全数出 0。实测：`tab_b` 有 1197 个
`PRIMARY(37,99,235)` 像素（`sum = 371`）、`tab_a` 的文字是 `SEL(79,70,229)`（`sum = 378`）——
Ghost 按钮的 label 是主色系、不是墨色。改为 `band_text` 判 `p[2]-p[0] > 80`。
**这是「判据自己错了，不是代码错了」的第 N 例。**

### 8.4 D79：MUT-10/11 首轮双双 MISS（部分修，open）

canvas 侧两条变异（指示条永远画第一段 / 铺满父盒）在两个门里都绿：`check_paint.py` 只渲 Pillow。
补 `check_api` **35k**（指示条压在 sel 段上，`x=248 w=224` 只一笔）、**35l**（分隔线贴段边界
`[248,472]`）、**35m**（有子路径的段宽抽稀：96 宽 8 段 7 条、32 段 0 条，用 `narrow(n,w)`
构造真段盒喂 `zDraw`）。脚本里 MUT-10/11 的 kinds 从 `['paint']` 改为 `['api','paint']`，重跑 13/13 CAUGHT。

**但记账不是像素**：矩形坐标对不对、画出来有没有被子盒底色盖住（MUT-4 那种），只有真截图能证明。
本条留 open。

### 8.5 双后端不一致：`build_viewer` 报 `09_tabs` 五个字段

`['root.h','tabs.kind','tabs.h','tabs.tabs','tabs.tab']`。根因：`moon test rc=2` 时 js 产物未重建。
修法：`moon build --target js --release` → `node _build/js/release/build/cmd/web/web.js > .csiv/js_screens.txt`
→ `python tools/build_viewer.py`，11 屏全 PASS。

### 8.6 34g 扩成五态

单行越界拒 / 单行无 `count` 不拒（D77 那条）/ 单行合法 / `count` ≠ 子数拒 / `active` ≥ 子数拒。

### 8.7 15d 断言改真源

`t.state` 由 `'hidden=panel_b,panel_c;selected=tab_a'` 改为 `'hidden=panel_b,panel_c'`
（语料不再写 `selected`），但 `boxes.filter(b => b.sel)` 仍必须 `'tab_a'` ——
**这是「`sel` 来自 `Tabs.active` 而不是 state」的正面证据**。

### 8.8 覆盖率反查：`c = 57/58` 逼出 A174

唯一没走到的行是 `check.mbt` 里 `active >= kids` 的 `diags.push`——判据写了、测试没走。
按 E92 补用例（不删诊断）：A174 断言 `rejected == 1`、`diags[0].code == "E3"`、`nodes.length() == 4`。
补完 `c = 58/58`，`moon test` 290 → **291**。**这是本轮唯一一个由度量反查出来、而不是由事故撞出来的缺口。**

### 8.9 偏差记录：本段改了一条 M2-Z 的用例与一条 M2-Z 的规则

- A159（M2-Z）：从「拒」改为「不拒」，理由见 8.1，**改写而不是删除**，注释里写明变更理由。
- `E3` 的「有 `active` 无 `count`」：从判据里撤掉，规则改成「`active` 与有效槽位数比」。
  这两处都在 `check_api` 34g 的五态里留了正面与反面的样本，避免「改规矩不留证据」。

## 9. 收口读数

| 指标 | 值 |
| :--- | :--- |
| `moon test` | 291/291（新增 A165–A174 十条） |
| `cmd/api` | 87/87 |
| `check_api` | 35 段 238 项 |
| `check_paint` | 76 项（新增 P70–P76 七项） |
| `gate.py` | 8 道全绿 |
| merged 覆盖率 | 1351/1481 = 0.9122 |
| 变更覆盖率 `c` | 1.0（58/58） |
| 变异 | 13/13 CAUGHT |
| `H` | 0.3478 healthy（`e` 仍被 D76 污染） |
| 台账 | 115 条 / 107 闭 / 8 开 |
