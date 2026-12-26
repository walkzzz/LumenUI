# ISS-M2Z-1（major）`Tabs.active` / `Tabs.count` 是第十二例「闸门认、链路不认」

## 起点实测（`.csiv/exp_m2z.cjs`，API 1.27.0）

八种写法（不写 / `active` 0·2·5 / `count` 2·4·6 / `count:4+active:2`）与不写的**盒表逐字节相同**：
`bar` 盒恒 `[12,42,336,40]`、29 字段，`prog/frac/ph/sec/on/tone` 全落缺省——**没有任何字段承接**这两个声明。

两侧源码 `active` / `count` 各 **0 次**：

| 文件 | `active` | `count` |
|---|---|---|
| `lumen_canvas.js` | 0 | 0 |
| `paint_layout.py` | 0 | 0 |

两侧 `Tabs` 分支都只做两件事：白底矩形 + 底部 2px 灰线，然后 `return`。

## 更重的一层：语料零覆盖

- 11 屏 97 盒，`kind == "Tabs"` 的 **0 个**。
- `09_tabs` 名字带 tabs，但盒构成是 `{Column:2, Row:1, Button:3, Text:1, ListTile:2}`，源码里 `Tabs` **出现 0 次**——那套标签栏是 `Row` + 三个 `Ghost Button` 手搭的，靠 `selected: true` 与 `on_tap: "select:…;show:…;hide:…"` 自己实现互斥与切面板。

后果：只接盒字段能过全部门禁而屏上一个像素都不变。

## 处置

1. 盒加第 30/31 字段 `tabs` / `tab`（哨兵 `-1`，E89）。
2. 两侧 `Tabs` 分支重写为「等分 + 分隔 + 指示条」，用边界式（E97）。
3. **不动语料**（塞 Tabs 进去会新增盒、让既有盒下移，属改语料造绿）；改为 `check_paint` 自建屏补 P63–P69、`check_api` 第 34 段补 34a–34k。
4. 如实记录欠账：`Tabs` 是叶子、无 `labels` 字段，本段**不承诺槽位里的文字**；语料改写排到 M2-AA。
