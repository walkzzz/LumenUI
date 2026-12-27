# M2-AU 细节证据（收 E116 LIM-3：内层视口下沿）

## 1. 起点：M2-AQ 的 B3 为什么不可判

M2-AQ 撤掉 P126d 时试过 `inner:22/24/28/32` 四档，`92..96` 恒 0。
样本 `NEST_SRC` 内层只有 6 个 `ListTile`（到 156），内层视口 92 —— 下沿以下**本来就没东西**。
读数 0 是「空」，不是「裁住了」。恒 0 的判据不算判据（E115 通则 3）。

## 2. 新样本与三条读数（`.csiv/_probe_au.py`）

`NEST_LONG`：`Column padding 12` → `ScrollView outer h=120` → `ScrollView inner h=60` → 20 行 `Text size 14`
（内容 380 > 视口 60）。盒几何 root 0..144 / outer 12..132 / inner 12..72。

```
ok = True  boxes = 23
probe inner  y  16..28   ink=0.0316      # 内层内部：该画
probe inner  y  76..88   ink=0           # 内层下沿（72）以下：该裁
probe outer  y 136..148  ink=0           # 外层下沿（132）以下：不作判据
outer  ScrollView x=12 y=12 w=336 h=120
inner  ScrollView x=12 y=12 w=336 h=60
```

## 3. Pillow 侧的同盒表反事实对照（`.csiv/_probe_au3.py`）

同一份盒表出图两次，只把指 `inner` 的 `clip` 改指 `outer`：

```
n* clip: ['inner']
基准：  16..28=0.0300  76..88=0.0000  136..148=0.0000
单层：  16..28=0.0300  76..88=0.0238  136..148=0.0000
全清：  16..28=0.0300  76..88=0.0238  136..148=0.0000
```

**0 → 0.0238**，只改一个字段。这就是 P135 自带分辨力的依据（M2-AQ 时该带只有 0.0035，判不出）。

## 4. 判据（`python tools/check_paint.py`，140 → 142）

```
[PASS] M2-AU 内层视口下沿裁住（NEST_LONG：内层内部 16..28 0.0316 ≥0.01、下沿 72 以下 76..88 0 ≤0.001；同一盒表不裁时实测 0.0238）
[PASS] M2-AU Pillow 后端内层下沿同判（base 内部 0.029976851851851852 ≥0.01、下沿 0.0 ≤0.001；单层裁剪对照 0.02378472222222222 ≥0.01）
TOTAL 142 项，红 0，skip 0
```

## 5. 变异（`python .csiv/mut_bar.py`，10 → 12/12）

```
BAR-11 PASS  paint reds: M2-AH 墨迹不超声明（1 条）、M2-AU 内层视口下沿裁住（下沿 0.0153）
              ← canvas 本层不收下界（y1 = a.y + a.h → 1e9）；上界仍收故 P126 全绿
BAR-12 PASS  paint reds: M2-AQ Pillow 后端同裁（0..12 0.0111）、M2-AU Pillow 内层下沿同判（下沿 0.0238）
              ← Pillow 拿父层当最近裁剪（内层那刀被换成外层 132）
RESULT 12/12
restore-check: api=0 red=- | paint=0 skip=0 red=0
```

## 6. 五次返工（规格卡 §6 B1–B5）

- **B1** BAR-11 初版删的是祖先求交的下界 → 0 红（内层那刀来自 `a` 自身矩形）。
- **B2** BAR-12 初版退回单层裁剪 → 0 红（单层保留最近层 inner，方向相反）。
- **B3** BAR-12 文案「P127 仍绿」与实测矛盾（P127 红 0..12 0.0111）→ 改文案并同步 `mut_bar_result.json`。
- **B4** 外层下沿 `136..148` 曾想做判据 → 距画布底 8 像素，「裁住」与「截断」同值 → 撤掉，记 LIM-9。
- **B5** 一次全量 `mut_bar` 在工具超时后未退出，又起第二个 → 并发互踩：**每例都红 P134 0.0153 与 M2-AH 1 条**，
  `BAR-6`（等价例）MISS，日志停在 `BAR-10`，`lumen_canvas.js` 残留 BAR-11 变异。
  处置：杀进程 → `git checkout` 两文件 → 重建 + `sync --apply` 回到 `4774670926f1acf1` →
  给 `mut_bar.py` 加单实例锁（`.csiv/_mut.lock`，pid 存活即 ABORT 退 4）与 restore build 结果检查。

## 7. 收口读数

`check_api` 297 / 0 FAIL、`check_paint` 142 / 红 0 / skip 0、`moon test` 346 / 346、
`check_skip` 5/5（SKIP_BASE 51→53）、契约 1.35.0 不变、`sync_api --check` fresh `4774670926f1acf1`。
