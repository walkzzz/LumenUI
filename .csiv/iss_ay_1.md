# M2-AY 偏差取证 B1：固定近白阈值 ≥240 把浅色第三色整块当底色

LIM-8（M2-AT 记下）说「`third` 的底色判定用固定阈值三通道 ≥240，与底色 248 余量只有 8；
若出现 245 左右的浅灰边会被当底色读不到」。M2-AY 用 disabled Button 的底 `#f1f5f9 = (241,245,249)`
把这条限制做成了可复现样本 `LIGHT`（`ScrollView height:120` 内 `Button enabled:false width:336` + 6 行 Text，
state `disabled=b1`）。

`python .csiv/_probe_ay.py` 实测（右侧 12px 竖带，2x 采样）：

```
04_settings root   white=11328 near240=0    lt240=240  top=[229,231,235×192, 203,213,225×48]
10_feed     feed   white=7728  near240=0    lt240=144  top=[229,231,235×144]
BARTILE     bar    white=6784  near240=0    lt240=96   top=[229,231,235×96]
LIGHT       bar    white=2948  near240=1198 lt240=158  top=[241,245,249×1188, 203,213,225×116]
```

- 现有 12 屏 + BARTILE 竖带非白像素全部 <240（`near240=0`），旧阈值在现有语料上不误伤；
- `LIGHT` 的 1198 个非白 ≥240 像素里 1188 个是 disabled Button 底 `241,245,249`，旧 `isNear(≥240)` 整块当底色，
  `third` 只剩边框/抗锯齿 158 像素 —— 浅色第三色被漏读。

另记一条口径（不是缺陷）：`LIGHT` 用空 state 画出来是蓝底（`en:true`），因为 `enabled:false` 初值由
`init_disabled` 折进 state，`dispatch` 吃空串不会自动初始化；样本 state 写 `disabled=b1` 即得 `en=false`。

处置：`bars` 分类改为按已知色距离——`isBar = cdist(p,BAR_RGB) ≤6`，`isNear = cdist(p,BG_RGB) ≤3`
（`BG_RGB=(255,255,255)` 来自 Canvas `mount/figure` 的 `#ffffff`），其余为第三色。`LIGHT.third` 从 ~158 变为 1356 像素
（rgb `[237,242,247]`、y 12 起、共行 44.5）；P139 红/绿可判；BAR-15（容差 3→14）只红 P139，BAR-10（3→30）红 P131/P132/P139。
