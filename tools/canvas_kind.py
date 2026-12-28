# -*- coding: utf-8 -*-
"""canvas 侧「逐 kind」真像素采集（M2-AG，收 D90）。

D90 的形状（`audit_kind.py` 实测）：11 屏真语料只覆盖 13 个 kind，其中
Image 5 / ListTile 18 / Divider 5 / Dialog+mask 1 在 Pillow 侧都有像素判据，
而 canvas 侧**一条都没有**——`canvas_px.py` 只采 Tabs 段。

与 `canvas_px.py` 的分工：
- `canvas_px`：构造 8 档窄段 + 09_tabs，专供 P84–P89（Tabs 的兄弟判据）。
- 本文件：**真语料 11 屏原样画一遍**，按 kind 取局部读数，供 P90–P97。

一个关键前置（本段测出来的）：**采样区必须真的属于这个盒**。
`clip` 之外没有像素；`vis=false` 的盒在视口外，直接按盒矩形取样会读到邻居或页面背景
（f5/f6 的 `row2` 就是这么读出 0.019/0.037 的假数）。所以每个盒都返回 `cov`
（有效采样面积 / 盒面积），判据只认 `cov >= 0.9` 的样本——这与 D16「命中矩形要按 clip 求交」
是同一个道理，只是这次落在**观测侧**。

失败显式：找不到 chrome / `#px` 是 PENDING / JSON 解析不了 / 缺屏，都 `ok=false` + 原因，
`unmeasurable=true` 表示「这一次没能观测」（沿用 M2-AE 的三态口径）。
"""
import json
import os
import random
import shutil
import subprocess
import sys
from html import unescape as html_unescape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canvas_px  # noqa: E402  只借它的 _chrome()（LUMEN_CHROME 注入口径必须与 P84–P89 一致）

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_kind_probe.html")

# 要采的 kind。Column/Row/Stack 没有「可判的图形量」（它们的差异由盒表与文字判据承担）。
# M2-AH 加入 Text / Button：这两个 kind 的判据是「墨迹横向跨度 vs 声明宽度」，
# 与 P90–P97 的「面积占比」不是一类量，但采样区（盒 ∩ clip 链 ∩ 画布）与 `cov` 前置完全一样，
# 所以复用同一趟采集，而不是再起一次 chrome。
# M2-AK 加入 TextField（D94 的前半）：它的可判量是**占位符字宽**，而字与四边闭合的边框在同一个盒里。
# 解法不是给它写一套新采样，而是给 `spanOf` 多一个「横向内缩」档——边框贴边，内缩 5 逻辑像素后
# 中间带里只剩字。所以仍旧复用这一趟采集，并同时报**两档**（`inkW` 不内缩 / `inkWi` 内缩 5），
# 前者用来证明「不内缩时量到的是边框」，后者才是字的宽度。两档都是读数，判据只在后者上立。
# M2-AL 加入 Chart：图表八类元素（plot/axis/gridY/bar/label/title）的采样区与其它盒完全同构，
# 所以仍旧复用这一趟采集，按 `role` 取不同读数（柱量纵向跨度、标签量横向跨度、轴量覆盖率）。
# 图表屏不是 12 屏语料的一部分——它由 `collect(chart_spec=…)` 单独注入一屏 `CHART`，
# 因为语料是 Lumen 源、图表是数据 spec，两者走不同入口（见规格卡 D1）。
KINDS = ["Image", "ListTile", "Divider", "Dialog", "ScrollView", "Text", "Button", "TextField", "Chart", "Rich"]

JS = r"""
function clipRectOf(b, byId) {
  let r = { x0: 0, y0: 0, x1: 1e9, y1: 1e9 };
  let cid = b.clip;
  const seen = {};
  while (cid && byId[cid] && !seen[cid]) {
    seen[cid] = 1;
    const c = byId[cid];
    r.x0 = Math.max(r.x0, c.x); r.y0 = Math.max(r.y0, c.y);
    r.x1 = Math.min(r.x1, c.x + c.w); r.y1 = Math.min(r.y1, c.y + c.h);
    cid = c.clip;
  }
  return r;
}

function kindStats(cv, boxes, region, regions, rawProbes, pixProbes) {
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  const d = ctx.getImageData(0, 0, W, H).data;
  const at = (x, y) => { const i = (y * W + x) * 4; return [d[i], d[i + 1], d[i + 2]]; };
  const isInk = (p) => !(p[0] > 244 && p[1] > 244 && p[2] > 244);
  const maxX = Math.max.apply(null, boxes.map((b) => b.x + b.w));
  const sc = W / Math.max(1, maxX);
  const byId = {};
  boxes.forEach((b) => { byId[b.id] = b; });

  // 盒的有效采样区：盒矩形 ∩ 祖先裁剪 ∩ 画布
  const rectOf = (b) => {
    const cr = clipRectOf(b, byId);
    const x0 = Math.max(b.x, cr.x0), y0 = Math.max(b.y, cr.y0);
    const x1 = Math.min(b.x + b.w, cr.x1), y1 = Math.min(b.y + b.h, cr.y1);
    return { x0, y0, x1, y1 };
  };
  const cover = (b) => {
    const r = rectOf(b);
    const bw = Math.max(1, (r.x1 - r.x0) * (r.y1 - r.y0));
    return +(bw / Math.max(1, b.w * b.h)).toFixed(3);
  };
  // 在「有效区 ∩ 传入子区」上统计非白占比；同时返有效像素数
  const inkIn = (b, sx0, sy0, sx1, sy1) => {
    const r = rectOf(b);
    let ax0 = Math.max(r.x0, sx0), ay0 = Math.max(r.y0, sy0);
    let ax1 = Math.min(r.x1, sx1), ay1 = Math.min(r.y1, sy1);
    let px0 = Math.max(0, Math.round(ax0 * sc)), py0 = Math.max(0, Math.round(ay0 * sc));
    let px1 = Math.min(W, Math.round(ax1 * sc)), py1 = Math.min(H, Math.round(ay1 * sc));
    if (px1 <= px0 || py1 <= py0) return { r: null, n: 0 };
    let n = 0, k = 0;
    for (let y = py0; y < py1; y++) for (let x = px0; x < px1; x++) { n++; if (isInk(at(x, y))) k++; }
    return { r: n ? +(k / n).toFixed(3) : null, n: n };
  };
  const avgIn = (sx0, sy0, sx1, sy1) => {
    const px0 = Math.max(0, Math.round(sx0 * sc)), py0 = Math.max(0, Math.round(sy0 * sc));
    const px1 = Math.min(W, Math.round(sx1 * sc)), py1 = Math.min(H, Math.round(sy1 * sc));
    if (px1 <= px0 || py1 <= py0) return null;
    let n = 0, r = 0, g = 0, b2 = 0;
    for (let y = py0; y < py1; y++) for (let x = px0; x < px1; x++) {
      const p = at(x, y); n++; r += p[0]; g += p[1]; b2 += p[2];
    }
    return n ? [Math.round(r / n), Math.round(g / n), Math.round(b2 / n)] : null;
  };

  // M2-AH：墨迹的**横向跨度**（逻辑像素）。为什么单拎出来：`ink` 是面积占比，
  // 「字画得比声明宽度宽」和「字画得比声明宽度窄」在面积上可能给出同一个数，
  // 而字宽表的契约恰恰是**横向**的（判定「装得下」只看 x）。所以要量列跨度。
  // 底色取盒有效区内的众数色（不假设白底：Button 是白字蓝底，Modal 是遮罩换底）。
  // **只看纵向中间带**（h 的 20%–80%）：圆角的污染只在上下两端，
  // 按 `b.radius` 内缩是错的——Button 的圆角是绘制代码写死的 8，盒字段 radius 可能为 -1，
  // 于是内缩退化成 2、四角白底把跨度撑到盒宽（M2-AH 前两跑：13 个 Button 全报 inkW≈w）。
  // 中间带没有圆角，也不需要知道绘制端的半径，观测器不必抄一份绘制细节。
  // `ins` 只为**描边型**盒准备：Button 的 outline/secondary 变体是白底 + 1~2px 边框，
  // 边框贴着盒边，中间带也躲不开，横向不内缩就会量到「白底+边框」的整条盒宽。
  // 这是 kind 的属性（Button 可能带边框），不是绘制细节——所以按 kind 传值，不从盒字段猜。
  const spanOf = (b, ins) => {
    const r = rectOf(b);
    ins = ins || 0;
    const hh = r.y1 - r.y0;
    const px0 = Math.max(0, Math.round((r.x0 + ins) * sc));
    const px1 = Math.min(W, Math.round((r.x1 - ins) * sc));
    const py0 = Math.max(0, Math.round((r.y0 + hh * 0.2) * sc));
    const py1 = Math.min(H, Math.round((r.y0 + hh * 0.8) * sc));
    if (px1 <= px0 || py1 <= py0) return null;
    const hist = {};
    for (let y = py0; y < py1; y++) for (let x = px0; x < px1; x++) {
      const p = at(x, y); const k = p[0] + ',' + p[1] + ',' + p[2];
      hist[k] = (hist[k] || 0) + 1;
    }
    let bk = null, bn = -1;
    for (const k in hist) if (hist[k] > bn) { bn = hist[k]; bk = k; }
    const base = bk.split(',').map(Number);
    let x0 = 1e9, x1 = -1;
    for (let y = py0; y < py1; y++) for (let x = px0; x < px1; x++) {
      const p = at(x, y);
      if (Math.abs(p[0] - base[0]) + Math.abs(p[1] - base[1]) + Math.abs(p[2] - base[2]) > 60) {
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
      }
    }
    return x1 >= x0 ? +(((x1 - x0 + 1) / sc)).toFixed(2) : null;
  };

  // M2-AK：中间带、横向内缩区里**最暗**像素的亮度（0–255）。
  // 用来分「灰占位符」与「墨色真值」：绘制端写死 `b.ph ? '#9ca3af' : INK`，
  // 但观测器不该抄这两个常量——只说「这一盒的字最暗到多少」。字形是实心填充，
  // 中心必有整块纯色像素，抗锯齿只在边缘，所以最暗值 ≈ 真实字色而不是混出来的中间值。
  const darkMin = (b, ins) => {
    const r = rectOf(b);
    ins = ins || 0;
    const hh = r.y1 - r.y0;
    const px0 = Math.max(0, Math.round((r.x0 + ins) * sc));
    const px1 = Math.min(W, Math.round((r.x1 - ins) * sc));
    const py0 = Math.max(0, Math.round((r.y0 + hh * 0.2) * sc));
    const py1 = Math.min(H, Math.round((r.y0 + hh * 0.8) * sc));
    if (px1 <= px0 || py1 <= py0) return null;
    let m = 255;
    for (let y = py0; y < py1; y++) for (let x = px0; x < px1; x++) {
      const p = at(x, y); const l = (p[0] + p[1] + p[2]) / 3;
      if (l < m) m = l;
    }
    return +m.toFixed(1);
  };

  // M2-AI：`quadRatio(b)` —— 环带上「上左 / 上右 / 下左 / 下右」四片的非底色占比。
  // 口径来自定标实验 `.csiv/exp_mai2.py`（44 高按钮、312 宽）：
  //   环带 `d ∈ [8.5, 12]`（逻辑像素，**锚定 h=44**：语料里全部 Button 都是 44 高），
  //   并排除 `|dy| < 8.5` —— 这一条是关键：字的墨迹纵向只在 |dy| ≤ 8 内，
  //   排除之后「字」对四片的贡献**实测恒为 0**（`.csiv/exp_mai2.json` 的 `text` 行），
  //   于是这四片只可能被弧点亮。
  // 实测锚点：3/4 弧 → 上左 0.00、其余 0.37~0.38；整圈 → 四片 0.37~0.38；无弧 → 全 0。
  // 为什么不写绘制端的 `r = min(w,h)/2 - 12`：观测器抄了它，半径一改判据就得跟着改。
  // 这里只说「中心之外 8.5~12 这一圈、上下左右四片」——半径换算法不换形状。
  const modeOf = (b) => {
    const r = rectOf(b);
    const py0 = Math.max(0, Math.round((r.y0 + (r.y1 - r.y0) * 0.2) * sc));
    const py1 = Math.min(H, Math.round((r.y0 + (r.y1 - r.y0) * 0.8) * sc));
    const hist = {};
    for (let y = py0; y < py1; y++) for (let x = Math.max(0, Math.round(r.x0 * sc)); x < Math.min(W, Math.round(r.x1 * sc)); x++) {
      const p = at(x, y); const k = p[0] + ',' + p[1] + ',' + p[2];
      hist[k] = (hist[k] || 0) + 1;
    }
    let bk = null, bn = -1;
    for (const k in hist) if (hist[k] > bn) { bn = hist[k]; bk = k; }
    return bk ? bk.split(',').map(Number) : [255, 255, 255];
  };
  const dist30 = (p, q) => Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]) + Math.abs(p[2] - q[2]);
  const quadRatio = (b) => {
    const r = rectOf(b);
    const cx = (r.x0 + r.x1) / 2, cy = (r.y0 + r.y1) / 2;
    const base = modeOf(b);
    const n = [0, 0, 0, 0], hit = [0, 0, 0, 0];   // 0 上左 1 上右 2 下左 3 下右
    for (let y = Math.max(0, Math.round(r.y0 * sc)); y < Math.min(H, Math.round(r.y1 * sc)); y++) {
      for (let x = Math.max(0, Math.round(r.x0 * sc)); x < Math.min(W, Math.round(r.x1 * sc)); x++) {
        const dx = x / sc - cx, dy = y / sc - cy;
        if (Math.abs(dy) < 8.5) continue;
        const d = Math.sqrt(dx * dx + dy * dy);
        if (d < 8.5 || d > 12) continue;
        const q = (dy < 0 ? 0 : 2) + (dx < 0 ? 0 : 1);
        n[q]++;
        if (dist30(at(x, y), base) > 60) hit[q]++;
      }
    }
    return n.map((v, i) => (v ? +(hit[i] / v).toFixed(3) : null));
  };

  // M2-AL：一根柱的**墨迹纵向跨度**（柱顶到柱底，逻辑像素）。
  //
  // 为什么不复用 `spanOf`：它量横向跨度，对一根竖柱恒等于柱宽——柱高这个量在横向没有信息。
  // 为什么不取「盒内众数」当底色：柱盒内部几乎全是柱色，众数会把**墨**认成**底**，量出来恒为 0。
  // 基准色取「柱盒上方 4px、同一列」——那是 plot 的白底，与柱分离，且不抄绘制端的颜色常量
  // （观测器不持有被观测者的私有常量：抄了它，颜色一改判据就得跟着改）。
  // 横向只取中线一列：柱是 2 圆角矩形，左右两端有圆角；中线没有。
  // 纵向**不内缩**：柱顶与柱底正是要量的边界。
  const barSpan = (b) => {
    const r = rectOf(b);
    const cx = Math.round((r.x0 + r.x1) / 2 * sc);
    if (cx < 0 || cx >= W) return { inkH: null, top: null, bot: null };
    const yRef = Math.max(0, Math.round((r.y0 - 4) * sc));
    const base = at(cx, yRef);
    const y0 = Math.max(0, Math.round((r.y0 - 2) * sc));
    const y1 = Math.min(H - 1, Math.round((r.y1 + 2) * sc));
    let top = -1, bot = -1;
    for (let y = y0; y <= y1; y++) {
      if (dist30(at(cx, y), base) > 60) {
        if (top < 0) top = y;
        bot = y;
      }
    }
    if (top < 0) return { inkH: 0, top: null, bot: null };
    return {
      inkH: +((bot - top + 1) / sc).toFixed(2),
      top: +(top / sc).toFixed(2),
      bot: +(bot / sc).toFixed(2),
    };
  };

  // M2-AL：标签墨迹**溢出了自己的盒**没有——左右各向外看 k 逻辑像素，数非底色像素。
  // 底色取盒内众数（标签盒内绝大多数像素是底，字只占小半），所以不抄绘制端的任何颜色。
  const bleedOf = (b, k) => {
    const r = rectOf(b);
    const base = modeOf(b);
    const hh = r.y1 - r.y0;
    const py0 = Math.max(0, Math.round((r.y0 + hh * 0.2) * sc));
    const py1 = Math.min(H, Math.round((r.y0 + hh * 0.8) * sc));
    const x0 = Math.round(r.x0 * sc), x1 = Math.round(r.x1 * sc), kk = Math.round(k * sc);
    const cnt = (a, z) => {
      let n = 0;
      for (let y = py0; y < py1; y++) {
        for (let x = Math.max(0, a); x < Math.min(W, z); x++) {
          if (dist30(at(x, y), base) > 60) n++;
        }
      }
      return n;
    };
    return { bl: cnt(x0 - kk, x0), br: cnt(x1, x1 + kk) };
  };

  // M2-AN：**纵向**墨跨度（逻辑像素）。`spanOf` 量横向，对「一行字」正好，
  // 对「8×8 的圆点」只量到宽——圆点画成方块，宽度一模一样（P117 的假绿就是这么来的）。
  // 与 `barSpan` 的差别：那个只扫中线一列（柱是竖的），这个扫每一行（块状物没有「中线」）。
  const vspanOf = (b, k) => {
    const r = rectOf(b);
    const base = modeOf(b);
    const x0 = Math.max(0, Math.round((r.x0 + k) * sc)), x1 = Math.min(W, Math.round((r.x1 - k) * sc));
    const y0 = Math.max(0, Math.round((r.y0 - 2) * sc)), y1 = Math.min(H, Math.round((r.y1 + 2) * sc));
    let top = -1, bot = -1;
    for (let y = y0; y < y1; y++) {
      let hit = false;
      for (let x = x0; x < x1; x++) { if (dist30(at(x, y), base) > 60) { hit = true; break; } }
      if (hit) { if (top < 0) top = y; bot = y; }
    }
    if (top < 0) return 0;
    return +((bot - top + 1) / sc).toFixed(2);
  };

  // M2-AN：盒内某一纵向带里**最长连续非底色段**的宽（逻辑像素）。只给箭头用。
  // 三角形尖端朝上时上半的墨比下半窄——这是「方向」在像素上唯一的痕迹；
  // 没有它只能判「这里有墨」，而正反两个箭头都有墨（MAN-4 就是这么漏的）。
  const runWIn = (b, f0, f1) => {
    const r = rectOf(b);
    const base = modeOf(b);
    const y0 = Math.max(0, Math.round((r.y0 + (r.y1 - r.y0) * f0) * sc));
    const y1 = Math.min(H, Math.round((r.y0 + (r.y1 - r.y0) * f1) * sc));
    const x0 = Math.max(0, Math.round(r.x0 * sc)), x1 = Math.min(W, Math.round(r.x1 * sc));
    let best = 0;
    for (let y = y0; y < y1; y++) {
      let run = 0;
      for (let x = x0; x < x1; x++) {
        if (dist30(at(x, y), base) > 60) { run++; if (run > best) best = run; } else run = 0;
      }
    }
    return +(best / sc).toFixed(2);
  };

  // M2-AN：盒四角「接近纯白」的占比（0..1）。圆点的四角是白（圆内切于方盒），方点的四角是墨。
  //
  // 为什么不用 `inkIn`：它的底色是**盒内众数**，而圆点几乎全墨 → 众数就是墨 →
  // 量出来的是「白占比」（第一版读到 0.736，看着像「有墨」，其实是「四角是白」）。
  // 数能给两档、方向却是反的，这比量不出来更危险：判据一改方向，读数就从对变成错。
  // 所以这里不取参照色，直接按绝对亮度分白/非白（底色恒是页面白）。
  const WHITE_L = 250;
  const cornerWhite = (b) => {
    const r = rectOf(b), k = 3;
    const w4 = (x0, y0) => {
      let n = 0, tot = 0;
      for (let y = Math.max(0, Math.round(y0 * sc)); y < Math.min(H, Math.round((y0 + k) * sc)); y++) {
        for (let x = Math.max(0, Math.round(x0 * sc)); x < Math.min(W, Math.round((x0 + k) * sc)); x++) {
          const p = at(x, y); tot++;
          if ((p[0] + p[1] + p[2]) / 3 >= WHITE_L) n++;
        }
      }
      return tot ? n / tot : 0;
    };
    const v = [w4(r.x0, r.y0), w4(r.x1 - k, r.y0), w4(r.x0, r.y1 - k), w4(r.x1 - k, r.y1 - k)];
    return +(((v[0] + v[1] + v[2] + v[3]) / 4)).toFixed(3);
  };

  // M2-AN：沿盒**中线一行**数「非白」占比（0..1）。
  // 给细长盒用：1px 高的分隔线、1px 宽的边线、3px 宽的引用竖条。
  // `spanOf` 对这些盒失效——它取纵向中间带（h 的 20%~80%），h=1 时中间带是空的，恒 null。
  const rowCover = (b) => {
    const r = rectOf(b);
    const ym = Math.round(((r.y0 + r.y1) / 2) * sc);
    const x0 = Math.max(0, Math.round(r.x0 * sc)), x1 = Math.min(W, Math.round(r.x1 * sc));
    if (x1 <= x0) return null;
    let n = 0, tot = 0;
    for (let x = x0; x < x1; x++) {
      const p = at(x, ym); tot++;
      if ((p[0] + p[1] + p[2]) / 3 < WHITE_L) n++;
    }
    return tot ? +(n / tot).toFixed(3) : null;
  };

  const per = [];
  boxes.forEach((b) => {
    if (KINDS.indexOf(b.kind) < 0) return;
    const r = rectOf(b);    // M2-AH：浏览器侧的 advance 宽度（逻辑像素）。字宽表的契约是「声明 >= 任一端 advance」，
    // 只有把它量出来，「声明是保守的」才是读数而不是断言。
    // 注意用 `sc`（本文件算出的 设备像素/逻辑像素），不是绘制层的私有常量 `S`——
    // 观测器里没有 `S`（M2-AH 第一次跑就抛 ReferenceError: S is not defined）。
    const advOf = (bb) => {
      const lab = bb.label || '';
      if (!lab) return null;
      const bold = bb.wt && bb.wt >= 600 ? 'bold ' : '';
      ctx.font = bold + ((bb.size || 14) * sc) + 'px ' + window.LumenCanvas.FONT;
      return +(ctx.measureText(lab).width / sc).toFixed(2);
    };
    const o = {
      // M2-AL：`x`/`y` 是纯加法——图表的判据要在**逻辑坐标**上比较位置
      // （柱脚是否贴轴、标签区间是否相交、网格间距是否等距），
      // 而此前每个 kind 的可判量都是「盒内占比」，位置从来不参与。既有判据不读这两列。
      id: b.id, kind: b.kind, x: b.x, y: b.y, w: b.w, h: b.h, vis: !!b.vis, clip: b.clip || '',
      radius: b.radius, fit: b.fit, sub: b.sub, tr: b.tr, sec: !!b.sec,
      label: b.label || '', size: b.size || 14,
      cov: cover(b),
      ink: inkIn(b, r.x0, r.y0, r.x1, r.y1).r,
      // M2-AR：右内缩 8px 的墨比。最右 8px 是**装饰带**：ScrollView 的滚动条落在
      // `x1-8..x1-4`，尾随锚点靠 `x1-2`。凡「这块内容有没有被画出来」的判据都该读这一档，
      // 否则条一盖，`ink` 就在「内容没画」时也 >0（10_feed 的 f6 由 0→0.048 就是这么来的）。
      // 窄盒（w ≤ 8）退化回全量——不为一个没有样本的分支返回 null。
      inkR: (r.x1 - 8 > r.x0) ? inkIn(b, r.x0, r.y0, r.x1 - 8, r.y1).r : inkIn(b, r.x0, r.y0, r.x1, r.y1).r,
      inkW: spanOf(b, b.kind === 'Button' ? 3 : 0),
      adv: advOf(b),
      ld: !!b.ld,
    };
    if (b.kind === 'Button') {
      // M2-AI：`ld` 是盒表第 32 字段（声明态）；`quad` 是它的**像素后果**。
      // 「字还在不在」直接用 `inkW`（横向跨度）：字 ≥ 60，弧 ≈ 20，空 ≈ 0，三档分得很开。
      o.quad = quadRatio(b);
    }
    if (b.kind === 'Image') {
      const k = 5;                                  // 角格 5 逻辑像素见方
      const c = (x, y) => inkIn(b, x, y, x + k, y + k).r;
      o.tl = c(r.x0, r.y0); o.tr = c(r.x1 - k, r.y0);
      o.bl = c(r.x0, r.y1 - k); o.br = c(r.x1 - k, r.y1 - k);
      const cx = (r.x0 + r.x1) / 2, cy = (r.y0 + r.y1) / 2, k2 = 6;
      o.center = inkIn(b, cx - k2 / 2, cy - k2 / 2, cx + k2 / 2, cy + k2 / 2).r;
      o.centerAvg = avgIn(cx - k2 / 2, cy - k2 / 2, cx + k2 / 2, cy + k2 / 2);
    }
    if (b.kind === 'ListTile') {
      const ym = (r.y0 + r.y1) / 2;
      // M2-AR：右界从 `x1-4` 收到 `x1-8`。最右 8px 是**装饰带**（ScrollView 滚动条
      // 落在 `x1-8..x1-4`、尾随锚点靠 `x1-2`），它不属于「行内容」——1.34.0 时
      // 这条带是空的，所以旧右界（-4）一直是绿的；`10_feed` 有了条之后 row2 立刻读到 0.012。
      // 收 8px 不是放松：判据问的是「行内容有没有墨」，而不是「盒里任何位置有没有墨」。
      o.row1 = inkIn(b, r.x0 + 8, r.y0 + 4, r.x1 - 8, ym).r;
      o.row2 = inkIn(b, r.x0 + 8, ym, r.x1 - 8, r.y1 - 4).r;
      o.trArea = inkIn(b, r.x1 - b.w * 0.28, r.y0 + 4, r.x1 - 2, r.y1 - 4).r;
    }
    if (b.kind === 'Dialog') {
      o.innerAvg = avgIn(r.x0 + 8, r.y0 + 8, r.x1 - 8, r.y1 - 8);
      o.outerAvg = avgIn(0, 0, W / sc, Math.max(1, r.y0 - 2));
    }
    if (b.kind === 'TextField') {
      // M2-AK（D94 前半）：同一个盒里有两类墨——占位符字与四边闭合的边框。
      // `inkW` 不内缩，必然量到左右竖边（值 ≈ 盒宽）；`inkWi` 内缩 5 逻辑像素后只剩字。
      // 两档都报：差值本身就是「不内缩会量错」的实测证据，而不是靠注释断言。
      o.inkWi = spanOf(b, 5);
      o.ph = !!b.ph;
      o.dark = darkMin(b, 5);
      // 边框存在性：中间带里、左右各 1 逻辑像素内是否为非底色（框线色 vs 白底）
      const ym0 = r.y0 + (r.y1 - r.y0) * 0.35;
      const ym1 = r.y0 + (r.y1 - r.y0) * 0.65;
      o.edgeL = inkIn(b, r.x0, ym0, r.x0 + 1, ym1).r;
      o.edgeR = inkIn(b, r.x1 - 1, ym0, r.x1, ym1).r;
    }
    if (b.kind === 'Chart') {
      // M2-AL：八类元素按 role 取各自可判的量。`role`/`val` 直接来自盒表（第 33/34 字段），
      // 观测器**不重算**语义值——重算就等于把编译器抄了一份，两份必然漂。
      o.role = b.role || '';
      o.val = b.val || 0;
      // `avg`：盒内平均亮度。**不抄绘制端的颜色常量**，只报「这一格有多深」——
      // 「柱必须比网格深」是层次关系，不是某个色值（DAL-5 的实测缺口就出在这里：
      //  原判据只比「与底色的差」，柱改成与网格同色的浅灰后 inkH 仍然对，全绿）。
      // 细盒（网格/轴，h < 3）取整盒：中间带对 1px 高的盒取整后是空区，avg 会变 NaN。
      const thin = (r.y1 - r.y0) < 3;
      const _av = avgIn(r.x0 + 1, thin ? r.y0 : r.y0 + (r.y1 - r.y0) * 0.2,
                        r.x1 - 1, thin ? r.y1 : r.y0 + (r.y1 - r.y0) * 0.8);
      o.avg = _av ? +((_av[0] + _av[1] + _av[2]) / 3).toFixed(1) : null;
      if (b.role === 'bar') {
        const s = barSpan(b);
        o.inkH = s.inkH;
        o.top = s.top;
        o.bot = s.bot;
      }
      if (b.role === 'labelX' || b.role === 'labelY') {
        o.inkWi = spanOf(b, 1);
      }
      if (b.role === 'labelX') {
        // 溢出：`spanOf` 只在盒内量，字画大了被盒边裁掉，读出来恒 ≤ w ——「出盒」在盒内的
        // 采样面上根本不存在（DAL-4 实测：字号 10→14 仍全绿）。所以从盒左右各向外看 6，
        // 底色取盒内众数，中途出现非底色即墨溢出。6 是实测空隙的一半（槽 38 − 盒 20 = 18/2 = 9）。
        o.bl = bleedOf(b, 6).bl;
        o.br = bleedOf(b, 6).br;
      }
      if (b.role === 'axisX') {
        // 零基线：横轴盒内墨迹覆盖率（1px 高的深色线，整条应是墨）
        o.inkAxis = inkIn(b, r.x0, r.y0, r.x1, r.y1).r;
      }
      if (b.role === 'gridY') {
        // 网格线也是 1px 高：覆盖率用来区分「画了」与「画在别处」
        o.inkGrid = inkIn(b, r.x0, r.y0, r.x1, r.y1).r;
      }
    }
    if (b.kind === 'Rich') {
      // M2-AN：两种源语言共用这一个采集分支——判据要的量与 Chart 高度重合
      // （位置 + 覆盖率 + 一两个跨度），差别只在 role 的命名。
      // 盒字段 `x`/`y`/`w`/`h` 是**盒层**证据（P118/P121/P124 全在盒层判），像素只加四种新观测。
      o.role = b.role || '';
      const thin = (r.y1 - r.y0) < 3;
      const _av = avgIn(r.x0 + 1, thin ? r.y0 : r.y0 + (r.y1 - r.y0) * 0.2,
                        r.x1 - 1, thin ? r.y1 : r.y0 + (r.y1 - r.y0) * 0.8);
      o.avg = _av ? +((_av[0] + _av[1] + _av[2]) / 3).toFixed(1) : null;
      if (o.role !== 'md_page' && o.role !== 'mm_page') {
        o.inkWi = spanOf(b, 1);
        o.vspan = vspanOf(b, 1);
        // 盒内最暗像素（≈ 真字色，抗锯齿只在边缘）。P116/P119 靠它判「墨够深」，
        // 而不是靠 `avg`——`avg` 把字和底混在一起，代码块的字与底只差 2.3，判不动。
        o.dark = darkMin(b, 1);
      }
      if (o.role === 'md_bullet') { o.cornerWhite = cornerWhite(b); }
      if (o.role === 'mm_arrow') {
        o.inkWTop = runWIn(b, 0.0, 0.4);
        o.inkWBot = runWIn(b, 0.6, 1.0);
      }
      if (o.role === 'md_code_block') {
        const ia = avgIn(r.x0 + 4, r.y0 + 4, r.x1 - 4, r.y1 - 4);
        o.innerAvg = ia ? +((ia[0] + ia[1] + ia[2]) / 3).toFixed(1) : null;
      }
      // 细长盒的另一把尺：中线一行的非白占比（P118 的竖条 / P120 的分隔线 / P122 的边线）。
      if (o.role === 'md_hr' || o.role === 'md_quote_bar' || o.role === 'md_bullet'
          || o.role === 'mm_edge_v' || o.role === 'mm_edge_h') {
        o.rowCover = rowCover(b);
      }
    }
    per.push(o);
  });

  // M2-AR：滚动条按**条色**统计（(148,163,184)±6），不按「非白」。
  // 10_feed 的 ListTile 分隔线 (229,231,235) 就落在同一条竖带上、仍在 isInk 阈值内：
  // 按墨读会读到 78（分隔线），按色读才是 128（barY=52 → 逻辑 64）。两条读数差 50 像素，
  // 所以这里的口径是「读值」而不是「读大概」（E79 的同类纪律）。
  // 扫的范围是壳内右侧 12 逻辑像素（条最宽 6 + 右边距 4 = 10，留 2 像素抗锯齿余量）。
  const BAR_RGB = [148, 163, 184];
  // M2-AY：按已知色的距离分类，不用固定亮度阈值（LIM-8：旧 isNear 是「三通道都 ≥240」，
  // 它把 241/245/249 的 disabled Button 底也当底，距离底色上限只剩 8 的余量。）
  // 画布页底是纯白（LumenCanvas 的 mount/figure 填 '#ffffff'）：与白距离 ≤3 判底，
  // 与条色距离 ≤6 判条，其余都是第三色。
  const BG_RGB = [255, 255, 255];
  const BAND_BG_TOL = 3;
  const cdist = (p, c) => Math.max(Math.abs(p[0] - c[0]), Math.abs(p[1] - c[1]), Math.abs(p[2] - c[2]));
  const isBar = (p) => cdist(p, BAR_RGB) <= 6;
  const bars = {};
  for (const b of boxes) {
    if (b.kind !== 'ScrollView') continue;
    const bx0 = Math.max(0, Math.round((b.x + b.w - 12) * sc));
    const bx1 = Math.min(W, Math.round((b.x + b.w) * sc));
    const by0 = Math.max(0, Math.round(b.y * sc));
    const by1 = Math.min(H, Math.round((b.y + b.h) * sc));
    // M2-AT：带内「第三色」——既不是条色（±6），也不是底色（三通道都 ≥240 的近白）。
    // 由来：ListTile 的分隔线 (229,231,235) 就落在同一条竖带里，它与条色差 81、与底色差 19，
    // 两边都不沾。原来的 cov 只能报「这一带有多少条色」，报不出「带里还有别的东西」，
    // 所以「带里出现第三种同色像素」这条限制（LIM-6）只能在文档里认。
    // 现在按**行**分类：一行里有条色 → barRow；有条色之外的非底像素 → thirdRow；两者都有 → bothRow。
    // 抗锯齿会在条的边缘那一两行造出中间色，所以 bothRow 允许很小（≤2 逻辑行），
    // 而 thirdRow 是实体（分隔线一般有 5 行以上）。
    const isNear = (p) => cdist(p, BG_RGB) <= BAND_BG_TOL;
    let n = 0, k = 0, top = null, bot = null, left = null, right = null;
    let rowsBar = 0, rowsThird = 0, rowsBoth = 0;
    let tn = 0, tr = 0, tg = 0, tb = 0, ttop = null, tbot = null;
    for (let y = by0; y < by1; y++) {
      let kb = 0, kt = 0;
      for (let x = bx0; x < bx1; x++) {
        n++;
        const p = at(x, y);
        if (isBar(p)) {
          k++;
          kb++;
          if (top === null) top = y;
          bot = y;
          if (left === null || x < left) left = x;
          if (right === null || x > right) right = x;
        } else if (!isNear(p)) {
          kt++;
          tn++; tr += p[0]; tg += p[1]; tb += p[2];
          if (ttop === null) ttop = y;
          tbot = y;
        }
      }
      if (kb && kt) rowsBoth++;
      else if (kb) rowsBar++;
      else if (kt) rowsThird++;
    }
    // M2-AS：视口**下沿以下**同一竖带的条色（12 逻辑像素）。
    // 为什么需要它：`barH` 被算成比视口高时（`if th > vh` 那一支不执行），条会溢出视口——
    // 盒内的 `bot` 读不出「多出来那截」，因为盒内采样到此为止。P130a 用这个读数判「不溢出」。
    const sy0 = by1;
    const sy1 = Math.min(H, by1 + Math.round(12 * sc));
    let sn = 0, sk = 0;
    for (let y = sy0; y < sy1; y++) {
      for (let x = bx0; x < bx1; x++) {
        sn++;
        if (isBar(at(x, y))) sk++;
      }
    }

    // M2-AX：溢出量 overPx —— 从盒下沿往下的**连续条色行**（逻辑像素，上限 24）。
    // LIM-7：旧 `spill` 只看盒下 12 像素，溢出 16 时它读到 0.3333（和条盖满 12px 一样），
    // 报不出「溢出多少」。这里从紧邻盒底那一行起数连续条色行，超过 12 也照数
    // （上限 24 = BAR_MIN：去掉钳位后 barH 最大 24，vh≥0 时最大溢出不超过 24）；
    // 遇第一行非条色就停，不会被下方兄弟 ScrollView 的条串味（BARSTYLE 的 gap 8 会截断）。
    const overMax = Math.round(24 * sc);
    let overRows = 0;
    for (let y = by1; y < Math.min(H, by1 + overMax); y++) {
      let rowBar = false;
      for (let x = bx0; x < bx1; x++) {
        if (isBar(at(x, y))) { rowBar = true; break; }
      }
      if (!rowBar) break;
      overRows++;
    }
    const overPx = +(overRows / sc).toFixed(2);

    // 一律换回**逻辑坐标**（观测器的判据与调用方都按逻辑像素说话）：
    // 左缘用 floor、右缘用 ceil，读数保守（宁可报宽一格，也不让「差 1 像素」被 2x 采样吃掉）。
    bars[b.id] = {
      overPx: overPx,
      spill: sn ? +(sk / sn).toFixed(4) : null,
      third: {
        n: tn,
        rgb: tn ? [Math.round(tr / tn), Math.round(tg / tn), Math.round(tb / tn)] : null,
        top: ttop === null ? null : +(ttop / sc).toFixed(2),
        bot: tbot === null ? null : +((tbot + 1) / sc).toFixed(2),
        rowsThird: +(rowsThird / sc).toFixed(2),
        rowsBoth: +(rowsBoth / sc).toFixed(2),
      },
      cov: n ? +(k / n).toFixed(4) : null,
      top: top === null ? null : +(top / sc).toFixed(2),
      bot: bot === null ? null : +((bot + 1) / sc).toFixed(2),
      left: left === null ? null : +(left / sc).toFixed(2),
      right: right === null ? null : +((right + 1) / sc).toFixed(2),
      barH: b.barH, barY: b.barY, bar: b.bar,
    };
  }

  const whole = inkIn({ x: 0, y: 0, w: W / sc, h: H / sc, clip: '' }, 0, 0, W / sc, H / sc);
  // M2-AP：指定纵向条带（逻辑坐标）上的墨占比。虚拟盒只用来借 rectOf 的求交，
  // 所以它的 y/h 就是条带本身、clip 为空——否则会被祖先裁剪再算一次。
  let regionInk = null;
  if (region && region.y1 > region.y0) {
    const vb = { x: 0, y: region.y0, w: W / sc, h: region.y1 - region.y0, clip: '' };
    regionInk = +inkIn(vb, 0, region.y0, W / sc, region.y1).r.toFixed(4);
  }
  // M2-AQ：多条纵向条带（每条 {y0,y1}）。嵌套裁剪要同时在「外层视口之上」与「该画的那一段」读数，
  // 一条 `region` 不够。读数一律走整屏条带、不乘以任何盒，所以不受观测器自己的裁剪影响。
  let regionInks = null;
  if (regions && regions.length) {
    regionInks = regions.map((rg) => {
      const vb = { x: 0, y: rg.y0, w: W / sc, h: rg.y1 - rg.y0, clip: '' };
      return +inkIn(vb, 0, rg.y0, W / sc, rg.y1).r.toFixed(4);
    });
  }
  // M2-AQ：`rawProbes`=[{id,y0,y1}] —— **盒矩形 ∩ 子带**，但**不**∩ 祖先裁剪。
  // 为什么不用 inkIn（它走 rectOf，会把祖先裁剪算进采样区）：观测器自己算裁剪，就没法判
  // 「绘制层到底裁没裁」——它必然读到 0（E115 通则 3「cov 不是证据」的同一类假绿）。
  const rawInk = (id, y0, y1) => {
    const b = boxes.filter((x) => x.id === id)[0];
    if (!b || y1 <= y0) return null;
    const px0 = Math.max(0, Math.round(b.x * sc));
    const px1 = Math.min(W, Math.round((b.x + b.w) * sc));
    const py0 = Math.max(0, Math.round(y0 * sc));
    const py1 = Math.min(H, Math.round(y1 * sc));
    if (px1 <= px0 || py1 <= py0) return null;
    let n = 0, k = 0;
    for (let y = py0; y < py1; y++) for (let x = px0; x < px1; x++) { n++; if (isInk(at(x, y))) k++; }
    return n ? +(k / n).toFixed(4) : null;
  };
  let probes = null;
  if (rawProbes && rawProbes.length) {
    probes = rawProbes.map((p) => ({ id: p.id, y0: p.y0, y1: p.y1, ink: rawInk(p.id, p.y0, p.y1) }));
  }
  // M2-BA：`pixProbes`=[{name,x,y}] —— 按**逻辑坐标**取一个像素块的中心色。
  // 颜色判据（如「蒙灰后的主色」）用 ink 比率分不出来；点取在块中心，2x 采样下不会落到边界上。
  let pix = null;
  if (pixProbes && pixProbes.length) {
    pix = {};
    for (const pp of pixProbes) {
      const px = Math.max(0, Math.min(W - 1, Math.floor(pp.x * sc + sc / 2)));
      const py = Math.max(0, Math.min(H - 1, Math.floor(pp.y * sc + sc / 2)));
      pix[pp.name] = at(px, py);
    }
  }
  return { W: W, H: H, sc: sc, n: boxes.length, screenInk: whole.r, regionInk: regionInk,
           regionInks: regionInks, probes: probes, boxes: boxes, bars: bars, pix: pix,
           screenAvg: avgIn(0, 0, W / sc, H / sc), per: per };
}
"""

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff}#grid{display:flex;flex-wrap:wrap;gap:8px}
canvas{outline:1px solid #eee}</style></head><body>
<div id="grid"></div><div id="kind_stats"></div><pre id="px">PENDING</pre>
<script src="../assets/render/lumen_api.js"></script>
<script src="../assets/render/lumen_canvas.js"></script>
<script>
const KINDS = %s;
%s
// M2-AM：**多个**图表样本（数组）。此前是单值 `CHART_SPEC`——那让「step>1」的抽稀分支
// 在缺省样本下不可达（8 个两字标签 → 槽 38 > 标签 20 → step=1），像素层永远只验「一个都不抽」。
const CHART_SPECS = %s;
// M2-AN：两种源语言的样本各一份（`null` = 这一屏不采）。
const MD_SRC = %s;
const MM_SRC = %s;
// M2-AP：滚动屏。每条 {name, state, tag, region}——拿语料的源 + 状态串走 lumen_dispatch，
// 得到的就是**带偏移的盒表**（偏移已折算进 y / vis / clip，见规格卡 D1）；
// `region` 让观测器额外报一条「指定纵向条带上的墨占比」，那是唯一能证明
// 「绘制层真的按 vis 裁掉了滚出部分」的读数（`cov` 只是盒∩clip 的算术，不是证据）。
const SCROLL_SPECS = %s;
// M2-AQ：嵌套滚动的样本。与 SCROLL 同构，但源文本**内联**（不进语料）——
// 嵌套屏要两处状态同时给偏移，语料里没有这一屏，而加第 13 屏会让 127 项 paint 与 284 项 api 基线全漂。
// 每条 {tag, source, state, regions:[{y0,y1}], rawProbes:[{id,y0,y1}]}。
const NEST_SPECS = %s;
(function () {
  const corpus = JSON.parse(window.lumen_corpus());
  const screens = corpus.map((c) => ({
    tag: c.name, screen: 'KIND ' + c.name,
    boxes: JSON.parse(window.lumen_render(c.source)).boxes,
  }));
  if (typeof window.lumen_chart === 'function') {
    // M2-AL：图表屏不在 12 屏语料里（语料是 Lumen 源），单独注入。
    // 盒表与 lumen_render 的盒**逐字段同构**，所以后面那条「按 canvas 数量对屏」的老代码不用改。
    // M2-AM：第一屏仍叫 `CHART`（P110–P114 读的就是这个名字），后续 `CHART2`、`CHART3`…
    for (let ci = 0; ci < CHART_SPECS.length; ci++) {
      const cr = JSON.parse(window.lumen_chart(CHART_SPECS[ci]));
      screens.push({
        tag: 'CHART' + (ci ? ci + 1 : ''),
        screen: 'CHART chart ' + ci,
        boxes: cr.boxes,
      });
    }
  }
  // M2-AN：markdown / mermaid 都是「源文本 → 盒表」，所以注入方式与 CHART 完全同构：
  // 拿到 boxes 就 push 一屏，后面的采集成对屏的代码一行都不用改。
  if (MD_SRC && typeof window.lumen_markdown === 'function') {
    const mr = JSON.parse(window.lumen_markdown(MD_SRC));
    screens.push({ tag: 'MD', screen: 'MD markdown', boxes: mr.boxes });
  }
  if (MM_SRC && typeof window.lumen_mermaid === 'function') {
    const gr = JSON.parse(window.lumen_mermaid(MM_SRC));
    screens.push({ tag: 'MM', screen: 'MM mermaid', boxes: gr.boxes });
  }
  // M2-AP：与 CHART / MD / MM 完全同构——拿到 boxes 就 push 一屏，后面的采集代码一行不用改。
  // `x=y=-9` 落在任何盒之外，动作不触发（handled=false），只走「状态 → clamp → apply_scroll」。
  for (const sc of SCROLL_SPECS) {
    const cd = corpus.find((c) => c.name === sc.name);
    if (!cd || typeof window.lumen_dispatch !== 'function') continue;
    const dr = JSON.parse(window.lumen_dispatch(cd.source, sc.state || '', -9, -9));
    screens.push({
      tag: sc.tag, screen: 'SCROLL ' + sc.name + ' ' + (sc.state || '(none)'),
      boxes: dr.boxes, region: sc.region || null,
    });
  }
  // M2-AQ：与 SCROLL 完全同构——拿到 boxes 就 push 一屏；`regions`/`rawProbes` 随屏带下去。
  for (const ns of NEST_SPECS) {
    if (typeof window.lumen_dispatch !== 'function') continue;
    const dr = JSON.parse(window.lumen_dispatch(ns.source, ns.state || '', -9, -9));
    screens.push({
      tag: ns.tag, screen: 'NEST ' + ns.tag + ' ' + (ns.state || '(none)'),
      boxes: dr.boxes, regions: ns.regions || null, rawProbes: ns.rawProbes || null,
      pixProbes: ns.pixProbes || null,
    });
  }
  window.LumenCanvas.mount(screens, 'grid', 'kind_stats');
  const cvs = document.querySelectorAll('#grid canvas');
  const out = { ok: true, screens: {} };
  for (let i = 0; i < screens.length; i++) {
    const cv = cvs[i];
    if (!cv) { out.ok = false; out.why = 'canvas 数量不足：' + cvs.length + '/' + screens.length; break; }
    try { out.screens[screens[i].tag] = kindStats(cv, screens[i].boxes, screens[i].region, screens[i].regions, screens[i].rawProbes, screens[i].pixProbes); }
    catch (e) { out.ok = false; out.why = 'kindStats 失败 @' + screens[i].tag + '：' + e; break; }
  }
  document.getElementById('px').textContent = JSON.stringify(out);
})();
</script></body></html>
"""


# M2-AN 的两个**缺省**样本。放这里而不是 check_paint：观测器与判据必须看同一份源文本，
# 否则「判据绿」只说明判据与样本处得好，不说明编译器对。
#
# 这两份样本是**故意做难**的，每一行都在打一条规则：
#   标题 1–3 级（字号三档都要出现，P116 才有可比的三个点）、
#   `**粗**` / `` `码` `` / `[文](url)` 三种行内、
#   一段长到必须折行（> 328/14 = 23 字）、一个无序项 + 一个有序项、一个引用、一个代码块、一条分隔线。
MD_SAMPLE = (
    "# 标题一\n"
    "## 标题二\n"
    "### 标题三\n"
    "这是一段足够长的正文，用来验证折行规则在超过内容宽度时会换行而不是溢出边界。\n"
    "短段：**粗体** 与 `代码` 与 [链接](https://example.com/x)。\n"
    "- 无序项\n"
    "1. 有序项\n"
    "> 引用一行\n"
    "```\n"
    "let x = 1\n"
    "```\n"
    "---\n"
)

# mermaid 的样本同样做难：四层结构、四种节点形状、三种边、带标签的边、两条汇聚边。
# 层距 / 节点宽 / 抽稀三件事都要在这一屏里出现真实分支（`slot` 小于节点署名宽时才裁宽）。
MM_SAMPLE = (
    "graph TD\n"
    "A[开始] --> B(处理)\n"
    "B --> C{判断}\n"
    "C -->|是| D((结束))\n"
    "C -.-> E[异常]\n"
    "B --> F[旁路]\n"
    "F --- D\n"
)

def _norm_specs(chart_spec):
    """把 `chart_spec` 归一成 list。单值仍是单屏（`CHART`），多值依次 `CHART` / `CHART2` / …

    M2-AM 的 D1：**不把缺省样本换成 12 点**——那会让 P110–P114 的读数（柱高表、网格间距、
    `vmax`）全部作废。多屏是加法：老样本留在 `CHART`，新样本进 `CHART2`。
    """
    if not chart_spec:
        return []
    if isinstance(chart_spec, str):
        return [chart_spec]
    return [s for s in chart_spec if s]


def _build_html(kinds=None, chart_spec=None, rich=None, scroll_spec=None, nest_spec=None):
    rich = rich or {}
    return HTML % (
        json.dumps(kinds or KINDS, ensure_ascii=False),
        JS,
        json.dumps(_norm_specs(chart_spec), ensure_ascii=False),
        json.dumps(rich.get("md"), ensure_ascii=False),
        json.dumps(rich.get("mm"), ensure_ascii=False),
        json.dumps(scroll_spec or [], ensure_ascii=False),
        json.dumps(nest_spec or [], ensure_ascii=False),
    )


def collect(timeout_ms=30000, kinds=None, chart_spec=None, rich=None, scroll_spec=None,
            nest_spec=None):
    """返回 {ok, screens:{name:{W,H,sc,screenInk,screenAvg,per:[…]}}, why, unmeasurable}。

    `kinds` 允许调用方换采样面（M2-AH 要看 Text/Button）；缺省仍是 `KINDS`，
    所以 P90–P97 的样本集不受影响。
    `chart_spec` 接受 str 或 list（M2-AM）：str 单屏、list 多屏。
    `scroll_spec`（M2-AP）：[{name, state, tag, region}]，把语料源 + 状态串交给
    `lumen_dispatch` 得到**带偏移的盒表**再画——偏移不改语料、不改契约（规格卡 D4）。
    `nest_spec`（M2-AQ）：[{tag, source, state, regions, rawProbes}]，源文本内联（不进语料）。
    返回的面 `obj["nest"]` 与 `obj["scroll"]` 并列，同样是独立样本面（B4）。
    """
    chrome = canvas_px._chrome()
    if not chrome:
        env = (os.environ.get("LUMEN_CHROME") or "").strip()
        why = "chrome-missing：找不到 Chrome/Chromium"
        if env:
            why += "（LUMEN_CHROME=%s）" % env
        return {"ok": False, "why": why, "screens": {}, "unmeasurable": True}
    try:
        os.makedirs(os.path.dirname(PROBE), exist_ok=True)
        with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
            f.write(_build_html(kinds, chart_spec, rich, scroll_spec, nest_spec))
    except Exception as e:
        return {"ok": False, "why": "探针页写不出来：" + repr(e), "screens": {}}

    prof = os.path.join(os.environ.get("TEMP", "."), "kind_%d" % random.randint(1, 10 ** 7))
    url = "file:///" + PROBE.replace("\\", "/")
    try:
        r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1400,900",
                            "--virtual-time-budget=20000", "--user-data-dir=" + prof,
                            "--dump-dom", url],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout_ms / 1000.0)
    except subprocess.TimeoutExpired:
        return {"ok": False, "why": "chrome 超时（%d ms）" % timeout_ms, "screens": {}}
    finally:
        shutil.rmtree(prof, ignore_errors=True)

    dom = r.stdout or ""
    i = dom.find('<pre id="px">')
    if i < 0:
        return {"ok": False, "why": "dump-dom 里没有 #px（chrome rc=%d）" % r.returncode,
                "screens": {}}
    j = dom.find("</pre>", i)
    body = dom[i + len('<pre id="px">'):j].strip()
    if body in ("PENDING", ""):
        return {"ok": False, "why": "探针页没跑完（#px 仍是 PENDING）", "screens": {}}
    try:
        # `--dump-dom` 输出的是 HTML 序列化结果：`&` `<` `>` 会被写成 `&amp;` `&lt;` `&gt;`。
        # 不还原就会把 `A&amp;B` 当成 label（M2-AH 的 adv 表第一跑少了 & < > 三项）。
        obj = json.loads(html_unescape(body))
    except Exception as e:
        return {"ok": False, "why": "统计 JSON 解析失败：" + repr(e), "screens": {}}
    obj.setdefault("screens", {})
    # M2-AP：滚动屏是**独立样本面**，从 `screens` 拆到 `scroll`。
    # 为什么必须拆：既有判据（M2-AG 的「ListTile 单行 21 盒」、M2-AH 的「43 个 label」）
    # 是**按 kind 遍历全部屏**的——多挂 3 屏等于改了它们的样本集，
    # 「新增一条判据」悄悄变成「改掉一批老判据的输入」（B4，实测 4 条老判据当场变红）。
    scroll_tags = {s.get("tag") for s in (scroll_spec or []) if s.get("tag")}
    obj["scroll"] = {k: obj["screens"].pop(k) for k in list(obj["screens"]) if k in scroll_tags}
    # M2-AQ：嵌套屏同样是独立样本面 `nest`，理由与 scroll 一字不差（B4）。
    nest_tags = {s.get("tag") for s in (nest_spec or []) if s.get("tag")}
    obj["nest"] = {k: obj["screens"].pop(k) for k in list(obj["screens"]) if k in nest_tags}
    # M2-AM：底线从「11 屏」抬到「11 屏 + 图表屏数」。
    # 原来的 `< 11` 是宽松底线（12 语料少一屏也过）——单图表时它被 13 屏盖住，
    # 多图表时「少一屏」就会被它放过。期望值必须跟着样本数走。
    want = (11 + len(_norm_specs(chart_spec)) + (1 if (rich or {}).get("md") else 0)
            + (1 if (rich or {}).get("mm") else 0) + len(scroll_tags) + len(nest_tags))
    got = len(obj["screens"]) + len(obj["scroll"]) + len(obj["nest"])
    if got < want:
        why = obj.get("why") or ""
        return {"ok": False, "why": "缺屏：只拿到 %d/%d%s" % (got, want,
                                                          ("；" + why) if why else ""),
                "screens": obj["screens"], "scroll": obj["scroll"], "nest": obj["nest"]}
    return obj


if __name__ == "__main__":
    ks = None
    if len(sys.argv) > 1 and sys.argv[1] == "--kinds":
        ks = [k.strip() for k in sys.argv[2].split(",") if k.strip()]
    res = collect(kinds=ks)
    if not res.get("ok"):
        print("FAIL", res.get("why"))
        sys.exit(3)
    for tag, s in res["screens"].items():
        print("== %s  %dx%d  sc=%s  整屏ink=%s 整屏avg=%s"
              % (tag, s["W"], s["H"], s["sc"], s["screenInk"], s["screenAvg"]))
        for p in s["per"]:
            print("   %-10s %-10s cov=%-5s ink=%-5s inkW=%-6s %s"
                  % (p["id"], p["kind"], p["cov"], p["ink"], p.get("inkW"),
                     {k: v for k, v in p.items()
                      if k in ("radius", "fit", "tl", "tr", "bl", "br", "center",
                               "row1", "row2", "trArea", "innerAvg", "outerAvg", "tr", "sub")}))
