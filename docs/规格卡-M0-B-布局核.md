# 规格卡 M0-B：布局核（Lumen-moon 第一段渲染桥）

- 任务号：M0-B　档位：M（标准特性，跨 3 文件 + 一处协议变更）　日期：2026-12-25
- 上游依据：《Lumen UI 开发文档 v1.6.1》第五章（容器字段）、第 11 章（L1–L5）、
  《Lumen-MoonBit 立项书 v1.0》M0「渲染桥 2 周 / kill 条件：画不出带文字 8 组件屏则停」
- 本卡只写 What/Why/约束；How 在代码与测试里。

## 一、目标（可验收）

把「校验通过的组件表」算成**绝对矩形绘制序列**，并给出可见证据：8 屏语料全部画成图，
几何无越界。绘制层本轮用 Pillow 替身（只做几何→像素），JSON 是桥的契约，
换 Canvas 实现不改布局核。

验收判据（全部要真实命令与退出码，见《准出判据》P7/P8）：

1. `moon test` ≥ 34 用例全绿，其中布局用例 L01–L15 覆盖尺寸/间距/对齐/嵌套/自动高度/溢出。
2. 8 屏布局导出 + 光栅化：每屏 `[PASS]`，输出逐屏盒数。
3. 全部盒落在画布内（`x+w ≤ W`、`y+h ≤ H`），无负尺寸、无越原点。
4. 首过率不退化：`check` ≥ 62/63。

## 二、非目标

- 不做文字换行、不做富文本、不做字体度量（内在宽度按「字数 × 字号」上界估）。
- 不做滚动裁剪、不做动画插值、不做命中测试（这些在 M2/M3）。
- 不做 Canvas/egui 真渲染——本轮只证明「布局算得对且画得出来」。

## 三、协议变更 CR-001（N4：`..BASE` 按 schema 默认值补齐）

**现行事实**：v1.6.1 记「MoonBit 只接受小写基 `..base`，大写基 `..DEFAULT_COLUMN` 报 E0」，
Rust 侧也只接受「基在末尾」。两端都不认「大写基 + 中间位置」这种写法。

**本次变更**：`..BASE` 在进入语法闸门前**整段剥除**，语义 = 用 schema 给的字段默认值补齐；
字符串字面量里的 `..` 不动。不再报 E0。

**为什么必须改**：8 屏语料里 `02_product_list` 的根行是 `Column { id: "root", ..DEFAULT_COLUMN, spacing: 0 }`。
按旧口径整行被拒 → 该屏无根 → 布局输出 0 盒 → 屏幕上什么都没有。
这不是「少一个诊断」，是**整整一屏画不出来**。而 schema 已给全字段默认值，
丢掉展开与「用默认值」在语义上等价——保留旧口径等于为了语法细节牺牲产品可用性。

**影响面**：`parse.mbt` 新增 `strip_spreads`；原 T07（断言大写基必被拒）改写为「必须挂载且不报 fatal」，
并在用例里写明变更理由（规格先行变更 + 用例同步，不是放宽测试凑绿）。首过率 61/63 → 62/63。

**回滚**：删 `strip_spreads` 调用、恢复 T07 断言即可，无数据影响。

## 四、布局规则（实现即规格，逐条被用例钉住）

| # | 规则 | 钉住用例 |
|---|---|---|
| B1 | 坐标原点左上，单位 px 整数；盒 = (x, y, w, h) + depth | L01 |
| B2 | 根只有一个来源：`parent_id` 为空。父级不存在的节点属 E2 延迟挂载，不当根画 | L10 |
| B3 | 尺寸：显式 `width/height` > 容器自动 > 叶子默认 | L05 L12 |
| B4 | 纵向容器（Column/Card/Dialog/ScrollView）按子序堆叠，主轴 +`spacing`，内边距 `padding`（Card 默认 16、Dialog 24） | L01 L07 |
| B5 | Row 横向堆叠，主轴 +`spacing`；**子 Text 取内在宽度**（字数×字号，夹 [20, 可用宽]），否则会撑爆画布 | L02 L13 L15 |
| B6 | Stack 子节点同原点层叠，后出现者在上 | L03 |
| B7 | 交叉轴对齐：子节点 `alignment` 优先于容器 `align`（N3 就近原则）；Center/Right/Left、Top/Bottom | L04 L11 |
| B8 | `offset_x/offset_y` 叠加到最终坐标 | L06 |
| B9 | 输出 JSON 字段固定：id/kind/x/y/w/h/depth/label/src/size；父先于子（按 depth 递增） | L08 L09 |

## 五、Test List（L 组，新增 15 条，全部先写后实现）

| 编号 | 场景 | 断言要点 |
|---|---|---|
| L01 | Column padding+spacing | 子 x=pad，y 累加，w=内容区宽 |
| L02 | Row 主轴累加 | b2.x = b1.x + 120 + 8 |
| L03 | Stack 层叠 | 子节点同原点 |
| L04 | 容器 align Center | Image 96 在 300 内 → x=102 |
| L05 | Divider 默认尺寸 | w=内容区宽，h=thickness |
| L06 | offset 叠加 | x=7、y=前高+5 |
| L07 | 嵌套 Card 默认 padding 16 | 子 x=16，w=父宽-32 |
| L08 | JSON 结构 | 前缀 `[`、含 id/kind/label/src |
| L09 | 深度序 | root=0, card=1, text=2 |
| L10 | 无根 | 父不存在 → 空布局，不崩 |
| L11 | 子 alignment 优先 | TopRight → 右对齐 |
| L12 | 自动高度 | 无 height 的 Column = Σ子高 + spacing + 2padding |
| L13 | Row 内 Text 内在宽度 | 不撑满整行 |
| L14 | N4 展开基 | `..DEFAULT_COLUMN` 不报 fatal 且能挂载 |
| L15 | 08_profile 全屏 | 所有盒 x+w ≤ 360 |

## 六、实测结果（2026-12-25，本机）

- `moon test`：**37/37 通过**（T01–T22 旧集 + L01–L15 新集），退出码 0。
- 8 屏布局：`01_login 7 盒 / 02_product_list 9 / 03_detail 10 / 04_settings 7 / 05_dialog 8 / 06_empty 6 / 07_error 4 / 08_profile 11`，几何 **8/8 PASS**。
- 首过率：**62/63 = 98.4%**（唯一失败为真实的语义错：`Text` 无 `padding` 字段，E1a）。
- 度量：`cΔ = 0.7402`（188/254 可判变更语句）、`d = 1.66`（缺陷/千行）；
  `H = null` 因 `e/τ/tfb/f` 仍缺（`found_phase` 未标注、关闭问题未写 `closed_at`、无 CI 反馈记录、flaky 需多轮）。

## 七、风险与回滚

- R1（致命，未解除）：MoonBit 侧仍无真 UI 后端，本轮绘制是 Pillow 替身。**kill 条件仍未真正通过**——
  只有 Canvas/egui 真窗口画出 8 屏才算。M0-A/B 证明的是「布局与协议可用」，不是「渲染可行」。
- R2：内在宽度是估算，CJK 取 1 em 上界，长英文串会偏宽。
- 回滚：`git revert` 本轮提交即可；schema 与协议核不受影响。
