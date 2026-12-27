"""M2-AI 观测口径定标实验（先测口径，再定判据）。

要回答一个问题：**「字在 / 弧在 / 缺口在哪」这三件事，用同一套像素读数能不能分开？**
候选口径（不抄绘制端的 r 公式，只按「盒几何」定扇区）：

  R = min(w,h)/2 = 22（44 高按钮）
  上片 / 下片：d ∈ [8.5, 13] 且 dy ≤ −8.5（上）/ dy ≥ 8.5（下），左右各半再分
  为什么是 8.5：字墨迹的纵向范围 |dy| ≤ 8（14 号字，行高 18，居中），
  留 0.5 的边界；弧在 d ≈ 9..11，纵深进入 8.5..13。

四张图，同一盒 312×44 @2x：
  A 蓝底 + 白字「支付 ¥ 189」（现状）
  B 蓝底 + 3/4 弧（缺口左上，12 点起顺时针 270°）
  C 蓝底 + 整圈（变异 MAI-6 的样子）
  D 纯蓝底（什么都没画）

期望：A 四片全 0（字进不到 8.5 以外）；B 上左 ≈ 0、其余三片 > 0.5；
      C 四片全 > 0.5；D 四片全 0。
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / ".csiv"
SCALE = 2
PRIMARY = (37, 99, 235)
WHITE = (255, 255, 255)
W, H = 312, 44
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"


def make(kind):
    im = Image.new("RGB", (W * SCALE, H * SCALE), PRIMARY)
    d = ImageDraw.Draw(im)
    cx, cy = W * SCALE / 2.0, H * SCALE / 2.0
    r = 10 * SCALE
    if kind == "text":
        f = ImageFont.truetype(FONT_PATH, 14 * SCALE)
        lab = "支付 ¥ 189"
        tw = d.textlength(lab, font=f)
        d.text((cx - tw / 2, cy - 18 * SCALE / 2), lab, font=f, fill=WHITE)
    elif kind == "arc3":
        d.arc((cx - r, cy - r, cx + r, cy + r), start=-90, end=180, fill=WHITE, width=2 * SCALE)
    elif kind == "arc_full":
        d.arc((cx - r, cy - r, cx + r, cy + r), start=0, end=360, fill=WHITE, width=2 * SCALE)
    return im


def base_of(im):
    from collections import Counter
    c = Counter()
    for yy in range(int(H * 0.2) * SCALE, int(H * 0.8) * SCALE):
        for xx in range(W * SCALE):
            c[im.getpixel((xx, yy))] += 1
    return c.most_common(1)[0][0]


def quad4(im, base, lo=8.5, hi=12.0, dy0=8.5):
    """四片：[上左, 上右, 下左, 下右]。"""
    cx, cy = W / 2.0, H / 2.0
    n = [0, 0, 0, 0]
    h = [0, 0, 0, 0]
    for yy in range(H * SCALE):
        for xx in range(W * SCALE):
            dx, dy = xx / SCALE - cx, yy / SCALE - cy
            dist = (dx * dx + dy * dy) ** 0.5
            if not (lo <= dist <= hi):
                continue
            if abs(dy) < dy0:
                continue
            q = (0 if dy < 0 else 2) + (0 if dx < 0 else 1)
            n[q] += 1
            p = im.getpixel((xx, yy))
            if abs(p[0] - base[0]) + abs(p[1] - base[1]) + abs(p[2] - base[2]) > 60:
                h[q] += 1
    return [(round(h[i] / n[i], 3) if n[i] else None, n[i]) for i in range(4)]


def span(im, base, ins=3):
    """中间带 20%–80% 的非底色横向跨度（逻辑像素）。"""
    x0 = 1e9
    x1 = -1
    for yy in range(int(H * 0.2) * SCALE, int(H * 0.8) * SCALE):
        for xx in range(ins * SCALE, (W - ins) * SCALE):
            p = im.getpixel((xx, yy))
            if abs(p[0] - base[0]) + abs(p[1] - base[1]) + abs(p[2] - base[2]) > 60:
                if xx < x0:
                    x0 = xx
                if xx > x1:
                    x1 = xx
    return round((x1 - x0 + 1) / SCALE, 2) if x1 >= x0 else 0.0


res = {}
for kind in ("text", "arc3", "arc_full", "bare"):
    im = make(kind)
    b = base_of(im)
    q = quad4(im, b)
    s = span(im, b)
    res[kind] = {"base": list(b), "quad_ul_ur_dl_dr": [x[0] for x in q],
                 "n_ul_ur_dl_dr": [x[1] for x in q], "span": s}
    im.save(str(OUT / f"exp_mai2_{kind}.png"))

print(json.dumps(res, ensure_ascii=False, indent=1))
(OUT / "exp_mai2.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
