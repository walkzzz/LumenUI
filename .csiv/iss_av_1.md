# M2-AV 偏差取证 B1：LIM-9 的「画布底 8 像素」归因不成立

M2-AU 规格卡把外层下沿 `136..148` 撤掉时写的理由是：「画布高 = root 高（144），该带离画布底只有 8 像素，
裁住与画布截断读同一个 0」。M2-AV 起点实测推翻了这个归因。

## 实测 1：画布/Pillow 高度取盒表底，不是 root 高

`python .csiv/_probe_av.py`（`AV_DIRECT`：外层下 20 行 Text，`n20` 底 392）：

```
== AV_DIRECT == boxes=22 W=720 H=784
  probe outer  y  16..28  ink=0.0316
  probe outer  y 136..148 ink=0
  n7  Text x=12 y=126 w=336 h=19 vis=True clip='outer'
  n8  Text x=12 y=145 w=336 h=19 vis=False clip='outer'
```

`W=720 / H=784` 是 2x 逻辑尺寸 360×392；`assets/render/lumen_canvas.js` 的 `mount` 与 `tools/paint_layout.py`
的 `render` 都用 `max(b.y + b.h)` 算画布高。`root` 盒高 144，但画布高 392。136..148 距画布底 244 像素，
根本不在「画布底 8 像素」范围内。

## 实测 2：NEST_LONG 外层带恒 0 的真因是「没有可见越界子盒」

NEST_LONG 的 `outer` 下只有 `inner`；20 行 `n*` 挂在 `inner` 下。`inner` 视口 12..72 之外的 `n*` 全是 `vis=false`，
即使清掉 `clip` 也不会画；而可见的 `n1..n4` 最远只到 88，够不到 136..148。所以那条带「本来就没有东西」，
与画布底无关。M2-AU 的 `_probe_au3.py`「全清：136..148=0.0000」就是这个原因，不是截断。

## 修正后的样本与反事实

`AV_DIRECT` 直接把 20 行 Text 挂在 `outer` 下：`n7`（126..145）与视口（12..132）部分相交、`vis=true`，
是真正跨过 outer 下沿的直接子盒。Pillow 侧同一盒表出两张图：

```
python .csiv/_probe_av2.py
base    size=(720, 784)  16..28=0.0300  136..148=0.0000
noclip  size=(720, 784)  16..28=0.0300  136..148=0.0148
```

`0 -> 0.0148`：这一刀可判，且分辨力写进判据本身。

## 处置

- 规格卡 §6 记为 B1（minor）：不是代码缺陷，是「不可判」的归因错误；
- 新样本 AV_DIRECT + P136/P137 + 变异 BAR-13/BAR-14，收 LIM-9；
- 准出判据 E121 增加一条通则：**「画布底附近不可判」也要先核实画布高是怎么算的**，
  以及「外层下沿恒 0 先问有没有可见子盒跨过它」。
