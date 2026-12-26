「M2-AA」canvas 侧的 Tabs 后置层没有像素判据：MUT-10/MUT-11 首轮双双 MISS。

现象：13 条变异里，改 canvas 的 `overlayTabs` 两条（指示条永远画第一段、指示条铺满父盒）在 `check_paint` 里**全绿**。原因是 `check_paint.py` 只用 Pillow 画图并数像素，canvas 侧一条像素判据都没有——它验的是 `paint_layout.py`，不是 `lumen_canvas.js`。

为什么这次才暴露：M2-AA 之前，canvas 与 Pillow 的 Tabs 绘制逻辑几乎逐字相同，改一处不改另一处会被「双后端盒表一致性」和源码审计蹭到一点；而 M2-AA 把两层（底色/基线 vs 竖线/指示条）拆开，canvas 侧多了一个 `overlayTabs` 函数和一次调用顺序约束，同型错误的空间变大了。

本轮处置（不假装是像素判据）：在 `check_api` 里补 35k/35l/35m 三条**调用记账**判据——用同一个假 ctx 把 `overlayTabs` 的 `fillRect` 逐笔记下来，判「只一笔主色、落在 sel 段上」「分隔线贴子盒左缘」「段宽 < 4px 抽稀」。补完 MUT-10/11 转 CAUGHT。

仍 open 的部分：这不是像素。记下来的矩形坐标对不对、最后画出来有没有被子盒底色盖住（MUT-4 那种），只有真截图能证明。当前 canvas 侧的「绘制顺序」只靠 Pillow 侧的同名判据（P75）间接背书——**两个后端各自实现，一个被证明不等于另一个被证明**。
