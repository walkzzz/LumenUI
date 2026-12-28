# M2-AY 偏差取证 B3：全量 mut_bar 一次 BAR-7 采集 skip=51 被判 MISS（重跑通过）

第一次全量 `python .csiv/mut_bar.py`（15 例，BAR-9 锚点修复后）输出：

```
BAR-7  MISS  api=0 red=- | paint=3 skip=51 reds=-  ← 视口高 20 时条高 24：…
…
RESULT 14/15
restore-check: api=0 red=- | paint=0 skip=0 red=0
exit=3
```

其余 14 例 PASS；BAR-7 是 15 例里第一个需要 `build_and_sync()` 的库侧建后编译例。
`paint=3 skip=51 reds=-` 表示 `check_paint` 这一次 **canvas 采集失败（CK 未加载/超时）**，
51 条依赖 canvas 的判据全部 `[SKIP]`，红 0——不是像素错，也不是库变异没被看见。

重跑验证：

```
python .csiv/mut_bar.py --only BAR-7
BAR-7  PASS  api=0 red=- | paint=3 skip=0 reds=
  M2-AS 24 下限与视口上限都执行（… spill 0.1111 …）
  M2-AX 溢出量可读（overPx：BAR0 0、BARMIN 4、BARTINY barH 24 / overPx 16 …）
RESULT 1/1
restore-check: api=0 red=- | paint=0 skip=0 red=0
```

随后全量重跑 **15/15**（见 `mut_bar_result.json`）。

判读与处置：
- 这是**观测侧的一次性采集失败**（Chrome 采集超时/资源抖动），不是判据错误，也不是变异存活；
- `mut_bar.py` 的 `okc` 要求 `pskip == 0`，因此 `skip > 0` 判 `MISS`——方向正确（不可测不得算通过），
  但 `MISS` 没区分「变异存活」与「观测失败」；本段不改其判读语义（避免为一次抖动改门禁），
  记为规格卡 §6 B3 与台账 minor；若再发可把 `skip > 0` 单列为 `UNCLEAR`（并保留非绿退出码）；
- 重跑全量 15/15 之前清掉了 `.csiv/_mut.lock`（异常中断留下的锁；脚本按 pid 存活判定，本次手工清理）。
