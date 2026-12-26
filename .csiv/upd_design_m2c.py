#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 M2-C（受控输入 / API 1.6.0）写进设计概要.md。"""
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "设计概要.md"
s = p.read_text(encoding="utf-8")


def sub(a, b):
    global s
    assert a in s, a[:60]
    s = s.replace(a, b, 1)


# §4 引用编号
sub("复现清单见 §13。", "复现清单见 §14。")

# §5 加 ADR-008
sub("""| **ADR-007** | **滚动同样是视图属性**""",
    """| **ADR-007** | **滚动同样是视图属性**""")
sub("""一旦让偏移进布局，几何就不再是「一份界面一份几何」，内容高度还要回传，且未滚动的屏也要背滚动开销 |
""",
    """一旦让偏移进布局，几何就不再是「一份界面一份几何」，内容高度还要回传，且未滚动的屏也要背滚动开销 |
| **ADR-008** | **值与声明分离**：`TextField.value` 只是初始值，运行期真值只在状态串的 `value=` 段；渲染前 `with_values(nodes, values)` 把状态注入节点，布局核与绘制层都看不到「状态」 | 多一趟 O(n) 注入；宿主必须把 state 递回（ADR-005 的延续），忘传就回到初始值 | 一旦让组件自己存值，库就有了两个真相源：`lumen_render`（无状态）与 `lumen_dispatch`（有状态）会给出不同的界面，可回放性（`?state=` 分享链接）也一并失去 |
""")

# §6 协议演化：CR-006 + v4
sub("""| **CR-005**（M2-B） |""",
    """| **CR-005**（M2-B） |""")
sub("""**协议变更的纪律**""",
    """| **CR-006**（M2-C） | 新增 `TextField { value, placeholder, max_chars, on_change }`，`Text` 增 `text_from`；`fieldsTotal` 307→**324** | 契约里 20 个组件**没有任何输入类**，`01_login` 的「手机号/密码」是 `ListTile` + `on_tap: focus_phone`（未知动词 → `handled=false`）假装的——到要做输入才发现，说明前几轮的「组件齐全」是按文档抄的、没对契约核过 |
| **状态模型 v4**（M2-C） | 再加 `value=mail:a@lumen.dev,code:1234` 段（`:` 分 id 与值，空值不写）；`Box` 增 `ph`（显示的是占位符）；输入走新导出 `lumen_input`，**不进 `dispatch`** | 「用户填了什么」不是视图属性：它是格外的第四维，要回填/校验/提交。而它也不能走 `dispatch`——`dispatch` 的入参是坐标，输入没有坐标；`text` 是「输入之后的整串」，光标与 IME 归宿主 |

**协议变更的纪律**""")

# §7 推进表：M2-C 行
sub("""| **M2-B** | 列表一长就超出屏幕，藏/选都表达不了「滚」 | 状态串 v3 + `scrollto`/`scrollby` + `Box.vis`/`clip` + 第 10 屏；钳位在布局之后 | 10 屏 87 盒、`scroll=feed:68`、往返逐字段相同、`vis=false` 不命中不绘制 | E24–E28 |""",
    """| **M2-B** | 列表一长就超出屏幕，藏/选都表达不了「滚」 | 状态串 v3 + `scrollto`/`scrollby` + `Box.vis`/`clip` + 第 10 屏；钳位在布局之后 | 10 屏 87 盒、`scroll=feed:68`、往返逐字段相同、`vis=false` 不命中不绘制 | E24–E28 |
| **M2-C** | 「点得动」之后是「填得进」：状态串唯一空着的维度是值 | 状态串 v4 + `TextField`/`text_from`（CR-006）+ ADR-008 值与声明分离 + `lumen_input` + 第 11 屏；转义用 `~0`–`~4` 穿两层 URL | 11 屏 97 盒、`moon test` 89/89、`cmd/api` 38/38、真浏览器输入后 `state=value=bio:写代码的人` 且几何不动 | E30–E34 |""")

# §8 缺陷账：D17–D21
sub("""### 8.1 五条最值钱的教训""",
    """| D17 | 做输入时才发现「契约里没有输入组件」 | `lumen-schema.json` 20 个组件无输入类；`01_login` 的两行「手机号/密码」是 `ListTile` + `on_tap: focus_phone`，动词不存在 → `handled=false`，一直是**看着像输入框的假货** | CR-006 加 `TextField`；第 11 屏 `11_form` 专门验输入；`01_login` 迁移列为 M2-D 首项（会连带改 20+ 处基线，不混在本轮） |
| D18 | `lumen_input` 写好了，浏览器里却没有这个函数 | `moon.pkg` 的 `exports` 列表漏加函数名。**编译不报错、`moon test` 全绿**，只是 js 产物里没有该导出 | 导出表进 `check_api.mjs` 的必查清单（缺一个就 `RESULT FAIL`）；教训：`pub fn` ≠ 已导出 |
| D19 | 加第 11 屏后 `check_api` 报「屏数 10 ≠ 11」，看不出原因 | `tools\\regen_layouts.ps1` 把屏数写死 `1..10`，多出来那屏静默不落盘 | 改成「`layout <n>` 回 `error` 才停」的自适应循环，并打印 `total screens`；硬编码屏数的地方全扫一遍（`build_viewer` 10→11 同理） |
| D20 | 11g「转义穿状态」红，回读值尾巴少了 3 个字 | 用例拿 `bio`（`max_chars: 10`）去测 13 个码点的串，被**合法截断**——实现对、断言错 | 用例改成「刚好 10 个字且五个分隔符全带上」的 `a~;b,c:d=e`；顺带钉住口径「**先按码点截断、后转义**」 |
| D21 | 加了 `?type=` 参数后整页白板，`file://` 只报 `Script error.` | `const params` 声明在读取之后（TDZ）；跨源脚本异常被浏览器屏蔽成无信息的 `Script error.` | `play.html` 加全局 `error` 监听把异常贴进诊断框（白板不能让人猜）；用 `python -m http.server` 起本地 http 才读到真堆栈 `Cannot access 'params' before initialization` |

### 8.1 五条最值钱的教训""")

# 教训补第 6 条
sub("""5. **用例本身也会错**：D7 是用例前提错，D13 一半是采集流程错。红的时候先问「是不是我判据写错了」。""",
    """5. **用例本身也会错**：D7 是用例前提错，D13 一半是采集流程错，D20 也是（被合法截断当成 bug）。红的时候先问「是不是我判据写错了」。
6. **「能编译、测试全绿」不等于「能在真环境里用」**：D18（导出漏登记）和 D21（TDZ + 异常被屏蔽）都是单测覆盖不到的，
   只有真在浏览器里点一下才现形。所以每段都要留一条「真浏览器证据」，不能只有 `moon test` 的数字。""")

# §9 门禁矩阵
sub("""| `moon test`（78）+ `moon test -p cmd/api`（31） | 协议/布局/交互/导出契约 | — |""",
    """| `moon test`（89）+ `moon test -p cmd/api`（38） | 协议/布局/交互/导出契约 | — |""")
sub("""| `node tools\\check_api.mjs` | 10 段：版本协商、10 屏逐字段一致（含 `vis`/`clip`）、逐行闸门 87/88、负例、命中、dispatch、选中态、原子、v1 兼容、**滚动**（钳位/裁剪/往返/非法目标） | 契约改 9.9.9 → `RESULT FAIL`、`rc=2`；`tab_a` 漏 `show` → 「往返不可逆」 |""",
    """| `node tools\\check_api.mjs` | 11 段：版本协商、11 屏逐字段一致（含 `vis`/`clip`/`ph`）、逐行闸门 97/98、负例、命中、dispatch、选中态、原子、v1 兼容、滚动（钳位/裁剪/往返/非法目标）、**受控输入 11a–11h** | 契约改 9.9.9 → `RESULT FAIL`、`rc=2`；`tab_a` 漏 `show` → 「往返不可逆」；`exports` 漏 `lumen_input` → 「缺导出」 |""")

# §11 诚实边界：交互与视觉补 M2-C 实况
sub("""| 交互 | 状态里没有输入值、滚动位置、悬停；`select` 只有单值没有多选集合；`on_close`/长按/输入事件无执行器；`enter/exit` 动画只解析不播放 |""",
    """| 交互 | 输入值是**有**了（v4 `value` + `lumen_input`），但只有单行文本：**光标位置、选区、IME 组字中间态都不在库里**（`text` 是输入之后的整串，光标/IME 归宿主，库不画假光标）；多行/富文本/密码掩码/校验规则未做。悬停仍无。`select` 只有单值没有多选集合；`on_close`/长按无执行器；`enter/exit` 动画只解析不播放 |""")

# §12.1 结尾 → 新增 §13
sub("""## 13. 附录

### 13.1 文件地图""",
    """## 13. M2-C 已落地：受控输入（API 1.6.0）

选它的理由（§12.1 预判）兑现了两条、修正了一条：

1. **「值」确实是第四维**：`hidden`/`selected`/`scroll` 是视图属性，`value` 不是。它要回填、校验、提交，
   所以它没有做成 `dispatch` 的一个动词，而是独立导出 `lumen_input(source, state, target, text)`。
2. **输入默认不重排**：`TextField` 的值只改 `label`，不改 `x/y/w/h`。唯一例外是声明了 `text_from` 的 `Text`——
   回显才允许几何跟着字数走（`echo` 20→247px）。这和 `sel`/`scroll` 是同一条原则：**视图属性不动布局**。
3. **修正预判**：原计划「`on_change` 与新动词 `set`」。实测下来 `set` 没有意义——
   输入不是「点出来的」，不需要坐标，也不需要动作串去驱动；`on_change` 保留为**输入成功后执行的动作**，
   失败则整次输入回滚（原子性），这样「输入 → 联动隐藏/滚动」照样能做，而库不必知道光标。

真正逼出来的问题是**转义**，比预想的深一层：

- 状态串整条会被宿主塞进 URL（`play.html?state=…`）。用百分号编码会把 `%3B` 变成 `;`——**URL 解码后又变回分隔符**，
  两层转义互相拆台。改用 `~0 ~1 ~2 ~3 ~4`：`~` 不参与 URL 转义，能原样穿过两层。
- **先按码点截断、后转义**。`max_chars` 判的是用户看到的字数；若先转义，一个 `;` 会占掉 2 个字的位置（D20 顺带钉住）。
- 解码容错：不认识的 `~X` 与结尾孤立 `~` 原样保留——脏输入不炸也不吞字（S05 用例）。

`max_chars` 按**码点**而非 UTF-16 码元截：MoonBit 的 `String` 是 UTF-16，按码元切会把 emoji 切成半个代理对。
12 个 `👍` 截到 10 个是对的，截到 5 个（=10 码元）就是错的，E32 专门钉这一条。

### 13.1 下一处必然出问题的地方（M2-D 的候选）

1. **`01_login` 的假输入框**（D17 欠账）：两行 `ListTile` 得迁到 `TextField`，会连带改 20+ 处基线数字——
   所以要单独一段做，混在 M2-C 里会让「输入」这件事的 diff 看不清。
2. **焦点与光标**：现在点哪个框都「能输入」，但没有焦点环、没有光标、没有 `Tab` 顺序。
   焦点是真状态（和第 4 维一样会回放），大概率又要一段。
3. **全量重排的债**（M2-B 记下、仍未还）：每次 `dispatch`/`input` 全量重挂 + 全量重排 + 全量平移。
   11 屏 97 盒量级无感，长列表是明确的成本。

---

## 14. 附录

### 14.1 文件地图""")

sub("""| `schema\\lumen-schema.json` | 字段契约唯一事实源（20 组件 / 306 字段，`on_tap` 在 `common`） |
| `schema\\api-contract.json` | 接口契约：`apiVersion 1.4.0`、7 个导出、`renderShape`（含 `sel`）、8 条 `dispatchRules`、`hitRules` |
| `probe\\lumen-moon\\` | MoonBit 实现：`parse/check/layout/event/render/corpus/report` + `cmd\\{main,web,api}` |
| `probe\\lumen-moon\\cmd\\api\\api.mbt` | 7 个导出：`lumen_version/render/layout/check/corpus/hittest/dispatch` |""",
    """| `schema\\lumen-schema.json` | 字段契约唯一事实源（**21 组件 / 324 字段**，`on_tap` 在 `common`，`TextField` 与 `Text.text_from` 为 CR-006 新增） |
| `schema\\api-contract.json` | 接口契约：`apiVersion 1.6.0`、**8 个导出**、`renderShape`（含 `sel`/`vis`/`clip`/`ph`）、18 条 `dispatchRules`、`inputShape`/`inputRules`、`hitRules` |
| `probe\\lumen-moon\\` | MoonBit 实现：`parse/check/layout/scroll/input/event/render/corpus/report` + `cmd\\{main,web,api}` |
| `probe\\lumen-moon\\cmd\\api\\api.mbt` | 8 个导出：`lumen_version/render/layout/check/corpus/hittest/dispatch/input` |""")

sub("""moon test                                        # 78/78
moon test -p walkzzz/lumen-moon/cmd/api          # 31/31（foreign_library 包必须显式 -p）""",
    """moon test                                        # 89/89
moon test -p walkzzz/lumen-moon/cmd/api          # 38/38（foreign_library 包必须显式 -p）""")

sub("""43ee360 M2-B 滚动视口与裁剪（state v3 + vis/clip + 10_feed + CR-005）
```""",
    """43ee360 M2-B 滚动视口与裁剪（state v3 + vis/clip + 10_feed + CR-005）
686974e chore M2-B 度量与复盘收尾
d8d6557 docs  设计概要（341 行 13 节）
```""")

p.write_text(s, encoding="utf-8", newline="\n")
print("设计概要 已更新")
