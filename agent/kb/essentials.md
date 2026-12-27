## Lumen 是什么（一句话与三条边界）

Lumen 是一个**盒表 UI 框架**：它的中心产物不是像素，而是一张 `boxes` 数组。页面源码进去，盒表出来；
渲染器（canvas / Pillow）只负责把盒表画成像素。所以「写得对不对」永远可以在盒层判，「画得对不对」在像素层判。

三条边界，先说清楚免得误用：

- **它不是浏览器**：没有 CSS 级联、没有 z-index 栈、没有 flex 权重。布局只有 `Row` / `Column` / `Stack` / `ScrollView` / `Dialog` 五种容器，语义固定。
- **它不是通用 UI 框架**：组件只有 12 个（Text / Button / Image / TextField / Tabs / ListTile / Slider / Switch / Checkbox / ProgressBar / Divider / Badge / Card）。想画别的东西，先看能不能用盒表拼。
- **它有两种输入**：页面 DSL（`.lumen` 文本，人写）、源语言（Markdown / Mermaid / 图表 spec，机器或人写）。后者是**编译器**，前者是**解析器**，两者都产出同一张盒表。

## 五个入口（agent 只需要记住这五个）

| 入口 | 输入 | 输出 | 什么时候用 |
| :--- | :--- | :--- | :--- |
| `lumen_compile` | 页面 DSL | `{apiVersion, boxes, diags}` | 写页面、改页面、查为什么某屏某一盒位置不对 |
| `lumen_compile_markdown` | Markdown 原文 | 同上（`kind` 全 `Rich`） | 要把一段说明文字排版出来 |
| `lumen_compile_mermaid` | Mermaid `graph TD` | 同上 | 要一张流程图 |
| `lumen_compile_chart` | 图表 spec（JSON） | 同上（`kind` 全 `Chart`） | 要柱状图 |
| `lumen_lookup` | 检索词 | 知识块（`id/title/path/score/text`） | 不确定某条规则/某个决断时，先查再写 |

**任何入口的返回都先看 `diags`**：`diags` 非空说明有内容被拒或降级，此时 `boxes` 仍然是完整的（除非整份拒）。
整份拒的形态只有一个：`boxes` 为空数组 + `diags` 里有一条 `severity: "error"` 的 `E5` 或 `E4`。

## 盒表怎么读（34 个字段，只需要常看 12 个）

一个盒就是「一个轴对齐矩形 + 它的语义」。最常看的 12 个：

| 字段 | 含义 | 常见误读 |
| :--- | :--- | :--- |
| `id` | 盒的稳定标识（同屏唯一，形如 `b1`、`t3`、`md_hd0`） | 以为它是节点 id：容器盒的 id 与节点 id 不同源 |
| `kind` | 组件种类；容器是 `Row`/`Column`/`Stack`/`ScrollView`/`Dialog`；源语言产物是 `Rich` / `Chart` | 用 `kind` 判「能不能点」——不能，看 `hit` |
| `parent` | 父盒 id，空串表示顶层 | 以为 `depth` 能替代它（`depth` 只是层数，同层多父会歧义） |
| `x`/`y`/`w`/`h` | 相对画布的像素矩形（整数，逻辑像素，1x） | 与「视觉坐标」混淆：`Dialog` 的盒坐标包含遮罩，不是内容坐标 |
| `clip` | 祖先裁剪链（`ScrollView` 才有意义） | 忽略它 → 量像素时量到邻居（E106 的反例） |
| `label` | 文本内容（可能为空） | 以为「有 `label` 就有字」：`Tabs` 段宽 < 8 时字被降级不画（E102） |
| `size` / `wt` | 字号 / 字重（600 = 半粗） | 拿 `size` 反推墨高：行高与基线还有额外偏移 |
| `ink` / `tone` | 文字颜色（语义色已在库侧解析成具体值）/ 语调 | 以为 `tone` 还能改颜色：`tone` 只影响容器与按钮底色 |
| `sel` | 选中（`Tabs` 段、`ListTile`、`Switch`/`Checkbox` 的开） | 把「初值」当「当前值」：`sel` 是布局核派生的，不是源码里那个字 |
| `vis` | 可见（`show:false` 的节点仍在盒表里，`vis=false`） | 用「盒存在」判「看得见」 |
| `role` | 语义角色（只 `Chart` 与 `Rich` 有） | 以为所有盒都有 `role`：其余全为空串 |
| `val` | 数值（只 `Chart` 的 `bar` 用，0–101） | 拿它当通用数值字段 |

其余 22 个（`sub/tr/src/fit/radius/ph/sec/en/on/prog/frac/mask/elev/tabs/tab/ld/depth` 等）各有单一职责，
需要时用 `lumen_lookup` 查「盒字段」相关规格卡，不要靠猜。

## 一份完整的最小页面（照抄能跑）

```lumen
page "示例" {
  Column pad:16 gap:12 {
    Text "标题" size:24 weight:600
    Text "说明文字，会自动换行。" size:14 tone:muted
    Row gap:8 {
      Button "确定" on_tap:save
      Button "取消" variant:ghost on_tap:close
    }
    ProgressBar value:40
  }
}
```

四件要注意的事：

1. `page` 是唯一顶层节点；里面第一层必须是容器（`Text` 不能直接挂在 `page` 下）。
2. 尺寸单位是**逻辑像素**；画布宽默认 360（`Dialog` 遮罩铺满整屏）。
3. `on_tap:` 后面是**动作名**，动作必须在页面里用 `action { }` 声明，否则闸门拒（`E0`）。
4. 写错一个字段名，整行被拒 + 一条诊断（不是静默忽略）。所以「编译没报错」本身就等价于「语法与值域都对」。
