# 规格卡 M0-C：Canvas 真渲染（同一份布局跑进浏览器）

- 任务号：M0-C　档位：M　日期：2026-12-25
- 上游：M0-B 布局核（`docs/规格卡-M0-B-布局核.md`）；立项书 M0 kill 条件「画不出带文字 8 组件屏则停」

## 一、目标

把 MoonBit 算出的布局盒表交给**真实浏览器 Canvas 2D** 画出来，并做一次双后端一致性核对，
用来回答两个之前只能靠猜的问题：

1. MoonBit 的布局核编译到 **js 后端**后，结果是否与 native 逐盒相同？
2. 同一份 JSON 在真 Canvas 里，八屏能不能带文字画出来、几何是否仍然不越界？

## 二、链路（三段，边界清楚）

```
MoonBit(layout.mbt) --native--> layout_*.json         ← 光栅化替身/Pillow 用
MoonBit(layout.mbt) --js----> cmd/web → node → SCREEN|名字|盒数|JSON
                              └─ tools/build_viewer.py ─> screens.js（含双后端比对）
assets/render/viewer.html + viewer.js（Canvas2D） ─> Chrome --headless 截图
```

页面里**没有任何布局代码**：`viewer.js` 只把 `x/y/w/h/kind/label` 变成像素。
这条约束是刻意的——否则「画得对」不能倒推「布局算得对」。

## 三、判据与实测

| 判据 | 阈值 | 实测 |
|---|---|---|
| C1 双后端一致 | 8/8 屏逐盒逐字段相同 | **8/8 PASS**（7/9/10/7/8/6/4/11 盒，62 盒） |
| C2 浏览器不越界 | 0 越界 | **越界 0**，页面自报「屏数 8 · 越界 0 · 盒合计 62」 |
| C3 可见证据 | 真浏览器截图，含文字 | `assets/render/canvas_8screens.png`（Chrome headless，DPR 2） |
| C4 单测不退化 | 全绿 | **41/41**，exit 0 |

## 四、本轮新增/修正的布局规则（都被用例钉住）

| # | 规则 | 用例 |
|---|---|---|
| B10 | Row 主轴溢出保护：子宽夹到剩余宽度，宁可被裁也不撑出画布 | L16 L17 |
| B11 | Row 自动高度 = 最高子节点 + 2padding（**原实现把子宽累加进高度**，03_detail 被撑到 968） | L18 |
| B12 | Dialog 有标题时占 30 高，子内容从标题下方开始（否则按钮压住标题） | L19 |

两个 B11/B12 都不是「代码风格」，是浏览器截图里肉眼可见的错：前者把详情页拉成一米长，
后者让「确认删除？」与按钮叠在一起。**这就是为什么必须画出来再看一眼**。

## 五、已知缺口（不许当成已完成）

1. 页面里**不运行 MoonBit**：布局由 js 后端在 node 里算好写进 `screens.js`。
   真正的「MoonBit 在页面内运行」（wasm-gc + FFI 或 js 模块导出）尚未做——这是 M0-D。
2. 盒表契约只有 `id/kind/x/y/w/h/depth/label/src/size`：ListTile 的 `subtitle/trailing`、
   ScrollView 的滚动裁剪、动画插值都不在其中，所以截图里副标题是空的。
3. 无真窗口（无 egui/原生窗口），无输入事件、无命中测试。
4. kill 条件判定：**「画得出带文字 8 组件屏」这一条现在有真实证据了**（Chrome + Canvas），
   但成立的前提是「布局由 MoonBit 提供、绘制由宿主提供」。若要求「MoonBit 独立完成渲染」，
   该条件仍未通过（R1 未解除）。

## 六、复现

```powershell
cd D:\forMoonbit365\LumenUI\probe\lumen-moon
moon test                                  # 41/41
moon build --target native --release
moon build --target js --release
node _build\js\release\build\cmd\web\web.js > ..\..\.csiv\js_screens.txt
cd ..\..
python tools\build_viewer.py               # 双后端比对 + 生成 screens.js
python tools\paint_layout.py assets\render\layout_*.json --sheet assets\render\contact_sheet.png
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --headless=new --disable-gpu `
  --force-device-scale-factor=2 --window-size=1560,1250 `
  --screenshot="assets\render\canvas_8screens.png" `
  "file:///D:/forMoonbit365/LumenUI/assets/render/viewer.html"
```
