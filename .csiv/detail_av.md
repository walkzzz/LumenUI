# M2-AV 细节证据（收 LIM-9：外层视口下沿）

## 1. 起点：LIM-9 的归因被证伪

M2-AU 撤掉外层下沿判据时写的是「画布高 = root 高（144），136..148 离画布底只有 8 像素，
裁住与截断读同一个 0」。M2-AV 起点读回盒表：

- `lumen_canvas.js` 的 `mount` 与 `tools/paint_layout.py` 的 `render` 都用 `max(b.y + b.h)` 算画布高；
- NEST_LONG 的 `n1..n20` 从 12 起每 19 一行，`n20` 底 = 392 → canvas/Pillow 高 **784px @2x**（W=720）；
- 136..148 距画布底 244 逻辑像素，不在「画布底 8 像素」内。

那一带恒 0 的真因：NEST_LONG 的 `outer` 下只有 `inner`，内层视口（12..72）外的 `n*` 全是 `vis=false`；
可见的 n1..n4 最远到 88，够不到 132/136。`_probe_au3.py` 的「全清 136..148=0.0000」是 `vis=false` 造成的，
不是画布截断。

## 2. 新样本 AV_DIRECT 与三条读数（`.csiv/_probe_av.py`）

`Column padding 12` → `ScrollView outer h=120` → 20 行 `Text size 14` **直接挂 outer**（不经 inner）。

```
ok = True
== AV_DIRECT == boxes=22 W=720 H=784
  probe outer  y  16..28  ink=0.0316
  probe outer  y 136..148 ink=0
  n7  Text x=12 y=126 w=336 h=19 vis=True  clip='outer'
  n8  Text x=12 y=145 w=336 h=19 vis=False clip='outer'
```

`n7`（126..145）与 outer 视口（12..132）部分相交且 `vis=true`，是真正跨过下沿的可见子盒。

## 3. Pillow 侧同盒表反事实（`.csiv/_probe_av2.py`）

```
base    size=(720, 784)  16..28=0.0300  136..148=0.0000
noclip  size=(720, 784)  16..28=0.0300  136..148=0.0148
```

`0 -> 0.0148`：只把 `n*` 的 `clip` 清空（= outer 下沿那一刀不存在），同一带从无墨变为有墨。

## 4. 判据（`python tools/check_paint.py`，142 → 144）

```
[PASS] M2-AV 外层视口下沿裁住（AV_DIRECT：外层内部 16..28 0.0316 ≥0.01、下沿 132 以下 136..148 0 ≤0.001；同盒表不裁时实测 0.0148）
[PASS] M2-AV Pillow 后端外层下沿同判（base 内部 0.029976851851851852 ≥0.01、下沿 0.0 ≤0.001；清 clip 对照 0.014814814814814815 ≥0.01）
TOTAL 144 项，红 0，skip 0
```

## 5. 变异（`python .csiv/mut_bar.py --only BAR-13,BAR-14`，随后全量 14/14）

```
BAR-13 PASS  api=0 red=- | paint=3 skip=0 reds=M2-AV 外层视口下沿裁住（… 136..148 0.0068 ≤0.001 …）
BAR-14 PASS  api=0 red=- | paint=3 skip=0 reds=M2-AV Pillow 后端外层下沿同判（… 下沿 0.014814814814814815 ≤0.001 …）
RESULT 2/2
restore-check: api=0 red=- | paint=0 skip=0 red=0
```

## 6. 偏差（规格卡 §6 B1）

- **B1**：LIM-9 归因错（不是画布底 8px；是 NEST_LONG 无可见越界子盒；画布高取盒表底 392→784px）。
  处置：换样本 AV_DIRECT + P136/P137 + BAR-13/BAR-14，记入 E121；issue 台账新记 1 条并当场关闭。
- 变异初版没有切偏：BAR-13 只放掉 outer 本层下界、BAR-14 只放掉 outer 的 `n*` 裁剪，
  两条各自只红对应后端的对应判据（P134/P135 保持绿）。

## 7. 收口读数

`check_api` 297 / 0 FAIL、`check_paint` 144 / 红 0 / skip 0、`moon test` 346 / 346、
`check_skip` 5/5（SKIP_BASE 53→55）、契约 1.35.0 不变、`sync_api --check` fresh 不变。
