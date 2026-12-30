#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 MoonBit 侧算出的布局 JSON 画成 PNG（M0-B 绘制替身）。

口径：本脚本不参与布局，只做「几何 -> 像素」。同一份 JSON 换成 Canvas 实现即可上浏览器，
所以它不是渲染目标，而是布局核的**可见性证据**：布局算错，这里画出来就是错的。

用法：
  python tools/paint_layout.py assets/render/layout_01.json -o assets/render/01_login.png
  python tools/paint_layout.py assets/render/*.json --sheet assets/render/contact_sheet.png
"""
import io
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FONT = "C:/Windows/Fonts/msyh.ttc"
PAGE = (248, 250, 252)
INK = (17, 24, 39)
MUTED = (229, 231, 235)
BORDER = (209, 213, 219)
PRIMARY = (37, 99, 235)
DANGER = (220, 38, 38)
SECOND_BG = (238, 242, 255)
# M2-J 禁用态：三种灰度，不看 tone（与 lumen_canvas.js 同表）
DIS_BG = (241, 245, 249)
DIS_INK = (148, 163, 184)
DIS_LINE = (203, 213, 225)
# M2-K 关态轨道：必须与 lumen_canvas.js 的 LINE='#cbd5e1' 严格同值。
# 注意 py 侧的 BORDER=(209,213,219) 是另一件事（描边），两者不同——照 BORDER 画会与 Canvas 差 6/2/6。
TRACK_OFF = (203, 213, 225)
SEL = (79, 70, 229)
SEL_BG = (238, 238, 253)
WHITE = (255, 255, 255)
# M2-R：次级文本色（ListTile 副行 / 尾随）。必须与 lumen_canvas.js 的 MUTED_INK 同值。
MUTED_INK = (107, 114, 128)
# M2-W：`Dialog.mask` 的遮罩。色 = INK (17,24,39)，透明度 0.45 ——
# Canvas 侧写 `rgba(17,24,39,0.45)`，这里用 `Image.blend` 做同一件事。
# 0.45 不是审美：白底 (248,250,252) 混完约 (144,148,159)，与底色差 104，
# 远大于 check_paint 的 NEAR_TOL=26，所以像素判据能精确判而不是 near 判。
MASK_INK = (17, 24, 39)
MASK_ALPHA = 0.45
SCALE = 2  # 2x 超采样，便于看字

# M2-AC：`Tabs` 段的窄段降级。三个阈值都是**逻辑像素**，且必须与
# `assets/render/lumen_canvas.js` 的同名常量逐值相同（check_paint 的 P82 逐组钉住判定表）。
# 为什么用「文字自然宽」而不是拍的像素阈值：起点实测（`.csiv/exp_mac.py`）蓝像素跨度
# **恒为段宽的 2 倍**，八档无一例外——label 居中且不裁，两端各溢出一半字宽。
# 所以能不能画，取决于「这段装不装得下这几个字」，那是一个可算的量。
TAB_PAD = 8        # 两侧各 4px 呼吸位：text_w <= w - TAB_PAD 才画字
TAB_EDGE_MIN = 8   # 比这更窄时圆角描边左右压在一起（整格染主色）→ 不画描边
TAB_SEL_MIN = 12   # 比这更窄时 3px 选中环吃满整格 → 不画环（选中仍由父盒指示条表达）

# M2-AR：滚动条。必须与 lumen_canvas.js 的 BAR_INK/BAR_PAD/BAR_W 逐值相同
# （check_paint 的 P128c/P129 两侧各判一次，E116）。几何全在盒上（`barY`/`barH`），
# 这里只把宽度与边距摊成常量——两侧各算一次比例必然漂（E72）。
BAR_INK = (148, 163, 184)
BAR_PAD = 4
BAR_W = {"auto": 4, "thin": 3, "rounded": 6}


def tabs_fit(w, text_w):
    """段装得下字吗（逻辑像素）。**不截断、不缩放、不加省略号**——只有两种形态：画 / 不画。

    截断会画半个字（比溢出更像乱码）；缩放造出第 N 种字号（E87 单一真源破裂）；
    省略号需要「哪几个字」的规则，而那条规则没有判据。
    """
    return text_w <= w - TAB_PAD


def tabs_text_w(s, px=14):
    """文字的**声明宽度**（逻辑像素）——按逐字符字宽表估，不用各端的字体度量。

    为什么不用 `textlength` / `measureText`（D88 的教训）：两侧的字体栈不同
    （Pillow 是 `msyh.ttc`，浏览器是 `Microsoft YaHei` + 系统回退），
    同一个「段1」一侧量 28、另一侧量 22 —— **判定表一样、输入不一样**，
    于是同一个 32px 段在一侧画字、另一侧不画。P82 只比对判定函数，抓不到这种分叉。

    M2-AH 把「半角 0.55 / 全角 1.0」两档换成 `char_adv.json` 里的**逐字符表**：
    实测同一字号 `i` 是 0.286em、`m` 是 0.955em、`W` 是 1.018em，一个系数同时覆盖三者不可能——
    按 0.55 算「500ml」的 `ml` 低估 30%（判装得下而溢出），按 0.94 算 `l` 高估 3.4 倍（装得下却不画）。
    k(c) 取两端 advance 的较大者，所以 `tabs_text_w >= 任一端 advance` 恒成立（P100/P101 钉住）。
    向上取整：宁可多留 1px，也不让「正好装下」判成溢出。
    """
    doc = _adv_table()
    k = doc["k"]
    fb = doc.get("_fallback") or {}
    n = 0.0
    for ch in (s or ""):
        kk = k.get(ch)
        if kk is None:
            kk = fb.get("cjk", 1.0) if ord(ch) >= 0x2E80 else fb.get("other", 0.62)
        n += kk * px
    return int(math.ceil(n - 1e-9))

# M2-O：`tone4` 的四个颜色角色。只有 ProgressBar / Badge 用这张表（由用户的 `tone:` 驱动）；
# Button 走 variant 分支（danger 是更深的 DANGER）。危险色取 #ef4444 = Badge 的现状色，
# 这样「引入 tone」不改任何既有像素。
# **这张表必须与 assets/render/lumen_canvas.js 的 TONE 逐值相同**——门禁 23f 会比对两边的字面量。
TONE = {
    "primary": PRIMARY,
    "neutral": (107, 114, 128),
    "warning": (245, 158, 11),
    "danger": (239, 68, 68),
}


def font(px):
    return ImageFont.truetype(FONT, max(8, int(px)))


_ADV_CACHE = {}


def _adv_table():
    """`tools/char_adv.json`——两侧共用的唯一一份字宽事实（规则 13①）。

    canvas 侧在 `lumen_canvas.js` 里内联了同一张表；P100 逐项比对两份，
    漂移会在门禁里点名，而不是等到某个串「装得下却不画」才发现。
    """
    if "doc" not in _ADV_CACHE:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "char_adv.json")
        with io.open(p, encoding="utf-8") as f:
            _ADV_CACHE["doc"] = json.load(f)
    return _ADV_CACHE["doc"]


def rgb_of(hexstr, dflt):
    """M2-S：盒里的 `ink` 是 `#rrggbb`（库侧解析好的具体值，E87）。

    绘制层不认识 `Named("error")` 这类声明名——两份色表必然漂移，而漂移只在
    「某个 named 改了值」时才看得见，那时已经上线了。解不出来一律回落缺省墨色。
    """
    if not hexstr or len(hexstr) != 7 or hexstr[0] != "#":
        return dflt
    try:
        return (int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16))
    except ValueError:
        return dflt


def wt_bold(wt):
    """M2-S：`wt` 为 0 表示「没写」（→ 常规）。渲染只有两档（见规格卡 §3.5）。"""
    try:
        return int(wt or 0) >= 600
    except (TypeError, ValueError):
        return False


def rounded(draw, box, r, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=max(0, int(r)), fill=fill, outline=outline, width=width)


# M2-Y：`Card.radius` 复用盒字段：`-1` = 没写 = 12；`0` 是合法的直角（E89）。
def card_radius(b):
    r0 = b.get("radius", -1)
    r0 = r0 if isinstance(r0, int) and r0 >= 0 else 12
    return int(r0 * SCALE)


# M2-Y：`Card.elevation` 的阴影。canvas 侧用 `shadowBlur`（浏览器原生），这边用高斯模糊——
# **两端机理不同、像素必然不同**，所以判据只判存在/单调/边界，不判等值（**E95**）。
# 参数与契约第 44 条逐值相同：blur = elev*0.9*S（canvas）↔ 本侧高斯半径 elev*0.45*S
# （高斯半径 ≈ 浏览器 shadowBlur 的一半，是两端唯一能对齐的口径：都是「elev 越大越糊」）。
# offsetY = elev*0.35*S、alpha = min(0.30, 0.06 + elev*0.010)。
CARD_SHADOW = (15, 23, 42)


def card_shadow(img, b):
    """把 Card 的软阴影叠到 img 上（img 可以是 RGB 或 RGBA）。

    全尺寸层而不是 bbox 层：`paint_box` 的裁剪分支要在这张层上继续画盒，
    尺寸一致才能沿用同一条 paste 路径；代价是一张临时图，只有 `elev > 0` 时才建。
    """
    e = b.get("elev", -1)
    if not isinstance(e, int) or e <= 0:
        return img
    W, H = img.size
    x, y = b["x"] * SCALE, b["y"] * SCALE
    w, h = b["w"] * SCALE, b["h"] * SCALE
    blur = max(1.0, e * 0.45 * SCALE)
    off = int(round(e * 0.35 * SCALE))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle(
        (x, y + off, x + w, y + off + h),
        radius=card_radius(b),
        fill=CARD_SHADOW + (255,),
    )
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    # 把模糊后的 alpha 整体压到目标不透明度（颜色通道本来就是 CARD_SHADOW，只缩放 alpha 即可）
    a = layer.getchannel("A").point(lambda v: int(v * min(0.30, 0.06 + e * 0.010)))
    layer.putalpha(a)
    if img.mode == "RGBA":
        img.alpha_composite(layer)
        return img
    img.paste(layer.convert("RGB"), (0, 0), layer.getchannel("A"))
    return img


def draw_box(d, b, under_tabs=False):
    k = b["kind"]
    x, y, w, h = (b["x"] * SCALE, b["y"] * SCALE, b["w"] * SCALE, b["h"] * SCALE)
    r = (x, y, x + w, y + h)
    label = b.get("label") or ""
    if k in ("Column", "Row", "Stack", "ScrollView"):
        return
    if k == "Card":
        # M2-Y：圆角读盒字段（`-1` = 没写 = 12），阴影由 `card_shadow` 在画盒**之前**铺（见 paint_box）
        rounded(d, r, card_radius(b), fill=WHITE, outline=BORDER)
        return
    if k == "Dialog":
        rounded(d, r, 16 * SCALE, fill=WHITE, outline=BORDER, width=2)
        if label:
            d.text((x + 16 * SCALE, y + 14 * SCALE), label, font=font(15 * SCALE), fill=INK)
        return
    if k == "Text":
        if label:
            # M2-S：色与字重都来自盒（`ink` / `wt`）。Pillow 只有单字重字体，
            # 加粗用 `stroke_width=1` 描边模拟——笔画真的更粗，像素可判（同 E84 的像素侧）。
            _ink = rgb_of(b.get("ink"), INK)
            _bold = wt_bold(b.get("wt"))
            d.text((x, y + 2 * SCALE), label,
                   font=font(min(b.get("size", 16), 32) * SCALE), fill=_ink,
                   stroke_width=(1 * SCALE if _bold else 0), stroke_fill=_ink)
        return
    if k == "Close":
        # M2-X：`Dialog.closable` 的合成叉（它是个盒）。只做「盒心一个灰叉」：
        # 不画 hover / 按下态——两侧都没有指针状态机（同 canvas 侧口径）。
        # 字色 = MUTED_INK，与 canvas 的 `MUTED_INK` 同值，像素判据才比得上。
        _f = font((b.get("size") or 16) * SCALE)
        _cx = x + w // 2
        _cy = y + (h - (b.get("size") or 16) * SCALE) // 2
        d.text((_cx - d.textlength("×", font=_f) / 2, _cy), "×", font=_f, fill=MUTED_INK)
        return
    if k == "Button":
        # M2-AC：`under_tabs` = 这个 Button 是某个 `Tabs` 的段。段比普通按钮多一条约束：
        # 它可能被塞进 3~45px 的窄格。降级只在**绘制层**做——布局核不知道字体，
        # 也不该知道（几何归几何，像素归像素）。
        # 宽度用 `tabs_text_w` 的**估算**，不用 `textlength`：两侧字体栈不同，
        # 各量各的会让同一个段在一侧画字、另一侧不画（D88）。
        _f = font(14 * SCALE)
        _txtw = tabs_text_w(label, 14) if label else 0.0
        _wl = w / SCALE
        _fits = (not under_tabs) or tabs_fit(_wl, _txtw)
        _edge = (not under_tabs) or _wl >= TAB_EDGE_MIN

        def _put(color, bold=False):
            if label and _fits:
                d.text((x + (w - d.textlength(label, font=_f)) / 2,
                        y + (h - 18 * SCALE) / 2), label, font=_f, fill=color)

        # M2-J：禁用优先于色调。en == false 时不再分 primary/danger——
        # 灰化要一眼看出「点不了」，而不是「点不了的危险按钮」。与 Canvas 后端同表。
        if b.get("en") is False:
            if _edge:
                rounded(d, r, 8 * SCALE, fill=DIS_BG, outline=DIS_LINE, width=1 * SCALE)
            _put(DIS_INK)
            return
        # M2-H：按 tone 取色。声明侧的 variant（Primary/Secondary/Ghost/Danger）到这里已经
        # 被库翻成绘制语汇，绘制层不理解组件枚举——四个值必须各有可辨差异。
        tone = b.get("tone") or "primary"
        # M2-AI：`ld`（提交中）——**几何一个像素不动，只换盒内画什么**：不画 label，
        # 改画一条 3/4 弧（12 点起顺时针 270°，缺口在左上）。
        # 位置在「en 之后、tone 分派之前」正是决断 5 的顺序：`enabled: false` 优先（上面已 return），
        # 一个从没发起过提交的按钮不该显示「正在提交」。
        # 底色与同 tone 的普通按钮逐像素相同——变的是内容，不是外观类别。
        if b.get("ld"):
            if tone == "danger":
                rounded(d, r, 8 * SCALE, fill=DANGER)
            elif tone == "ghost":
                if _edge:
                    rounded(d, r, 8 * SCALE, fill=None, outline=PRIMARY, width=1 * SCALE)
            elif tone == "secondary":
                rounded(d, r, 8 * SCALE, fill=SECOND_BG, outline=PRIMARY, width=1 * SCALE)
            else:
                rounded(d, r, 8 * SCALE, fill=PRIMARY)
            # 弧色必须与底色形成对比：深底用白弧，浅底用主色弧（ghost/secondary 是白/浅底）
            _arc = WHITE if tone in ("primary", "danger") else PRIMARY
            _cx, _cy = x + w / 2.0, y + h / 2.0
            _rr = min(w, h) / 2.0 - 12 * SCALE
            if _rr > 2 * SCALE:
                d.arc((_cx - _rr, _cy - _rr, _cx + _rr, _cy + _rr),
                      start=-90, end=180, fill=_arc, width=2 * SCALE)
            return
        f = _f
        if tone == "danger":
            rounded(d, r, 8 * SCALE, fill=DANGER)
            _put(WHITE)
        elif tone == "ghost":
            if _edge:
                rounded(d, r, 8 * SCALE, fill=None, outline=PRIMARY, width=1 * SCALE)
            _put(PRIMARY)
        elif tone == "secondary":
            rounded(d, r, 8 * SCALE, fill=SECOND_BG, outline=PRIMARY, width=1 * SCALE)
            _put(PRIMARY)
        else:
            rounded(d, r, 8 * SCALE, fill=PRIMARY)
            _put(WHITE)
        return
    if k == "Image":
        # M2-T：`fit` 只有**两档可见差异**——`contain` 缩进框内居中留白，其余（`cover`/`fill`）
        # 一律铺满。纯色占位块没有内容与宽高比，`cover` 与 `fill` 画出来**逐像素相同**，
        # 所以不假装能区分（规格卡 §3.3；写「三档视觉各不相同」是做不到的承诺）。
        # `radius` 的 `-1` 是「没写」（E89：0 是合法的「直角」，不能当哨兵），缺省 10；
        # 钳到 `min(iw,ih)/2` 是绘制层的边界纠正——盒里保留声明值。
        _fit = b.get("fit") or "cover"
        _r0 = b.get("radius", -1)
        _r0 = _r0 if isinstance(_r0, int) and _r0 >= 0 else 10
        ix, iy, iw, ih = x, y, w, h
        if _fit == "contain":
            s = min(w, h)
            ix, iy, iw, ih = x + (w - s) // 2, y + (h - s) // 2, s, s
        _rd = min(_r0 * SCALE, min(iw, ih) // 2)
        rounded(d, (ix, iy, ix + iw - 1, iy + ih - 1), _rd, fill=MUTED)
        f = font(11 * SCALE)
        tag = "IMG"
        d.text((ix + (iw - d.textlength(tag, font=f)) / 2, iy + (ih - 14 * SCALE) / 2), tag, font=f, fill=(107, 114, 128))
        return
    if k == "Divider":
        # M2-BL：`Divider.color` 已由库折成 `ink`（#rrggbb）；没写时保持旧回退色 BORDER。
        d.rectangle(r, fill=rgb_of(b.get("ink"), BORDER))
        return
    if k == "ListTile":
        # M2-R：两行（主行 + 副行）与右对齐尾随。高度 48/64 已由布局核定，这里只跟随（E85）。
        # 文字左边距与 canvas 侧统一为 8（原来这里是 2、canvas 是 8，肉眼差 6px 没人发现——
        # 因为在此之前没有任何一条断言看 ListTile 的文字位置）。
        d.rectangle(r, fill=WHITE)
        d.line([x, y + h - 1, x + w, y + h - 1], fill=MUTED)
        sub = b.get("sub") or ""
        tr = b.get("tr") or ""
        ty = y + (8 if sub else 7) * SCALE
        d.text((x + 8 * SCALE, ty), label, font=font(14 * SCALE), fill=INK)
        if sub:
            d.text((x + 8 * SCALE, y + 30 * SCALE), sub, font=font(12 * SCALE), fill=MUTED_INK)
        if tr:
            tw = len(tr) * 12 * SCALE  # 与 lumen_canvas.js 同一个整数估算
            # 注意 x/w 已经是像素坐标（paint_layout 里 r 已乘过 SCALE），不许再乘一次——
            # 第一版写成 x + w*SCALE，尾随直接画到画布外，像素断言才抓出来。
            tx = x + w - 8 * SCALE - tw
            if tx < x + 8 * SCALE:
                tx = x + 8 * SCALE
            d.text((tx, ty), tr, font=font(12 * SCALE), fill=MUTED_INK)
        if b.get("src"):
            d.text((x + 2 * SCALE, y + 26 * SCALE), b["src"], font=font(11 * SCALE), fill=(107, 114, 128))
        return
    if k == "Avatar":
        # M2-BM：`Avatar.shape`（circle|rounded|square；空串=没写=circle）。
        # 三态都用 MUTED；rounded 圆角半径 8 逻辑像素、钳到 min(w,h)/2（与 canvas 同式，E79）。
        av_shape = b.get("shape") or "circle"
        if av_shape == "square":
            d.rectangle(r, fill=MUTED)
        elif av_shape == "rounded":
            rounded(d, r, min(8 * SCALE, min(w, h) // 2), fill=MUTED)
        else:
            d.ellipse(r, fill=MUTED)
        return
    if k == "Icon":
        # M2-BL：`Icon.color` 同走 `ink`；没写时保持旧回退色 MUTED。
        rounded(d, r, 6 * SCALE, fill=rgb_of(b.get("ink"), MUTED))
        return
    if k == "Badge":
        # M2-O：底色来自盒里的 `tone`（原来写死 #ef4444，`tone: Warning` 毫无反应）。
        rounded(d, r, 9 * SCALE, fill=TONE.get(b.get("tone") or "", TONE["danger"]))
        return
    if k == "Checkbox":
        # M2-K：`on` 决定勾不勾。原来这里永远画空框——`checked: true` 也是空框。
        s = 16 * SCALE
        bx, by = x, y + (h - s) / 2
        if b.get("on") is True:
            d.rectangle((bx, by, bx + s, by + s), fill=PRIMARY)
            # 白勾：两段折线，比任何字体里的 ✓ 都稳
            d.line([(bx + 3.5 * SCALE, by + 8.5 * SCALE),
                    (bx + 6.5 * SCALE, by + 11.5 * SCALE),
                    (bx + 12.5 * SCALE, by + 4.5 * SCALE)],
                   fill=WHITE, width=2 * SCALE, joint="curve")
        else:
            d.rectangle((bx, by, bx + s, by + s), outline=BORDER, width=2)
        if label:
            d.text((x + 22 * SCALE, y + (h - 16 * SCALE) / 2), label, font=font(14 * SCALE), fill=INK)
        return
    if k == "Switch":
        # M2-K：`on` 决定开关。原来这里**永远画成开**——写 `on: false` 得到的是开，
        # 而且没有任何视觉线索提示这不对（规格卡 §1 最狠那一条）。
        cy = y + h / 2
        on = b.get("on") is True
        track = PRIMARY if on else TRACK_OFF
        rounded(d, (x, cy - 12 * SCALE, x + 40 * SCALE, cy + 12 * SCALE), 12 * SCALE, fill=track)
        knob_x = 18 * SCALE if on else 0
        d.ellipse((x + knob_x + 2 * SCALE, cy - 10 * SCALE, x + knob_x + 22 * SCALE, cy + 10 * SCALE), fill=WHITE)
        if label:
            d.text((x + 48 * SCALE, cy - 8 * SCALE), label, font=font(14 * SCALE), fill=INK)
        return
    if k == "Slider":
        # M2-P：`frac` 是位置千分比（0..1000）。原来拇指写死在 x + w / 2。
        # 这一侧**不许自己算比例**（同 ProgressBar 的理由：两侧各自算，舍入会分叉）。
        # 舍入显式 half-up：Python 的 round() 是银行家舍入（.5 取偶），
        # 与 JS 的 Math.round（.5 进位）在 .5 处分歧——这里用整数算术，
        # 与 canvas 侧 `Math.round(w * frac / 1000)` 逐值相同（E79）。
        fw = (w * int(b.get("frac") or 0) + 500) // 1000
        rounded(d, (x, y + h / 2 - 2 * SCALE, x + w, y + h / 2 + 2 * SCALE), 2 * SCALE, fill=MUTED)
        if fw > 0:
            rounded(d, (x, y + h / 2 - 2 * SCALE, x + fw, y + h / 2 + 2 * SCALE), 2 * SCALE, fill=PRIMARY)
        d.ellipse((x + fw - 8 * SCALE, y + h / 2 - 8 * SCALE, x + fw + 8 * SCALE, y + h / 2 + 8 * SCALE), fill=PRIMARY)
        return
    if k == "Tabs":
        # M2-Z：`Tabs.count` / `Tabs.active` 经盒字段 `tabs` / `tab` 到这里。
        # 1.27.0 这里只有「白底 + 底部 2px 灰线」，两个声明一次都没读过（第十二例）。
        #
        # M2-AA：`Tabs` 成了容器，段是**真子盒**——这一层只画「垫在段下面」的部分：
        # 白底 + 底部 2px 基线。竖线与指示条挪到 `draw_tabs_overlay`（全部盒之后），
        # 与 canvas 侧 `overlayTabs` 同一套规则（E87：两侧不许各写一份）。
        d.rectangle(r, fill=WHITE)
        d.line([x, y + h - 2 * SCALE, x + w, y + h - 2 * SCALE], fill=MUTED, width=2 * SCALE)
        return
    if k == "ProgressBar":
        # M2-N：填充比例只来自盒里的 `prog`（千分比）。原来这里写死 0.4——
        # `value: 0` 和 `value: 100` 画出来一模一样，声明等于没写。
        # 这一侧**不许自己算比例**：一旦自己算，两侧各自的舍入会让「同源」变成巧合。
        # M2-O：槽恒灰——灰的意思是「未填充」，不是「中性」。`tone: Neutral` 若把整条刷灰，
        # 进度就看不见了。只有填充段吃 tone。
        rounded(d, r, h / 2, fill=MUTED)
        # 舍入必须与 canvas 侧 `Math.round(w * prog / 1000)` 逐值相同。
        # 原来这里写 `round(...)`——Python 的 round 是**银行家舍入**（.5 取偶），
        # JS 的 Math.round 是 .5 进位：宽度为奇数、prog=500 时两侧差 1 像素（41→20 vs 21）。
        # 语料里宽度全是偶数，所以一直没暴露；M2-P 用整数 half-up 消除这个分歧（E79）。
        pw = (w * int(b.get("prog") or 0) + 500) // 1000
        if pw > 0:
            rounded(d, (x, y, x + pw, y + h), h / 2,
                    fill=TONE.get(b.get("tone") or "", TONE["primary"]))
        return
    if k == "Toast":
        rounded(d, r, 8 * SCALE, fill=(31, 41, 55))
        if label:
            d.text((x + 10 * SCALE, y + (h - 16 * SCALE) / 2), label, font=font(13 * SCALE), fill=WHITE)
        return
    if k == "TextField":
        # M2-C：描边圆角框 + 文本；占位符（ph）灰、真值墨色。光标不画：焦点归宿主。
        rounded(d, r, 8 * SCALE, fill=WHITE, outline=(203, 213, 225), width=max(1, SCALE))
        if label:
            d.text((x + 12 * SCALE, y + (h - 16 * SCALE) / 2), label,
                   font=font(14 * SCALE), fill=(156, 163, 175) if b.get("ph") else INK)
        return
    rounded(d, r, 6 * SCALE, fill=MUTED)


def draw_sel(d, b, under_tabs=False):
    """M2-A 选中态：淡底 + 强调描边 + 底部粗线。只加装饰，不动几何。

    M2-AA：`under_tabs` 时**不画**底部 4px 条——Tabs 的段已经被父盒的指示条标出来了，
    再叠一条 4px 粗条就是同一件事画两遍（而且两条会错位 2px：段底 vs 父底）。描边留着。
    """
    if not b.get("sel"):
        return
    x, y, w, h = (b["x"] * SCALE, b["y"] * SCALE, b["w"] * SCALE, b["h"] * SCALE)
    r = (x, y, x + w, y + h)
    # 不铺底：铺底会把已经画好的文字盖掉（第一版就是这个问题，肉眼一看标签没了）
    # M2-AC：段窄到 `TAB_SEL_MIN` 以下时环会吃满整格（3px 环 × 2 > 段宽），
    # 只留父盒底部那条指示条——它一直是选中的真源（E99），环只是加强。
    if (not under_tabs) or b["w"] >= TAB_SEL_MIN:
        d.rounded_rectangle(r, radius=8 * SCALE, outline=SEL, width=3 * SCALE)
    if under_tabs:
        return
    d.rectangle((x + 8 * SCALE, y + h - 4 * SCALE, x + w - 8 * SCALE, y + h), fill=SEL)


def _tabs_marks(d, boxes, b):
    """画一个 Tabs 的竖线与指示条（画在段**上面**，所以只能由调用方在最后调用）。"""
    x, y = b["x"] * SCALE, b["y"] * SCALE
    w, h = b["w"] * SCALE, b["h"] * SCALE
    kids = [k for k in boxes if (k.get("parent") or "") == b["id"] and k.get("vis") is not False]
    if kids:
        # 位置只认子盒（E87）：布局核已把边界算好，这里不再按 `tabs` 等分一次
        # ——两侧各等分一遍就是两份会漂移的真源。
        for k in kids[1:]:
            if k["w"] * SCALE < 4 * SCALE:
                continue
            lx = k["x"] * SCALE
            d.line([lx, y + 8 * SCALE, lx, y + h - 4 * SCALE], fill=MUTED, width=SCALE)
        act = next((k for k in kids if k.get("sel")), None)
        if act is not None:
            ax = act["x"] * SCALE
            bx = (act["x"] + act["w"]) * SCALE
            d.rectangle((ax, y + h - 2 * SCALE, bx - 1, y + h - 1), fill=PRIMARY)
        return
    # 无子：1.28.0 旧语义（画 `count` 个空槽），M2-Z 那 8 格验收图零回归
    n0 = int(b.get("tabs") or -1)
    if n0 < 1:
        return
    for i in range(1, n0):
        lx = x + (w * i) // n0
        rx = x + (w * (i + 1)) // n0
        if rx - lx >= 4 * SCALE:
            d.line([lx, y + 8 * SCALE, lx, y + h - 4 * SCALE], fill=MUTED, width=SCALE)
    t0 = int(b.get("tab") or 0)
    ax = x + (w * t0) // n0
    bx = x + (w * (t0 + 1)) // n0
    d.rectangle((ax, y + h - 2 * SCALE, bx - 1, y + h - 1), fill=PRIMARY)


def paint_tabs_overlay(img, boxes, b, W, H):
    """M2-AA：`Tabs` 的竖线与指示条必须在**所有盒之后**画。

    段是真子盒，子盒有自己的底色；主循环里父先于子，竖线落在子盒区域里会被底色盖掉
    （M2-Z 那版没有真子盒，所以一直没暴露）。
    被滚动祖先裁着的 Tabs 也要裁这一层，否则指示条会画到视口外去。
    """
    cr = clip_rect(boxes, b)
    if cr is None:
        _tabs_marks(ImageDraw.Draw(img), boxes, b)
        return img
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _tabs_marks(ImageDraw.Draw(layer), boxes, b)
    x0, y0, x1, y1 = (max(0, int(cr[0])), max(0, int(cr[1])), min(W, int(cr[2])), min(H, int(cr[3])))
    if x1 <= x0 or y1 <= y0:
        return img
    part = layer.crop((x0, y0, x1, y1))
    img.paste(part, (x0, y0), part)
    return img


def clip_rect(boxes, b):
    """M2-B / M2-AQ：裁到**所有**滚动祖先视口的交集。返回像素矩形 (x0,y0,x1,y1)。

    `b.clip` 是最近滚动祖先；更外层的视口沿 `parent` 链上溯补上。单层版本（M2-B）在嵌套滚动下
    会少裁外层：滚出外层视口、仍与内层视口相交的那段会被画出去（M2-AQ 起点实测 0.0175 的带墨）。
    轴对齐矩形的交集仍是矩形，所以合成一个矩形交给调用方一次裁。
    """
    cid = b.get("clip") or ""
    if not cid:
        return None
    idx = {a["id"]: a for a in boxes}
    a0 = idx.get(cid)
    if not a0:
        return None
    x0, y0 = a0["x"], a0["y"]
    x1, y1 = a0["x"] + a0["w"], a0["y"] + a0["h"]
    cur = idx.get(a0.get("parent") or "")
    guard = 0
    while cur is not None and guard < 512:
        if cur.get("kind") == "ScrollView":
            x0 = max(x0, cur["x"])
            y0 = max(y0, cur["y"])
            x1 = min(x1, cur["x"] + cur["w"])
            y1 = min(y1, cur["y"] + cur["h"])
        cur = idx.get(cur.get("parent") or "")
        guard += 1
    return (x0 * SCALE, y0 * SCALE, x1 * SCALE, y1 * SCALE)


def mask_split(boxes):
    """M2-W：整屏级遮罩的分趟（E93）。

    **不许**在 Dialog 的画盒分支里就地铺一层——那会隐式依赖「Dialog 之后没有非后代盒」
    这个盒序事实，而盒序是布局核的实现细节、契约里没有。这里沿 `parent` 上溯到根判可达性：
    凡祖先里有遮罩 Dialog 的盒，都归「盖在遮罩之上」那一趟。

    返回 None = 本屏没有遮罩（调用方走原来的单趟，既有像素逐字节不变）。
    """
    ids = {b["id"] for b in boxes if b.get("mask") is True and b.get("vis") is not False}
    if not ids:
        return None
    idx = {b["id"]: b for b in boxes}

    def under(b):
        p = b.get("parent") or ""
        guard = 0
        while p and guard < 64:
            guard += 1
            if p in ids:
                return True
            a = idx.get(p)
            if a is None:
                return False
            p = a.get("parent") or ""
        return False

    outer, inner = [], []
    for b in boxes:
        (inner if (b["id"] in ids or under(b)) else outer).append(b)
    return outer, inner


def paint_box(img, boxes, b, W, H, parent=None):
    """画一个盒，返回（可能被 paste 改过的）图。裁剪走「先画透明层再只贴回视口那一块」。

    M2-Y：`Card` 的阴影在盒**之前**铺、且走同一条路径——这样「被 clip 的 Card」
    阴影也会一起被裁到视口内（阴影不是一个盒，不走盒表，所以它的裁剪必须寄生在这里）。

    M2-AC：`parent` 只用来判「这是不是某个 `Tabs` 的段」（窄段降级）。不在这里查盒表——
    索引由调用方持有，多建一份就多一处可能不同步的真源。
    """
    ut = bool(parent and parent.get("kind") == "Tabs")
    cr = clip_rect(boxes, b)
    if cr is None:
        img = card_shadow(img, b)
        draw_box(ImageDraw.Draw(img), b, ut)
        return img
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer = card_shadow(layer, b)
    draw_box(ImageDraw.Draw(layer), b, ut)
    x0, y0, x1, y1 = (max(0, int(cr[0])), max(0, int(cr[1])), min(W, int(cr[2])), min(H, int(cr[3])))
    if x1 <= x0 or y1 <= y0:
        return img
    part = layer.crop((x0, y0, x1, y1))
    img.paste(part, (x0, y0), part)
    return img


FOCUS_W = 2  # M2-BE：焦点环宽（逻辑像素，内描边；两侧同名常量同值）
# M2-BI：悬停环（第 39 字段 hv）。1 逻辑像素内描边，色与 canvas 的 HOVER_RING 同值；
# 画在焦点环之前（焦点环 2px INK 覆盖它）。
HOVER_RING = (148, 163, 184)
HOVER_W = 1
# M2-BJ：按下环（第 40 字段 pr）。2 逻辑像素内描边，色与 canvas 的 PRESS_RING 同值；
# 画在悬停环之后、焦点环之前（按下盖悬停；焦点环 2px INK 盖住按下）。
PRESS_RING = (71, 85, 105)
PRESS_W = 2


def draw_hover(img, b):
    """M2-BI：悬停环——1 逻辑像素 HOVER_RING 内描边（与 canvas drawHover 同常量、同四段矩形）。"""
    d = ImageDraw.Draw(img)
    x, y = b["x"] * SCALE, b["y"] * SCALE
    w, h = b["w"] * SCALE, b["h"] * SCALE
    t = HOVER_W * SCALE
    d.rectangle([x, y, x + w - 1, y + t - 1], fill=HOVER_RING)
    d.rectangle([x, y + h - t, x + w - 1, y + h - 1], fill=HOVER_RING)
    d.rectangle([x, y, x + t - 1, y + h - 1], fill=HOVER_RING)
    d.rectangle([x + w - t, y, x + w - 1, y + h - 1], fill=HOVER_RING)


def paint_hover(img, boxes, b, W, H):
    """把悬停环画在盒之后、焦点环之前（受同一 clip 链约束）；hv 不为 true 或不显示的盒不画。"""
    if b.get("hv") is not True or b.get("vis") is False:
        return img
    cr = clip_rect(boxes, b)
    if cr is None:
        draw_hover(img, b)
        return img
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_hover(layer, b)
    x0, y0, x1, y1 = (max(0, int(cr[0])), max(0, int(cr[1])), min(W, int(cr[2])), min(H, int(cr[3])))
    if x1 <= x0 or y1 <= y0:
        return img
    part = layer.crop((x0, y0, x1, y1))
    img.paste(part, (x0, y0), part)
    return img



def draw_press(img, b):
    """M2-BJ：按下环——2 逻辑像素 PRESS_RING 内描边（与 canvas drawPress 同常量、同四段矩形）。"""
    d = ImageDraw.Draw(img)
    x, y = b["x"] * SCALE, b["y"] * SCALE
    w, h = b["w"] * SCALE, b["h"] * SCALE
    t = PRESS_W * SCALE
    d.rectangle([x, y, x + w - 1, y + t - 1], fill=PRESS_RING)
    d.rectangle([x, y + h - t, x + w - 1, y + h - 1], fill=PRESS_RING)
    d.rectangle([x, y, x + t - 1, y + h - 1], fill=PRESS_RING)
    d.rectangle([x + w - t, y, x + w - 1, y + h - 1], fill=PRESS_RING)


def paint_press(img, boxes, b, W, H):
    """把按下环画在悬停环之后、焦点环之前（受同一 clip 链约束）；pr 不为 true 或不显示的盒不画。"""
    if b.get("pr") is not True or b.get("vis") is False:
        return img
    cr = clip_rect(boxes, b)
    if cr is None:
        draw_press(img, b)
        return img
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_press(layer, b)
    x0, y0, x1, y1 = (max(0, int(cr[0])), max(0, int(cr[1])), min(W, int(cr[2])), min(H, int(cr[3])))
    if x1 <= x0 or y1 <= y0:
        return img
    part = layer.crop((x0, y0, x1, y1))
    img.paste(part, (x0, y0), part)
    return img


def draw_focus(img, b):
    """M2-BE：焦点环——2 逻辑像素 INK 内描边（与 canvas drawFocus 同常量、同四段矩形）。"""
    d = ImageDraw.Draw(img)
    x, y = b["x"] * SCALE, b["y"] * SCALE
    w, h = b["w"] * SCALE, b["h"] * SCALE
    t = FOCUS_W * SCALE
    d.rectangle([x, y, x + w - 1, y + t - 1], fill=INK)
    d.rectangle([x, y + h - t, x + w - 1, y + h - 1], fill=INK)
    d.rectangle([x, y, x + t - 1, y + h - 1], fill=INK)
    d.rectangle([x + w - t, y, x + w - 1, y + h - 1], fill=INK)


def paint_focus(img, boxes, b, W, H):
    """把焦点环画在盒之后（受同一 clip 链约束）；fo 不为 true 或不显示的盒不画。"""
    if b.get("fo") is not True or b.get("vis") is False:
        return img
    cr = clip_rect(boxes, b)
    if cr is None:
        draw_focus(img, b)
        return img
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_focus(layer, b)
    x0, y0, x1, y1 = (max(0, int(cr[0])), max(0, int(cr[1])), min(W, int(cr[2])), min(H, int(cr[3])))
    if x1 <= x0 or y1 <= y0:
        return img
    part = layer.crop((x0, y0, x1, y1))
    img.paste(part, (x0, y0), part)
    return img


def paint_bar_overlay(img, boxes, b, W, H):
    """M2-AR：`ScrollView` 的滚动条——**视口的装饰**，在所有盒之后画。

    与 canvas 侧 `overlayBars` 同一条规则、同一组常量、同一处裁剪：
    直角矩形（不做圆角：canvas 的抗锯齿与 Pillow 的无抗锯齿在圆角上必然分叉，
    判据读不到稳定值）、宽按 `bar` 三档、距视口右内边 4。

    `barY` 是**相对视口顶**的量（库侧 `bar_geometry` 算好），这里加上盒的 y。
    `bar` 空串 / `barH <= 0` 都是「不画」——两者恒同时出现，但都判：
    只判一处的话，`barH` 被写成负数这种脏盒会画出倒条。
    """
    bar = b.get("bar") or ""
    bh = b.get("barH") or 0
    if not bar or bh <= 0:
        return img
    bw = BAR_W.get(bar, BAR_W["auto"])
    x = b["x"] + b["w"] - BAR_PAD - bw
    y = b["y"] + (b.get("barY") or 0)
    cr = clip_rect(boxes, b)
    if cr is None:
        ImageDraw.Draw(img).rectangle([x * SCALE, y * SCALE,
                                       (x + bw) * SCALE - 1, (y + bh) * SCALE - 1], fill=BAR_INK)
        return img
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rectangle([x * SCALE, y * SCALE,
                                     (x + bw) * SCALE - 1, (y + bh) * SCALE - 1], fill=BAR_INK)
    x0, y0, x1, y1 = (max(0, int(cr[0])), max(0, int(cr[1])), min(W, int(cr[2])), min(H, int(cr[3])))
    if x1 <= x0 or y1 <= y0:
        return img
    part = layer.crop((x0, y0, x1, y1))
    img.paste(part, (x0, y0), part)
    return img


def render(doc):
    boxes = doc["boxes"]
    W = max((b["x"] + b["w"] for b in boxes), default=0)
    H = max((b["y"] + b["h"] for b in boxes), default=0)
    W = max(W, 1) * SCALE
    H = max(H, 1) * SCALE
    img = Image.new("RGB", (W, H), PAGE)
    split = mask_split(boxes)
    groups = [boxes] if split is None else [split[0], split[1]]
    hidden = 0
    # M2-AC：父表建一次。段降级要判「父是不是 Tabs」，而 `draw_box` 只看单个盒。
    idx0 = {b["id"]: b for b in boxes}
    for gi, group in enumerate(groups):
        if gi == 1:
            # 同屏多个遮罩只铺一次、不叠 alpha（规格卡 §3.4）：两次 blend 得 0.70，
            # 而「叠几层」在契约里还没定义。
            img = Image.blend(img, Image.new("RGB", (W, H), MASK_INK), MASK_ALPHA)
        for b in group:
            # vis=false 不画：它在盒表里是为了滚回来能复原，不是为了上屏
            if b.get("vis") is False:
                hidden += 1
                continue
            img = paint_box(img, boxes, b, W, H, idx0.get(b.get("parent") or ""))
        # 选中态在本趟盒全部画完之后再画，否则会被后画的兄弟盖掉
        # （同 depth 取后画的在上，和命中口径一致）；遮罩下与遮罩上各画各的一趟。
        d = ImageDraw.Draw(img)
        idx = {b["id"]: b for b in boxes}
        for b in group:
            if b.get("vis") is False:
                continue
            p = idx.get(b.get("parent") or "")
            draw_sel(d, b, under_tabs=bool(p and p.get("kind") == "Tabs"))
        # M2-BI：悬停环（第 39 字段 hv）与 canvas paintGroup 同序：盒 + 选中环之后、焦点环之前。
        for b in group:
            img = paint_hover(img, boxes, b, W, H)
        # M2-BJ：按下环（第 40 字段 pr）与 canvas paintGroup 同序：悬停环之后、焦点环之前。
        for b in group:
            img = paint_press(img, boxes, b, W, H)
        # M2-BE：焦点环（第 38 字段 fo）与 canvas paintGroup 同序：盒 + 选中环之后、后置层之前。
        for b in group:
            img = paint_focus(img, boxes, b, W, H)
        # M2-BA（借 CUI 的浮层层序）：后置层（Tabs 指示条 / 滚动条）随它所在的遮挡层画——
        # 遮罩下的后置层先于遮罩（与压着的盒一起被蒙灰），遮罩上的后置层才在遮罩之后。
        # 与 canvas 侧 paintGroup 同一规则（E87：两侧不许各写一份）。
        for b in group:
            if b.get("kind") == "Tabs" and b.get("vis") is not False:
                img = paint_tabs_overlay(img, boxes, b, W, H)
        for b in group:
            if b.get("kind") == "ScrollView" and b.get("vis") is not False:
                img = paint_bar_overlay(img, boxes, b, W, H)
    if hidden:
        print(f"    （{hidden} 个盒 vis=false，未绘制）")
    return img


def verify(doc):
    """几何自检：可见盒必须落在画布内（offset 已在布局里叠加），不能有负尺寸。

    M2-B 之后多了两种合法例外：vis=false 的盒不参与自检（不在屏上）；
    带 clip 的盒可以出现负坐标——那是被滚出视口上边界、正被裁掉的部分。
    """
    boxes = [b for b in doc["boxes"] if b.get("vis") is not False]
    if not boxes:
        return False, "空布局"
    W = max(b["x"] + b["w"] for b in boxes)
    H = max(b["y"] + b["h"] for b in boxes)
    bad = []
    for b in boxes:
        if b["w"] < 0 or b["h"] < 0:
            bad.append(f"{b['id']} 负尺寸")
        if b["x"] < 0 or (b["y"] < 0 and not b.get("clip")):
            bad.append(f"{b['id']} 越出左上原点")
        if b["x"] + b["w"] > W + 1 or b["y"] + b["h"] > H + 1:
            bad.append(f"{b['id']} 越出画布")
    return (not bad), "几何越界：" + "; ".join(bad) if bad else f"{len(boxes)} 盒全部在 {W}x{H} 画布内"


def main(argv):
    paths = [a for a in argv[1:] if not a.startswith("-") and a.endswith(".json")]
    out = None
    sheet = None
    i = 1
    while i < len(argv):
        if argv[i] == "-o":
            out = argv[i + 1]
            i += 2
        elif argv[i] == "--sheet":
            sheet = argv[i + 1]
            i += 2
        else:
            i += 1
    if not paths:
        print("用法: paint_layout.py <layout.json>... [-o out.png | --sheet sheet.png]")
        return 2
    imgs, names, fails = [], [], 0
    for p in paths:
        with open(p, encoding="utf-8") as f:
            doc = json.load(f)
        ok, msg = verify(doc)
        print(f"[{'PASS' if ok else 'FAIL'}] {doc.get('screen', p)}: nodes={doc.get('nodes')} · {msg}")
        if not ok:
            fails += 1
        img = render(doc)
        names.append(doc.get("screen", p))
        imgs.append(img)
        if out:
            img.save(out)
    if sheet and imgs:
        pad, label_h = 16 * SCALE, 26 * SCALE
        cols = 4
        rows = (len(imgs) + cols - 1) // cols
        cw = max(i.width for i in imgs)
        ch = max(i.height for i in imgs)
        sw = cols * (cw + pad) + pad
        sh = rows * (ch + pad + label_h) + pad
        canvas = Image.new("RGB", (sw, sh), (241, 245, 249))
        d = ImageDraw.Draw(canvas)
        for idx, img in enumerate(imgs):
            c, r = idx % cols, idx // cols
            ox = pad + c * (cw + pad)
            oy = pad + r * (ch + pad + label_h)
            d.text((ox, oy), names[idx], font=font(13 * SCALE), fill=INK)
            canvas.paste(img, (ox, oy + label_h))
            d.rectangle((ox, oy + label_h, ox + img.width, oy + label_h + img.height), outline=(203, 213, 225))
        canvas.save(sheet)
        print(f"sheet -> {sheet}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))


