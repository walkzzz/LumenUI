# M2-AS 偏差取证

## B1 `Row` 里并排两个 `ScrollView`，第二个宽 0

`node .csiv/_probe_as2.mjs`

```
== BARSTYLE  boxes=28
root  Column      x=   0 y=   0 w= 360 h= 144
row   Row         x=  12 y=  12 w= 336 h= 120
a     ScrollView  x=  12 y=  12 w= 336 h= 120 bar=thin    barH= 63
b     ScrollView  x= 356 y=  12 w=   0 h= 120 bar=rounded barH= 63
```

第二个 `ScrollView` 被摆到 `x=356`、`w=0`：第一个在 `Row` 主轴里吃满宽度。
并排样本不成立 → 改纵向堆叠（`node .csiv/_probe_as3.mjs`：`a` y=12 / `b` y=140，
x/w 都是 12 / 336，27 盒）。

## B2 盒内读数对「溢出」是盲的

BAR-7（删掉 `if th > vh { th = vh }`）之后：

```
[FAIL] M2-AS 24 下限与视口上限都执行（BARMIN 顶 12 / 底 32，视口高 20；视口下沿以下条色 0.1111 ≤0.001）
```

`spill` 读到了 **0.1111**（溢出 4 逻辑像素），而同一行里的 `bot` **仍是 32** ——
盒内最后一个条色像素恰好等于盒边界，「刚好填满」与「溢出」两种情况下读数完全相同。
所以 `canvas_kind.kindStats` 的 `bars` 加了 `spill`（盒下沿以下 12 逻辑像素的条色占比）。

## B3 `BAR-3` 从红三项变红五项

`python .csiv/mut_bar.py --only BAR-3`（canvas 不画条）：

```
M2-AR 条随偏移移动（BAR0 顶 None、BARMAX 顶 None）
M2-AR 条宽与右边距（左缘 None / 右缘 None）
M2-AR Thin 更窄（左 None 右 None → 宽 None）
M2-AS 24 下限与视口上限都执行（BARMIN 顶 None / 底 None；盒外条色 0 ≤0.001）
M2-AS 两种样式同屏各生效（右缘 thin None / rounded None）
```

五条同红属于同向扩展；`BAR-4`（Pillow 不画）**仍只红 P129**，说明两侧判据没有互相盖住。
注：此时 `spill` 读 0（条没画），所以 P130a 的第二半在「完全不画」时是绿的——
第一半（顶/底为 None）把它拉红，两半互为补充。

## B4 新判据前缀要进两个名单

`tools/check_paint.py` 的 `is_skipped()` 与 `_w()` 的 ck_why 前缀元组都要加 `"M2-AS "`，
否则强制不可测（`CSIV_FORCE_SKIP`）时新项被算成 FAIL 而不是 SKIP。
改完 `python tools/check_skip.py` → `[PASS] S1 强制不可测：rc=3、[SKIP]=49、[FAIL]=0、skip=49`
（`SKIP_BASE` 47 → 49 由它自证）。
