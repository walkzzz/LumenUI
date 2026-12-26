M2-F 收口时重拍 canvas_live.png（API 1.8.0，11 屏 100 盒），看图才发现 09_tabs 初始态三块面板同时可见。

证据：assets/render/canvas_live.png 第 09 格同时画出「全部订单 12 笔 / 已支付 9 笔 / 已取消 3 笔」三块；
corpus.mbt 里 09_tabs 只靠每个标签的 on_tap 写 `select:x;show:panel_x;hide:panel_y;hide:panel_z` 来收敛，
空状态（state=""）没有任何 panel 在 hidden 里，所以 render 出来三块全显。

根因：Lumen 没有「初始状态声明」（corpus 每屏只能给 DSL，不能给初态），初始可见性只能默认全显。
影响：单屏静态渲染与实际运行首帧不一致；宿主若只用 lumen_render 出首屏，看见的是三块叠着的列表。
行为：点任一标签后自洽，因此交互测试（A17/A19）全绿，问题只在「首帧」。
