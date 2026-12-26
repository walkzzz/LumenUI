# -*- coding: utf-8 -*-
"""§7 分阶段表补到 M2-Z（在 M2-K 行之后追加 15 行）。"""
import io
import os

ROOT = r"D:\forMoonbit365\LumenUI"
PATH = os.path.join(ROOT, "设计概要.md")

with io.open(PATH, "r", encoding="utf-8", newline="") as f:
    raw = f.read()
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")

if "| **M2-Z** |" in text:
    raise SystemExit("§7 表已有 M2-L…M2-Z，拒绝重复追加")

anchor = "第 19 段 19a–19f + `check_paint` 扩到四态 12 项 |\n"
if text.count(anchor) != 1:
    raise SystemExit("锚点不唯一：%d" % text.count(anchor))

rows = """| **M2-L** | `Checkbox`/`Switch` 画得出来但**点不动**：点一下 `handled=false`、`state=""`——比没画出来更糟 | `UiState` 第 5 段 `checked` + 第 6 段 `unknown`；`mark_view(sel, checked)` 成为**视图位唯一收口**；动词 `check`/`uncheck`/`togglecheck`；顺序 **blocker → toggle → on_tap**；未知段原样保留（保留 ≠ 校验） | `state=checked=cb` 覆盖声明、两跳往返、非开关恒 false；`moon test` 126、`cmd/api` 53；`gate.py` 补第 0 道 `build_js`——此前门禁读的是**上一次构建的残留产物** | 第 20 段 20a–20f |
| **M2-M** | `on_change` 写在 schema、被闸门收、被 `on_of` 读，却**没有任何代码执行它**；`enabled: false` 也只能写在声明上——「勾选同意 → 提交可用」在结构上无法表达 | `UiState` 第 6 段 `disabled`；`en` 的真相搬到 state（**缺段 = 全可用**，与 `checked` 缺段=全关相反，代价写进契约最强措辞）；顺序 **blocker → toggle → on_change → on_tap**；`on_change` 失败不回滚翻转 | 点带 `on_change` 的 Checkbox → `submit.en` true→false；schema 给 `Checkbox`/`Switch` 补 `enabled`（346→348）；变异 7/7 | 第 21 段 21a–21f；**E69**（自愈必须落在启动时）/ **E70**（门禁取不到对象必须自己报红） |
| **M2-N** | `ProgressBar.value` 是 `[0,100]` 的 `KInt`，闸门严查值域，**盒表里没有痕迹**——「收了没人读」的第五例 | `Box.prog` **千分比**（整数，不是浮点），由布局核算；`0` 是合法值，所以「没写」不能靠 `0` 表达 | API 1.16.0、盒字段 19、rules 30；`check_paint` 首次用**像素**断言补 canvas 侧缺口（0% / 40% / 100% 三段宽度） | 第 22 段；**E72**（不可达分支即未检验代码） |
| **M2-O** | `tone4`（`Primary/Neutral/Warning/Danger`）闸门严查、语料在用，**绘制层一个都不认**——`Badge` 永远红、`ProgressBar` 永远主色 | 四角色映射进两侧绘制层；**颜色角色由绘制层独占**，声明枚举不进绘制层（E76）；`schema` 的 `default` 必须有门禁断言，否则它只是注释（E75） | API 1.17.0、rules 32；23a–23j + **8 项**像素（三角色三色 + 槽恒灰 + Badge 缺省红） | 第 23 段 |
| **M2-P** | `Slider.value` 同样「收了没人读」；更深的坑是**两侧舍入分叉**：Pillow `round()`（银行家舍入）与 canvas `Math.round` 在「奇数宽 + .5 比例」差 1 像素，而语料宽度全偶数一直掩盖 | `Box.frac` 千分比；跨语言像素宽度一律**整数 half-up**（E79）；顺带删掉 `prog_of` 里 `if raw < 0` 那条**不可达分支** | API 1.18.0、盒字段 21；24a–24j + **35 项**像素（含 2 项跨语言分歧点） | 第 24 段；E79 |
| **M2-Q** | Slider 画得对但**拖不动**：宿主给了坐标与盒内位置，库里没有任何反解 | `UiState` 第 7 段 `drag`（`id:千分比`）；`with_drag` 反解「比例 → 刻度值 → `step` 吸附」；**最终 `frac` 允许不等于输入比例**（吸附必须可见，E81）；坐标折算分两段（E80） | API 1.19.0、rules 34；25a–25k；变异首跑 **8/8** | 第 25 段；E80 / E81 |
| **M2-R** | `ListTile` 只有一行、没有尾随：`subtitle`/`trailing` 写在语料里，盒表无 `sub`/`tr`，行高恒 48 | `Box.sub`/`Box.tr` 进盒；**行高 48/64 由布局核定**（不由组件猜）；动手前先做了一次「收了没人读」的**全量审计**——BLIND 清单由此成形 | API 1.20.0、盒字段 23；26a–26j + 3 项像素；MUT-6 MISS 暴露「判据容差/带区过松」这种**判据自身缺陷** | 第 26 段；**E83**（判据必须能区分目标实现与兜底实现） |
| **M2-S** | `Text.weight`/`Text.color` 闸门认、链路不认（第六例）；且 `color: Named("primary")` 与不写**渲染完全相同** | `Box.wt`/`Box.ink`；**语义色在库侧解析**，绘制层只吃具体值（E87）；`Named` 未知名不许静默等价于「没写」 | API 1.21.0、盒字段 25；27a–27j + 3 项像素；MUT-7 靶门绑在只渲 Pillow 的 `check_paint` 上 → E88 | 第 27 段；E87 / E88 |
| **M2-T** | `Image.fit`/`Image.radius` 同族（第七例）；`radius` 可复用既有字段，`fit` 必须新增 | `Box.fit`（三值枚举）＋ `radius` 直接复用；**变异体必须语义不同**——PIL 的 `rounded_rectangle` 自己钳 radius，绘制层不钳位画面一模一样 | API 1.22.0、盒字段 27、rules 37；28a–28j + 4 项像素；MUT-5 是**无效变异**（第三种 MISS 原因） | 第 28 段；**E90**（变异体必须语义不同） |
| **M2-U** | `align` 的九宫格**只落了一个轴**：写 `align: end` 子节点位置不变 | 两轴都生效，且**子节点 `alignment` 就近优先于容器 `align`**（N3 的延续）；不适用 E86（这是语义修正而不是补字段） | API 1.23.0；29a–29k；先红 **5 条**真断言（`0 != 90`、`20 != 110`）；MUT-9 又因**变异体写漏返回体**MISS | 第 29 段；**E91**（判据不许钉全局版本号与全局计数） |
| **M2-V** | 语义色只有一张散落的表：**能过闸门的名字 ≠ 真能解析的名字**，`Named("primary")` 与不写等价 | `palette()` 12 条**单一来源**；未知名不再静默；`Text.color` 走它 | API 1.24.0、rules 39；30a–30i；覆盖率 13/14 的唯一缺口按 **E92** 补用例（不删诊断）；变异 11/11 但**一条红因是产物没同步** | 第 30 段；E92 |
| **M2-W** | `Dialog.mask` 是**第九例**「闸门认、链路不认」：schema 与非 bool 都被严格校验，盒表 27 字段里却没有 `mask`，两个绘制后端也不知道有它 | 第 28 字段 `mask`；**绘制顺序进契约**（遮罩先铺、整屏只铺一次）；整屏级效果由「盒字段 + parent 链」决定（E93），**不许依赖盒表先序** | API 1.25.0、盒字段 28、rules 40；31a–31j + 像素；`05_dialog` 的画面**第一次因为新能力真的变了** | 第 31 段；E93 |
| **M2-X** | `Dialog.closable` 的叉：能画出来但**点不到**——`hit_test` 用 `depth` 近似「谁在最上面」，覆盖层上的点击落到后面被挡的行（2px 网格实测 **5232 点错**） | 叉做成**一个真盒**（不是绘制层的装饰）；`hit_test` 改成**命中顺序 = 绘制顺序**（E94）；明确**不加**第 29 个字段 | API 1.26.0、rules 42；32a–32k；盒数 96→97 让 E91 的 8 处反例一次清零；MUT-8 首轮 MISS（canvas 的 Close 分支画了没人验） | 第 32 段；E94 |
| **M2-Y** | `Card.radius` 可复用 `Box.radius`，`Card.elevation` 必须新增——但**两端机理不同**（canvas 原生 `shadowBlur` vs Pillow 高斯模糊），逐像素相等永远不可能 | 第 29 字段 `elev`；两端各自按**同一张参数换算表**翻译「高度」；判据只判**存在性 / 单调性 / 边界性**（E95），不判等值 | API 1.27.0、盒字段 29、rules 44；33a–33j + 7 项像素；变异 10 条里 **4 条 MISS**，各教一件事（取样太远、等价变异、判据不单调） | 第 33 段；E95 |
| **M2-Z** | `Tabs.count`/`Tabs.active` 是**第十二例**，且**语料零覆盖**（11 屏 0 个 `Tabs`，`09_tabs` 是 `Row` + 3 个 `Ghost Button` 手搭的）；顺带撞出真缺口：`count:2 + active:5` 两个值各自合法、合起来无意义，**`rej=0` 被放过** | 第 30/31 字段 `tabs`/`tab`（哨兵 `-1`，因为 `active: 0` 是合法值）；**新增错误码 `E3`（跨字段）** 与 `E1a/E1b/E1c` 同级、不下移绘制层钳位（E96）；等分用**边界式**（E97） | API 1.28.0、盒字段 31、rules 47；34a–34k + 7 项像素；变异 **13/13**；覆盖率 merged **0.9100**（首次破 0.91） | 第 34 段；E96 / E97 |
"""

text = text.replace(anchor, anchor + rows, 1)

if crlf:
    text = text.replace("\n", "\r\n")
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("ok types=%s lines=%d" % (crlf, text.count("\n")))
