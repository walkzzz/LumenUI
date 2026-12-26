M2-Y 起点实验实测（.csiv/exp_m2y.cjs / .csiv/exp_m2y_audit.mjs）：

Problems
--------
1. `corpus()` 的 11 屏**一个 `Card` 都没有**（`grep -c 'Card' corpus.mbt` = 0）。
   于是两侧后端（`lumen_canvas.js:55` 的 `case 'Card'`、`paint_layout.py:97` 的 `if k == "Card"`）
   从 M0 起就**没有被任何一条像素判据画过**：
   - `check_paint` 的 47+ 条断言画的是自建的按钮/复选/进度/Badge/ListTile/Text/Image 长图，
     没有 Card；
   - `canvas_live.png` 画 11 屏语料——同样没有 Card；
   - `check_api` 28g/28i 只比盒表，不看像素。
   所以 Printf "Card 分支画得对不对" 这个问题在项目里**从未被问过**。

2. 这解释了为什么审计把 `Card.radius` / `Card.elevation` 判成 BLIND：
   audit 用的是「两个显式值 + 不写，盒表逐字节相同」这条判据（对的），
   但**像素层同样零覆盖**——即使盒字段接上了，也没有任何东西会红。
   两个盲区方向一致，不是巧合：它们都是「语料没这个组件」。

Impact
------
- 只改盒字段、不加像素判据，就能让 `Card.radius`/`Card.elevation` 通过全部门禁 ——
  这正是 30a 那种「源码审计型弱判据」的真人版。
- 用户写 `Card { elevation: 12 }` 想要浮起效果时，两端画出来的东西**没有任何判据保证**。

Decision
--------
不把 Card 塞进语料（会新增盒、让既有盒下移，属「改语料造绿」）。
改由 `check_paint` 用自建屏补 P56–P62（同 P52 的 `close_paint` 范式）。
关闭条件：P56–P62 全绿，且 MUT-4/5/6/7/9/10 六条变异中至少一条只挂在 Pillow 侧的像素判据上。
