---
name: lumen-authoring
description: 用 Lumen 盒表框架写页面、图表、Markdown 与 Mermaid 流程图，并在提交前用四步自查与判据读数核对。当要产出能编译成 boxes 的界面源码、要看懂某屏为什么长这样、或要判断「画得对不对」时使用。
---

# Lumen 编写技能

Lumen 的中心产物是**盒表**（`boxes` 数组），不是像素。所以这个技能的所有判断都落在两处：
「盒表对不对」（结构/字段/数量/顺序）与「盒内像素对不对」（墨/底/覆盖）。**没有第三种。**

## 什么时候用哪个入口

| 你要产出 | 用这个工具 | 产物 `kind` |
| :--- | :--- | :--- |
| 一个页面（组件、布局、交互） | `lumen_compile` | 12 种组件 kind + 5 种容器 |
| 一段说明文字 | `lumen_compile_markdown` | `Rich`（`md_*` role） |
| 一张流程图 | `lumen_compile_mermaid` | `Rich`（`mm_*` role） |
| 一张柱状图 | `lumen_compile_chart` | `Chart`（8 个 role） |

四个入口返回同一形状：`{apiVersion, boxes, diags}`。**先看 `diags`，再看 `boxes`。**

## 四步自查（每次产出都走一遍，别跳）

1. **编译看 diags**：有 `severity:"error"` 就改源码。要整份拒时 `boxes` 会是空数组 + 一条 `E5`（Markdown/Mermaid）或 `E4`（图表）。
2. **数盒**：数量与预期对上。数量变少不一定是错——抽稀（图表标签）与可见降级（窄 `Tabs` 段）都是**正确地少画**。
3. **查首盒**：画布底盒必须是 `boxes[0]`（`md_page` / `mm_page` / `plot`）。**最后 push 的底会盖掉前面所有字**，这是真实发生过的 bug。
4. **查读数**：涉及「画得对不对」时，用 `lumen_lookup` 找对应判据的实测读数对照，不要用眼睛。例如标题三级墨高应是 `[23.5, 20, 17]`，代码块底 `242.3` 对字最暗 `67`。

## 页面写法（最小可编译）

```lumen
page "示例" {
  Column pad:16 gap:12 {
    Text "标题" size:24 weight:600
    Button "确定" on_tap:save
  }
}
action save { }
```

三条最容易踩的：`page` 下第一层必须是容器；动作必须先 `action` 声明；枚举大小写敏感（`GHOST` ≠ `ghost`，写错整行拒）。

## 源语言的边界（写之前先看，省一轮返工）

- **Markdown 是方言**：块级只有标题/段落/列表/引用/代码块/分隔线，行内只有 `**粗**`、`` `码` ``、`[文字](链接)`。表格、脚注、嵌套列表、setext、图片语法**都不做**。
- **Mermaid 只有 `graph TD`**：`graph LR` 整份拒（转置会把 34px 宽的节点盒里的中文裁掉）；边只画正交折线，斜线不做。
- **图表 spec 是 JSON**：`vmax` 是上界不是最大值，`values` 超过它整份拒；标签宽 > 槽宽时按 `ceil(标签宽/槽宽)` 抽稀，被抽掉的标签**不生成盒**。

## 硬约束（违反即被拒，见 Rules）

`agent/rules/lumen.rules.json` 是机器可读的规则集，`must` 那 8 条是硬约束；`should` 那 7 条违反不禁，但判据会红。
每条规则都带 `source`（契约键 / 错误码 / 判据编号），**能顺着 source 查回一手依据**。
不确定某条时先 `lumen_lookup` 查，别猜。

## 深一点的资料在哪

- 五层架构与盒表 34 字段怎么读：`agent/kb/essentials.md`
- 写法与十个常见错：`agent/kb/authoring.md`
- 三层判据、E 编号、LIM、自查姿势：`agent/kb/verification.md`
- 全部验收通则 E1–E113：`docs/准出判据.md`
- 每个里程碑为什么这样决断：`docs/规格卡-*.md`（49 份）
- 交付面本身怎么验：`tools/check_agent.py`（第 11 道门禁，11 项）；宿主怎么接：`agent/mcp/README.md`
- 交付面的四条通则（接线不重写实现 / 数据面失败 ≠ 协议面失败 / 生成物必须带 source / 检索质量是 RAG 唯一的真判据）：`docs/准出判据.md` 的 E114

## 判据/结论的自查口径

写结论时给**读数**，不要给形容词。可用的读数形态：

- 盒层：盒数、`role` 计数、`x/y/w/h`、`size/wt`、字段数（34）；
- 像素层：`avg`（底色）、`inkWi`（墨迹横向跨度）、`vspan`（墨迹纵向跨度）、`dark`（最暗）、`cornerWhite`（四角白）、`rowCover`（中线覆盖）。

说「标题变小了」不算结论；说「三级标题 `size` 24/20/17、墨高 23.5/20/17」才是。
