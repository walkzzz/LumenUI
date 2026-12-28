# -*- coding: utf-8 -*-
"""M2-AR 变异：判据必须先被判。六例，含两个后端各一例 + 一条合法等价。

分工与 M2-AQ 一致：
- BAR-3/BAR-4 打**绘制后端**（手写 JS / 手写 Python），不 rebuild；
- BAR-1/BAR-2/BAR-5/BAR-6 打**库侧** `bar_geometry` / `bar_of`，必须 rebuild + sync 才是真变异。

判定只看目标片段是否出现（变异落在共享后端上，老判据一起红是正常的）。

用法：python .csiv/mut_bar.py [--only BAR-3,BAR-4]
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
CANVAS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
PL = os.path.join(ROOT, "tools", "paint_layout.py")
SCROLL = os.path.join(ROOT, "probe", "lumen-moon", "scroll.mbt")
LAYOUT = os.path.join(ROOT, "probe", "lumen-moon", "layout.mbt")
APIJS = os.path.join(ROOT, "assets", "render", "lumen_api.js")
CKP = os.path.join(ROOT, "tools", "canvas_kind.py")


def rd(p):
    return io.open(p, encoding="utf-8", newline="").read()


def wr(p, t):
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(t)
        f.flush()
        os.fsync(f.fileno())


def build_and_sync():
    """库侧变异后必须真的重建 + 同步，否则测的是旧产物（变异自己也要被检查）。"""
    b = subprocess.run(["moon", "build", "--target", "js", "--release"],
                       cwd=os.path.join(ROOT, "probe", "lumen-moon"),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if b.returncode != 0:
        return False, (b.stdout or "")[-400:] + (b.stderr or "")[-400:]
    s = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sync_api.py"), "--apply"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return s.returncode == 0, ((b.stdout or "")[-200:] + " | " + (s.stdout or "")[-200:])


def run_api():
    p = subprocess.run(["node", os.path.join(ROOT, "tools", "check_api.mjs")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    reds = re.findall(r"^FAIL (\S+)", p.stdout, re.M)
    return p.returncode, reds


def run_paint():
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_paint.py")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    reds, skips = [], 0
    for line in (p.stdout or "").splitlines():
        if line.startswith("[FAIL]"):
            reds.append(line[7:].strip())
        elif line.startswith("[SKIP]"):
            skips += 1
    return p.returncode, reds, skips


CASES = []


def case(cid, path, subs, expect_api, expect_paint, why, build=False):
    CASES.append(dict(id=cid, path=path, subs=subs, api=expect_api,
                      paint=expect_paint, why=why, build=build))


# BAR-1 thumbH 恒 24（丢掉「视口占内容比例」这一层）
case("BAR-1", SCROLL,
     [("  let mut th = half_up(vh * vh, content)",
       "  let mut th = BAR_MIN   // 变异 BAR-1：thumbH 恒 24，不再表达比例")],
     ["43a", "43b", "43g"], ["条随偏移移动"],
     "thumbH 不再按比例：10_feed 的 168 变 24、小节样本的 63 变 24", build=True)

# BAR-2 忽略 Hidden（`bar_of` 不认 Hidden）
case("BAR-2", LAYOUT,
     [('  if raw == "Hidden" {\n    ""\n  } else if raw == "Thin" {',
       '  if raw == "Hidden" {\n    "auto"   // 变异 BAR-2：Hidden 当 auto\n  } else if raw == "Thin" {')],
     ["43e"], ["不超与 Hidden 不画"],
     "Hidden 不再被认：声明层认、绘制层画", build=True)

# BAR-5 barY 忽略「已钳位偏移」，直接按位移自己除以 span
case("BAR-5", SCROLL,
     [("    half_up(off * span, max)", "    half_up(off * span, span)   // 变异 BAR-5：分母错成 span")],
     ["43b", "43g"], ["条随偏移移动"],
     "barY 分母从 max 变 span：off 满格时条冲到视口底外", build=True)

# BAR-6 合法等价：clamp 下界在 vh 更小时退化（等价路径）→ 必须全绿
case("BAR-6", SCROLL,
     [("  let mut th = half_up(vh * vh, content)\n  if th < BAR_MIN {\n    th = BAR_MIN\n  }",
       "  let mut th = half_up(vh * vh, content)\n"
       "  let lo = if vh < BAR_MIN { vh } else { BAR_MIN }   // 变异 BAR-6：等价下界\n"
       "  if th < lo {\n    th = lo\n  }")],
     [], [], "下界在 vh<24 时退化成 vh（本样本 vh=120，逐值等价）", build=True)

# ---- 绘制后端 ----
# BAR-3 canvas 不画条：P128a（顶）/c（宽）/d（Thin）红，b（不画）仍绿、P129 绿。
# 这条与 BAR-4 成对，缺任一条都证明不了「两个后端各判一次」。
case("BAR-3", CANVAS,
     [("  function overlayBars(ctx, boxes) {\n    for (const b of boxes) {",
       "  function overlayBars(ctx, boxes) {\n    return;   // 变异 BAR-3：canvas 不画条\n    for (const b of boxes) {")],
     [], ["条随偏移移动", "条宽与右边距", "Thin 更窄"],
     "canvas 不画：canvas 七项红（P128a/c/d + M2-AS 两条 + M2-AT 两条）、P129 仍绿（各判一次）")

# BAR-4 Pillow 不画条：只有 P129 红、canvas 四项全绿
case("BAR-4", PL,
     [('    bar = b.get("bar") or ""\n    bh = b.get("barH") or 0',
       '    bar = b.get("bar") or ""\n    bh = 0   # 变异 BAR-4：Pillow 不画条（其余流程照走）\n'
       '    _bh = b.get("barH") or 0')],
     [], ["Pillow 同盒表同判"],
     "Pillow 不画：唯 P129 红，canvas 七项仍绿")

# ---- M2-AS：两条可信基各自的钉 ----
# BAR-7 库侧删掉「不超过视口」那一支：BARMIN 的 th 抬到 24 后不再被钳回 20，
# 条溢出视口 4 像素 → 只 `spill` 读到（盒内 bot 因盒内采样填满而仍是 32）。
# 这正是 P130a 要把「高 20」与「视口下沿以下零条色」配对读的原因。
case("BAR-7", SCROLL,
     [("  if th > vh {\n    th = vh\n  }",
       "  // 变异 BAR-7：删掉「不超过视口」那一支（只抬到 24，不钳回 vh）")],
     [], ["24 下限与视口上限都执行", "溢出量可读"],
     "视口高 20 时条高 24：溢出 4 像素，spill 0.1111 / overPx 4.00；BARTINY(vh=8) barH 24 → overPx 16.00（>12px 窗口），P130a 与 P138 都红", build=True)

# BAR-8 绘制侧 rounded 宽度 6 → 4：与 thin 的差从 3 塌成 1 → P130b 红，P128d（Thin 更窄）仍绿。
case("BAR-8", CANVAS,
     [("        BAR_W = { auto: 4, thin: 3, rounded: 6 };",
       "        BAR_W = { auto: 4, thin: 3, rounded: 4 };   // 变异 BAR-8：rounded 宽错成 4")],
     [], ["两种样式同屏各生效"],
     "rounded 只比 thin 宽 1：同屏对照抓得到，单看 thin 抓不到")

# ---- M2-AT：带内第三色（LIM-6）的两条钉 ----
# BAR-9 观测器把「第三色」当条色（容差 ±6 → ±90）：分隔线 (229,231,235) 与条色差 (81,68,51)
# 全部落进容差，于是 third 塌成 0、条的 bot 被拉到分隔线底边。
case("BAR-9", CKP,
     [("  const isBar = (p) => cdist(p, BAR_RGB) <= 6;",
       "  const isBar = (p) => cdist(p, BAR_RGB) <= 90;   // 变异 BAR-9：把分隔线当条色")],
     [], ["带内第三色可识别且不污染条读数", "第三色与条共行的情形真实存在"],
     "距离容差 6 → 90：分隔线 229/231/235 与条色差 (81,68,51) 全落进条色，third 塌成 0")

# BAR-10 观测器把「第三色」当底色（M2-AY 改按已知色距离：底色容差 3 → 30）：分隔线 229 距白 26 被判成底，
# 第三色被自己的观测器吃掉 —— 这一类假绿正是 LIM-6/LIM-8 要防的。
case("BAR-10", CKP,
     [("    const isNear = (p) => cdist(p, BG_RGB) <= BAND_BG_TOL;",
       "    const isNear = (p) => cdist(p, BG_RGB) <= 30;   // 变异 BAR-10：距离容差放到 30（分隔线 229 距白 26 被判成底）")],
     [], ["带内第三色可识别且不污染条读数", "第三色与条共行的情形真实存在"],
     "距离容差 3 → 30：分隔线 229 距白 max(26,24,20)=26 被判成底色，BARTILE/10_feed 的 third 塌成 0")

# ---- M2-AU：内层视口下沿（LIM-3）两后端各一钉 ----
# BAR-11 canvas 的本层矩形不再收下界（`y1 = a.y + a.h` → `1e9`）：
# NEST_LONG 的内层内容（380 高）溢出内层视口（60 高）的下沿，本该被裁在 72，
# 现在一直画到外层上界 132 → 76..88 带出现墨，P134 红。
# 上界那半仍裁，所以 P126a/b/c（外层视口之上零墨）全绿 —— 这条只钉下沿。
case("BAR-11", CANVAS,
     [("    let x0 = a.x, y0 = a.y, x1 = a.x + a.w, y1 = a.y + a.h;",
       "    let x0 = a.x, y0 = a.y, x1 = a.x + a.w, y1 = 1e9;   // 变异 BAR-11：本层不收下界")],
     [], ["内层视口下沿裁住"],
     "canvas 本层不收下界：NEST_LONG 内层内容溢出 72，76..88 有墨；上界仍收故 P126 全绿")

# BAR-12 Pillow 拿父层当最近裁剪（≈「内层那一刀不存在」）：只红 P135 的 base 那一半，
# P127（外层上界 0..12）仍绿 —— 两个判据各管一刀，缺一个另一个照样绿。
case("BAR-12", PL,
     [('    a0 = idx.get(cid)\n    if not a0:\n        return None',
       '    a0 = idx.get(cid)\n    if not a0:\n        return None\n'
       '    a0 = idx.get(a0.get("parent") or "") or a0   # 变异 BAR-12：拿父层当最近裁剪')],
     [], ["Pillow 后端内层下沿同判"],
     "Pillow 拿父层当最近裁剪：内层 72 那一刀被换成外层 132，P135 的 base 读到墨 0.0238；P127 同时红（0..12 0.0111）——两刀错位，一个判据只盯一刀")

# ---- M2-AV：外层视口下沿（收 LIM-9）两后端各一钉 ----
# BAR-13 只让 outer 这一层不受下界（a.id === 'outer' → y1 = 1e9）：
# AV_DIRECT 的 n7（126..145）在 136..148 露出墨，P136 红；NEST_LONG 的 inner 不受影响（P134 绿）。
case("BAR-13", CANVAS,
     [("    let x0 = a.x, y0 = a.y, x1 = a.x + a.w, y1 = a.y + a.h;",
       "    let x0 = a.x, y0 = a.y, x1 = a.x + a.w, "
       "y1 = a.id === 'outer' ? 1e9 : a.y + a.h;   // 变异 BAR-13：outer 本层不收下界")],
     [], ["外层视口下沿裁住"],
     "canvas outer 本层不收下界：AV_DIRECT 的 n7 溢出 132，136..148 有墨；inner 那刀仍收")

# BAR-14 Pillow 只看 outer 时把 clip 当不存在：AV_DIRECT 的 base 下沿出现墨，P137 红；
# NEST_LONG 的 inner 不动（P135 绿）—— 两把下沿刀各自由一条单层变异钉住。
case("BAR-14", PL,
     [('    idx = {a["id"]: a for a in boxes}\n    a0 = idx.get(cid)\n    if not a0:\n        return None',
       '    idx = {a["id"]: a for a in boxes}\n    a0 = idx.get(cid)\n    if not a0:\n        return None\n'
       '    if a0.get("id") == "outer" and str(b.get("id", "")).startswith("n"):\n'
       '        return None   # 变异 BAR-14：outer 那一刀不存在')],
     [], ["Pillow 后端外层下沿同判"],
     "Pillow outer 不裁：AV_DIRECT 的 base 136..148 有墨（0.0148），inner 的 P135 仍绿")

# ---- M2-AY：LIM-8 浅色第三色（241/245/249）两方向各一刀 ----
# BAR-15 容差 3 → 14：disabled 底 (241,245,249) 距白 max(14,10,6)=14 被判成底 → LIGHT 的 third 塌回旧值（~158），
# 分隔线 229 距白 26 > 14 仍为第三 → BARTILE/10_feed 判据仍绿（只红 P139）。
case("BAR-15", CKP,
     [("    const isNear = (p) => cdist(p, BG_RGB) <= BAND_BG_TOL;",
       "    const isNear = (p) => cdist(p, BG_RGB) <= 14;   // 变异 BAR-15：容差放到 14（浅色第三色 241 被判成底）")],
     [], ["浅色第三色可识别"],
     "距离容差 3 → 14：disabled 底 241/245/249 距白 14 被判成底，LIGHT third 从 ≥1000 塌回 ~158；分隔线 26 >14 仍第三故 P131/P132 绿")

# ---- M2-AZ：canvas 侧 Tabs 后置层（D79：记账 → 像素）四刀 ----
# BAR-16 指示条永远画第一段（MUT-10 同型）：t09（active=0，sel=tab_a）仍绿，
# t09b（dispatch 点 tab_b 后 sel=tab_b）指示条留在 tab_a → P140 红（underSel 0 / underOther 896）。
# check_api 35k 也红（sel 段在 k1，假 ctx 记到 x=24 而不是 248）。
case("BAR-16", CANVAS,
     [("        const act = kids.filter(k => k.sel)[0];",
       "        const act = kids[0];   // 变异 BAR-16：指示条永远画第一段")],
     ["35k"], ["指示条压在选中段上"],
     "指示条不跟 sel 走：t09b 的 896 个主色像素全落在 tab_a（段外），P140 红；t09 仍绿；35k 红")

# BAR-17 指示条铺满父盒（MUT-11 同型）：段外主色 1792 像素、indN 2688≠896 → P140 红；35k 红（w=672≠224）。
case("BAR-17", CANVAS,
     [("          ctx.fillRect(act.x * S, y + h - 2 * S, act.w * S, 2 * S);",
       "          ctx.fillRect(b.x * S, y + h - 2 * S, b.w * S, 2 * S);   // 变异 BAR-17：指示条铺满父盒")],
     ["35k"], ["指示条压在选中段上"],
     "指示条铺满父盒：t09/t09b 段外主色各 1792 像素、indN 2688≠896 → P140 红；35k 红")

# BAR-18 分隔线右移 2 逻辑像素：P141 读的边界列（k.x）被段边框主色占了 → frac 0；35l 红（[252,476]≠[248,472]）。
case("BAR-18", CANVAS,
     [("          ctx.fillRect(k.x * S, y + 8 * S, S, h - 12 * S);",
       "          ctx.fillRect((k.x + 2) * S, y + 8 * S, S, h - 12 * S);   // 变异 BAR-18：分隔线右移 2px")],
     ["35l"], ["分隔线贴段边界"],
     "分隔线右移 2px：段边界列上没有 MUTED（frac 0）→ P141 红；35l 红（[252,476]）")

# BAR-19 绘制顺序反了：paintAll 先画后置层、再画盒。35k/35l 走的是 zDraw（drawBox 后直接调 overlayTabs），
# 调用记账全绿；而真画面里 Tabs 的白底与基线把指示条/分隔线盖掉 → P140+P141 红。这一刀就是「记账不是像素」的正主。
case("BAR-19", CANVAS,
     [("  function paintGroup(ctx, boxes) {\n    boxes.forEach(b => drawBox(ctx, b));\n    overlayTabs(ctx, boxes);\n    overlayBars(ctx, boxes);\n  }",
       "  function paintGroup(ctx, boxes) {\n    overlayTabs(ctx, boxes);   // 变异 BAR-19：后置层在盒之前画（被 Tabs 白底盖住）\n    overlayBars(ctx, boxes);\n    boxes.forEach(b => drawBox(ctx, b));\n  }")],
     [], ["指示条压在选中段上", "分隔线贴段边界"],
     "paintAll 顺序反了：记账 35k/35l 全绿（不经过 paintAll），真像素 indN 0 → P140/P141 红")

# ---- M2-BA：遮罩下的后置层（借 CUI 的浮层层序）四刀 ----
# BAR-20 canvas：Tabs 后置层绕过遮罩（outer 的指示条改到整屏最后一次重画）——
# MASKOV 的 bg_ind 从蒙灰 (28,65,147) 变回纯主色 (37,99,235) → P142 红；滚动条仍随层（P144 绿）、Pillow 全绿。
case("BAR-20", CANVAS,
     [("      paintGroup(ctx, split.outer);\n"
       "      // 同屏多个遮罩只铺一次、不叠 alpha（规格卡 §3.4）：两次 blend 得 0.70，\n"
       "      // 而「叠几层」在契约里还没定义，先定成一层，两个后端才不会各算各的。\n"
       "      ctx.fillStyle = MASK_FILL;\n"
       "      ctx.fillRect(0, 0, cv.width, cv.height);\n"
       "      paintGroup(ctx, split.inner);",
       "      split.outer.forEach(b => drawBox(ctx, b));\n"
       "      overlayBars(ctx, split.outer);   // 变异 BAR-20：Tabs 指示条绕过遮罩\n"
       "      ctx.fillStyle = MASK_FILL;\n"
       "      ctx.fillRect(0, 0, cv.width, cv.height);\n"
       "      paintGroup(ctx, split.inner);\n"
       "      overlayTabs(ctx, boxes);")],
     [], ["遮罩下的 Tabs 指示条被蒙灰"],
     "canvas Tabs 后置层绕过遮罩：MASKOV bg_ind 回到纯主色，P142 红；Bar 仍随层、Pillow 仍绿")

# BAR-21 canvas：滚动条绕过遮罩（Tabs 仍随层）→ bg_bar 回到纯条色 → P144 红。
case("BAR-21", CANVAS,
     [("      paintGroup(ctx, split.outer);\n"
       "      // 同屏多个遮罩只铺一次、不叠 alpha（规格卡 §3.4）：两次 blend 得 0.70，\n"
       "      // 而「叠几层」在契约里还没定义，先定成一层，两个后端才不会各算各的。\n"
       "      ctx.fillStyle = MASK_FILL;\n"
       "      ctx.fillRect(0, 0, cv.width, cv.height);\n"
       "      paintGroup(ctx, split.inner);",
       "      split.outer.forEach(b => drawBox(ctx, b));\n"
       "      overlayTabs(ctx, split.outer);   // 变异 BAR-21：滚动条绕过遮罩\n"
       "      ctx.fillStyle = MASK_FILL;\n"
       "      ctx.fillRect(0, 0, cv.width, cv.height);\n"
       "      split.inner.forEach(b => drawBox(ctx, b));\n"
       "      overlayTabs(ctx, split.inner);\n"
       "      overlayBars(ctx, boxes);")],
     [], ["遮罩下的滚动条被蒙灰"],
     "canvas 滚动条绕过遮罩：MASKOV bg_bar 回到纯条色，P144 红；Tabs 仍随层、Pillow 仍绿")

# BAR-22 Pillow：Tabs 后置层改到所有组之后统一画（绕过遮罩）→ 只有 P143 红。
case("BAR-22", PL,
     [("        for b in group:\n"
       "            if b.get(\"kind\") == \"Tabs\" and b.get(\"vis\") is not False:\n"
       "                img = paint_tabs_overlay(img, boxes, b, W, H)",
       "        # 变异 BAR-22：组内不画 Tabs 后置层，改到所有组之后统一画（绕过遮罩）"),
      ("    if hidden:\n"
       "        print(f\"    （{hidden} 个盒 vis=false，未绘制）\")",
       "    for b in boxes:\n"
       "        if b.get(\"kind\") == \"Tabs\" and b.get(\"vis\") is not False:\n"
       "            img = paint_tabs_overlay(img, boxes, b, W, H)\n"
       "    if hidden:\n"
       "        print(f\"    （{hidden} 个盒 vis=false，未绘制）\")")],
     [], ["Pillow 后端遮罩下指示条同判"],
     "Pillow Tabs 后置层绕过遮罩：bg_ind 回到纯主色，P143 红；Pillow 滚动条仍随层、canvas 仍绿")

# BAR-23 Pillow：滚动条改到所有组之后统一画 → 只有 P145 红。
case("BAR-23", PL,
     [("        for b in group:\n"
       "            if b.get(\"kind\") == \"ScrollView\" and b.get(\"vis\") is not False:\n"
       "                img = paint_bar_overlay(img, boxes, b, W, H)",
       "        # 变异 BAR-23：组内不画滚动条，改到所有组之后统一画（绕过遮罩）"),
      ("    if hidden:\n"
       "        print(f\"    （{hidden} 个盒 vis=false，未绘制）\")",
       "    for b in boxes:\n"
       "        if b.get(\"kind\") == \"ScrollView\" and b.get(\"vis\") is not False:\n"
       "            img = paint_bar_overlay(img, boxes, b, W, H)\n"
       "    if hidden:\n"
       "        print(f\"    （{hidden} 个盒 vis=false，未绘制）\")")],
     [], ["Pillow 后端遮罩下滚动条同判"],
     "Pillow 滚动条绕过遮罩：bg_bar 回到纯条色，P145 红；Pillow Tabs 仍随层、canvas 仍绿")

ONLY = None
for i, a in enumerate(sys.argv):
    if a == "--only" and i + 1 < len(sys.argv):
        ONLY = [x.strip() for x in sys.argv[i + 1].split(",") if x.strip()]

# M2-AU：单实例锁。mut_bar 逐例改源文件 + build，两个进程并发会互相 restore，
# 症状是「每一例都红同一个与它无关的项」（本段实测：并发时 P134 在所有例上恒红 0.0153）。
LOCK = os.path.join(ROOT, ".csiv", "_mut.lock")
if os.path.exists(LOCK):
    try:
        pid = int((io.open(LOCK, encoding="utf-8").read() or "0").strip() or 0)
    except Exception:
        pid = 0
    alive = False
    if pid:
        try:
            os.kill(pid, 0)
            alive = True
        except Exception:
            alive = False
    if alive:
        print("ABORT 另一个 mut_bar 正在跑（pid %d）。并发会互相 restore，先等它结束或杀掉。" % pid)
        sys.exit(4)
with io.open(LOCK, "w", encoding="utf-8") as _lf:
    _lf.write(str(os.getpid()))
    _lf.flush()

results = []
restore_ok = True
for c in CASES:
    if ONLY and c["id"] not in ONLY:
        continue
    path = c["path"]
    bak = rd(path)
    crlf = "\r\n" in bak
    try:
        t = bak.replace("\r\n", "\n")
        for old, new in c["subs"]:
            assert t.count(old) == 1, c["id"] + " 锚点不唯一/不在：" + old[:60]
            t = t.replace(old, new, 1)
        wr(path, t.replace("\n", "\r\n") if crlf else t)
        okb, blog = True, ""
        if c["build"]:
            okb, blog = build_and_sync()
        acode, areds = run_api()
        pcode, preds, pskips = run_paint()
        hit_api = all(any(e in r for r in areds) for e in c["api"]) if c["api"] else True
        hit_paint = all(any(e in r for r in preds) for e in c["paint"]) if c["paint"] else True
        okapi = ((acode != 0 and hit_api) if c["api"] else (acode == 0 and not areds))
        okpaint = ((pcode != 0 and hit_paint) if c["paint"] else (pcode == 0 and not preds))
        okc = okb and okapi and okpaint and pskips == 0
        results.append({"id": c["id"], "ok": okc, "build": okb, "buildLog": blog,
                        "apiCode": acode, "apiReds": areds, "paintCode": pcode,
                        "paintReds": preds, "paintSkips": pskips,
                        "expectApi": c["api"], "expectPaint": c["paint"], "why": c["why"]})
        print("%-6s %s  api=%d red=%s | paint=%d skip=%d reds=%s  ← %s"
              % (c["id"], "PASS" if okc else "MISS", acode,
                 ",".join(areds[:6]) or "-", pcode, pskips,
                 " | ".join(preds) or "-", c["why"]))
        if not okb:
            print("   build 失败：", blog[-300:])
    finally:
        wr(path, bak)
        if c["build"]:
            okrb, rblog = build_and_sync()
            if not okrb:
                print("   !! restore build 失败（后续例会在变异基线上跑）：", rblog[-300:])
                restore_ok = False

green = sum(1 for r in results if r["ok"])
with io.open(os.path.join(ROOT, ".csiv", "mut_bar_result.json"), "w", encoding="utf-8") as f:
    f.write(json.dumps({"total": len(results), "pass": green, "cases": results},
                       ensure_ascii=False, indent=1))
print("\nRESULT %d/%d%s" % (green, len(results), "" if restore_ok else "（restore build 失败过）"))

acode, areds = run_api()
pcode, preds, pskips = run_paint()
print("restore-check: api=%d red=%s | paint=%d skip=%d red=%d"
      % (acode, ",".join(areds[:4]) or "-", pcode, pskips, len(preds)))
try:
    os.remove(LOCK)
except Exception:
    pass
sys.exit(0 if green == len(results) and acode == 0 and pcode == 0 and restore_ok else 3)
