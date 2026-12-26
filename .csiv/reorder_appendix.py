# -*- coding: utf-8 -*-
"""一次做完三件事：
1) 把「§14 附录 + 13.2 + 13.3」整块从 §13J 之后挪到全文末尾（编号改 14.x）；
2) 把 13K/13L/13M 的三级标题提成二级，并按时间顺序接在 13J 之后；
3) 提交序列补到 M2-Z，并在附录末尾新增 14.4 契约演化全表。
幂等：已重排过（14.4 存在）则拒绝执行。
"""
import io
import os

ROOT = r"D:\forMoonbit365\LumenUI"
PATH = os.path.join(ROOT, "设计概要.md")

with io.open(PATH, "r", encoding="utf-8", newline="") as f:
    raw = f.read()
crlf = "\r\n" in raw
t = raw.replace("\r\n", "\n")

if "### 14.4 契约演化全表" in t:
    raise SystemExit("已重排过（14.4 存在），拒绝重复执行")

i14 = t.index("\n## 14. 附录")
iK = t.index("\n### 13K M2-N")
appendix = t[i14:iK]
rest = t[:i14].rstrip("\n") + "\n\n---\n" + t[iK:]

# --- 1) 13K/13L/13M 提级 ---
for k in ("13K M2-N", "13L M2-O", "13M M2-P"):
    rest = rest.replace("\n### " + k, "\n## " + k, 1)

# --- 2) 附录内编号 13.2 / 13.3 -> 14.2 / 14.3 ---
appendix = appendix.replace("### 13.2 复现", "### 14.2 复现", 1)
appendix = appendix.replace("### 13.3 提交序列", "### 14.3 提交序列", 1)

# --- 3) 提交序列补全：替换占位的「（下一提交）M2-L ...」两行 ---
old_tail = "（下一提交）M2-L checked 段与点击翻转（state 第五段 + 三动词 + 未知段保留，API 1.14.0；门禁第 20 段 20a-20f；\n            gate.py 补第 0 道 build_js；变异检验改隔离副本 + 内存恢复；E63–E67）\n"
if appendix.count(old_tail) != 1:
    raise SystemExit("提交序列占位行没找到（%d）" % appendix.count(old_tail))

new_tail = """63471b5 M2-K Checkbox.checked / Switch.on（组件第一次有状态，API 1.13.0；门禁第 19 段 19a-19f；
            第 7 道 check_paint 扩到四态 12 项；E59–E62）
622f8f2 M2-L checked 段与点击翻转（state 第五段 + 三动词 + 未知段保留，API 1.14.0；门禁第 20 段 20a-20f；
            gate.py 补第 0 道 build_js；变异检验改隔离副本 + 内存恢复；E63–E67）
b42c22b chore M2-L 收口补完（实采覆盖率、补登并关闭台账、按实测刷新度量）
a92a025 M2-M on_change 执行 + enabled 变成状态（state 第六段 disabled，API 1.15.0；门禁第 21 段 21a-21f；
            E69 变异自愈落在启动时 / E70 门禁取不到对象必须自己报红）
9d4e07b M2-N ProgressBar.value 真参与绘制（Box.prog 千分比，API 1.16.0；门禁第 22 段 + 像素 5 项；E72）
20a0754 M2-O tone4 真上色（四角色进绘制层，API 1.17.0；门禁第 23 段 + 像素 8 项；E75/E76）
c4b1f34 M2-P Slider.value 真参与绘制（Box.frac 千分比，API 1.18.0；门禁第 24 段 + 像素 35 项；E79）
1c6e581 M2-Q Slider 拖动（drag 段 → 比例反解 + step 吸附，API 1.19.0；门禁第 25 段；E80/E81）
93f6470 M2-R ListTile 副行与尾随（Box.sub/tr + 行高 48/64 由布局核定，API 1.20.0；门禁第 26 段 + 像素 3 项；E83）
c5dbdcc M2-S Text.weight / Text.color（Box.wt/ink，API 1.21.0；门禁第 27 段 + 像素 3 项；E87/E88）
53234c0 M2-T Image.fit / Image.radius（Box.fit + 复用 radius，API 1.22.0；门禁第 28 段 + 像素 4 项；E90）
ea95123 M2-U Row/Column 的 align 两轴都生效（API 1.23.0；门禁第 29 段；E91）
0974055 M2-V 语义色板 12 名 + 未知名不再静默（API 1.24.0；门禁第 30 段；E92）
c3cb8e6 docs  移植到 Rust/C++ 列入后期规划（触发条件 + 阶段 0 实测 + Alma 换栈教训）
7cd3600 M2-W Dialog.mask 整屏遮罩（第 28 字段 mask，绘制顺序第一次进契约，API 1.25.0；门禁第 31 段；E93）
bd73a57 M2-X Dialog.closable 的叉 + 命中顺序 = 绘制顺序（API 1.26.0；门禁第 32 段；E94）
73a5ecb M2-Y 起点：Card.radius / Card.elevation 是第十一例，规格卡与实验先入库
472eedb M2-Y Card.radius 复用 + Card.elevation 第 29 字段 elev（API 1.27.0；门禁第 33 段 + 像素 7 项；E95）
39df90a M2-Z Tabs.count 分槽位 + Tabs.active 点亮（第 30/31 字段 + E3 跨字段错误码，API 1.28.0；
            门禁第 34 段 34a-34k + 像素 7 项；变异 13/13；覆盖率 0.9100；E96/E97）
"""
appendix = appendix.replace(old_tail, new_tail, 1)

# --- 4) 新增 14.4 契约演化全表（插在 14.3 的两段说明之后、结尾分隔线之前）---
sec144 = """
### 14.4 契约演化全表（M1-B → M2-Z，逐提交实测）

这张表不是回忆，是逐个提交跑 `git show <commit>:schema/api-contract.json` 读出来的
`apiVersion` / `renderShape.boxes` 字段数 / `dispatchRules` 条数。**它是「所有版本」的骨架**：
盒字段什么时候加、加在第几位，规则什么时候多一条，一目了然。

| 提交 | 版本 | API | 盒字段 | 规则 | 这一步在契约上做了什么 |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `2a4127b` | M1-B | 1.1.0 | 10 | — | 契约文件落地；`lumen_render` 一次给齐；版本与契约绑定 |
| `d60ee25` | M1-C | 1.2.0 | 11 | — | `boxes` 加 `parent`（命中沿声明祖先回溯） |
| `991ee5e` | M1-D | 1.3.0 | 11 | 4 | 新增 `dispatchShape`；`on_tap` 进 `common`（CR-003） |
| `af2bba8` | M2-A | 1.4.0 | 12 | 8 | `boxes` 加 `sel`；状态串 v2；6 动词；09_tabs |
| `43ee360` | M2-B | 1.5.0 | 14 | 13 | 加 `vis` / `clip`；状态串 v3（`scroll=`）；CR-005 补 `ScrollView.padding` |
| `cdb47e8` | M2-C | 1.6.0 | 15 | 18 | 加 `ph`；`TextField`（CR-006）；状态串 v4（`value=`）；`lumen_input` |
| `f70a7ba` | M2-D | **1.6.0** | 15 | 18 | **只改语料不升版**——没有新导出/字段/动词/状态段，宿主不该被迫重协商 |
| `be04935` | M2-E | 1.7.0 | 16 | 18 | 加 `sec`；`TextField.secure`（CR-007） |
| `9486d3c` | M2-F | 1.8.0 | 16 | 20 | 形状未变但**行为可观察**（`show` 不再静默成功）→ 仍需升版 |
| `bd6b8d5` | M2-G | 1.9.0 | 16 | 21 | `renderShape` 加 `state`（初态与运行态同源） |
| `7260f52` | M2-H | 1.10.0 | 17 | 21 | 加 `tone`（四值） |
| `04c5743` | M2-I | 1.11.0 | **17** | **21** | 字段与规则都没变，但**同一语料的可观察输出变了**（`rejected` 0→1）——这是「版本号跟可观察行为走，不跟字段数走」的最纯粹一例 |
| `e7796cc` | M2-J | 1.12.0 | 18 | 21 | 加 `en`；`dispatchShape` 中间插 `blocked` |
| `63471b5` | M2-K | 1.13.0 | 19 | 21 | 加 `on`（Checkbox/Switch 第一次有状态） |
| `622f8f2` | M2-L | 1.14.0 | 19 | 25 | 字段不变，规则 +4（`check`/`uncheck`/`togglecheck` + 顺序） |
| `a92a025` | M2-M | 1.15.0 | 19 | 29 | 规则 +4（`enable`/`disable` + `on_change` 执行） |
| `9d4e07b` | M2-N | 1.16.0 | 19 | 30 | 加 `prog`（千分比） |
| `20a0754` | M2-O | 1.17.0 | 19 | 32 | 不加字段、只把 `tone` 的四角色接到绘制层 |
| `c4b1f34` | M2-P | 1.18.0 | **21** | 32 | 加 `prog` 之外的 `frac`——**一次加两个字段**，因为进度条与滑块共用「比例」语义 |
| `1c6e581` | M2-Q | 1.19.0 | 21 | 34 | 规则 +2（`drag` 段的写入与清除） |
| `93f6470` | M2-R | 1.20.0 | 23 | 35 | 加 `sub` / `tr` |
| `c5dbdcc` | M2-S | 1.21.0 | 25 | 36 | 加 `wt` / `ink` |
| `53234c0` | M2-T | 1.22.0 | 27 | 37 | 加 `fit`；`radius` 复用既有字段 |
| `ea95123` | M2-U | 1.23.0 | 27 | 38 | 不加字段（`align` 是语义修正） |
| `0974055` | M2-V | 1.24.0 | 27 | 39 | 不加字段（`palette()` 是库侧数据） |
| `7cd3600` | M2-W | 1.25.0 | **28** | 40 | 加 `mask`；**绘制顺序第一次进契约** |
| `bd73a57` | M2-X | 1.26.0 | 28 | 42 | 不加字段（叉是一个真盒）；命中顺序 = 绘制顺序 |
| `472eedb` | M2-Y | 1.27.0 | 29 | 44 | 加 `elev`；`Card.radius` 复用 `radius` |
| `39df90a` | M2-Z | **1.28.0** | **31** | **47** | 加 `tabs` / `tab`；新增错误码 `E3`；规则 +3 |

**从这张表能读出三条规律**（都不是设计时想好的，是回看才成立的）：

1. **盒字段只增不减，且按「读者出现」的顺序加**。`parent` 是 M1-C 为了让命中回溯加的，`sel` 是 M2-A 为了让绘制层知道选中加的，`en` 是 M2-J 为了让绘制层能灰化加的。**每个字段都对应一个具体的消费者**，没有一个是「预留」。
2. **「不加字段」也是一个决定**。M2-U（语义修正）、M2-V（库侧数据）、M2-X（叉是真盒）三段都没动盒字段，但都升了 API——因为**可观察输出变了**。反例是 M2-D：只改语料，导出/字段/动词/状态段全没变，所以版本原地不动。**升版判据是「宿主看到的东西变没变」，不是「代码改了多少」。**
3. **规则数只在新动词或新顺序时增长**：4 → 8 → 13 → 18 → 21 → 25 → 29 → 30 → 32 → 34 → 35 → 36 → 37 → 38 → 39 → 40 → 42 → 44 → **47**。最大一次跳跃是 M2-A（+4，6 个动词）与 M2-M（+4，`enable`/`disable` + `on_change` 顺序），都是**交互语义扩张**而不是视觉扩张。
"""
anchor2 = "\n---\n\n**一句话收尾**"
if appendix.count(anchor2) != 1:
    raise SystemExit("收尾锚点不唯一：%d" % appendix.count(anchor2))
appendix = appendix.replace(anchor2, sec144 + anchor2, 1)

final = rest.rstrip("\n") + "\n\n---\n\n" + appendix.strip("\n") + "\n"

if crlf:
    final = final.replace("\n", "\r\n")
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(final)
print("ok crlf=%s lines=%d" % (crlf, final.count("\n")))
