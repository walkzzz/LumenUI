M2-G 的验收截图（assets/render/tabs_initial.png，play.html#09_tabs 首帧）暴露：三个标签全是同一种实心蓝。

原因链：
- 语料写的是 `variant: Ghost`（Ghost 应当白底/描边），但 `Box` 里没有 `variant`/`tone` 字段，绘制层拿不到它；
- `<Box>` 只有 kind/label/sel 等，`layout_json` 也就吐不出变体；
- 于是「声明了变体」在链路上断在 parse→Box 这一步，两个绘制后端都只能按 Button 的默认主色画。

后果：标签栏看不出「主按钮 / 次级按钮」的层级；视觉上三个标签权重相同，只能靠 `sel` 的细描边与底部条区分，远看几乎一样。

与 D25（visible 收了空话）同类：**声明存在、语义没落地**。区别是 visible 是完全没人读，variant 是有人写、没人搬运。

证据：assets/render/tabs_initial.png（API 1.9.0，9 盒，state=hidden=panel_b,panel_c;selected=tab_a）。
处置方向（未做）：`Box` 增 `tone`（主/次/幽灵/危险 四值），绘制层按 tone 取色；这属协议形状变更，需升版。
