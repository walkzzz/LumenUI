# M2-AZ 偏差取证 B1：BAR-17 首版变异锚点引用不存在的 `x`（浏览器 ReferenceError，59 条 canvas 判据全 skip）

M2-AZ 新增四条变异（BAR-16..19）。第一次只跑新例：

```
python .csiv/mut_bar.py --only BAR-16,BAR-17,BAR-18,BAR-19

BAR-16 PASS  api=2 red=35k | paint=3 skip=0 reds=M2-AZ canvas 指示条压在选中段上（… t09b … x 12..124；段外主色 0/896 …）
BAR-17 MISS  api=1 red=- | paint=3 skip=59 reds=-
BAR-18 PASS  api=2 red=35l | paint=3 skip=0 reds=M2-AZ canvas 分隔线贴段边界（… 覆盖 [0, 0] …）
BAR-19 PASS  api=0 red=- | paint=3 skip=0 reds=…指示条… | …分隔线…
RESULT 3/4
```

## 原因

BAR-17 的第一版把指示条的 `fillRect(act.x * S, ..., act.w * S, ...)` 改成
`fillRect(x, ..., w, ...)`，但 `overlayTabs` 的**有子分支**只定义了 `y / w / h`（`const y = b.y * S, w = b.w * S, h = b.h * S;`），
`x` 只在「无子回落」的 `else` 分支里才定义。变异一落到有子 Tabs 上就抛 `ReferenceError`：

- canvas 探针页整页没跑完 → `canvas_px.collect()` 返回 `ok=false`（缺屏）→ `check_paint` 的 59 条 chrome 依赖判据全部 `[SKIP]`（`paint=3 skip=59`，红 0）；
- `check_api` 在 `zDraw` 里加载被变异的 `lumen_canvas.js` 也抛同错，进程 `rc=1` 但没有 `FAIL …` 行（`api=1 red=-`）。

`mut_bar.py` 只认「期望红名是否出现」，所以把它记为 `MISS`。这不是观测侧抖动（M2-AY B3 的 `skip=51`），
而是**变异自己写错了变量**：`skip=59` 只是症状，`api=1` 且无 FAIL 行才是线索。

## 修复

BAR-17 锚点改用盒对象上的字段：

```python
("          ctx.fillRect(act.x * S, y + h - 2 * S, act.w * S, 2 * S);",
 "          ctx.fillRect(b.x * S, y + h - 2 * S, b.w * S, 2 * S);   # 变异 BAR-17：指示条铺满父盒")
```

重跑 `--only BAR-17`：

```
BAR-17 PASS  api=2 red=35k | paint=3 skip=0 reds=M2-AZ canvas 指示条压在选中段上（… indN 2688/896 px x 12..348；段外主色 1792/1792、y 50..52；基线仍在 0 px）
RESULT 1/1
restore-check: api=0 red=- | paint=0 skip=0 red=0
```

全量 19 例随后通过（见 `mut_bar_result.json`）。

## 判读与处置

- 先 `--only` 验证新变异再跑全量：四条新例的首轮 3/4 就是 `--only` 抓到的，没让错误锚点进入全量基线；
- **canvas 变异出现 `skip=59` 不一定是采集抖动**：先看 `api` 是不是 `rc=1` 且没有 `FAIL` 行——那是加载期 JS 抛错的形状；
- 记入规格卡 §6 B1 与本条台账（minor，当场关闭）；`mut_bar` 的 `MISS` 未区分「变异自身崩」与「观测失败」仍是已记的债（M2-AY B3），本段不改其判读语义。
