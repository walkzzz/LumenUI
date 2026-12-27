# -*- coding: utf-8 -*-
"""M2-AQ 变异：判据必须先被判。五红一绿，外加 restore-check。

与 `mut_map.py` 的分工：那一份改的是**偏移四步**（MoonBit 库侧，要 rebuild + sync），
这一份改的是**两个绘制后端**（手写 JS / 手写 Python），不需要 moon build——
M2-AQ 的缺陷本来就不在库侧（盒表逐层是对的），而在「拿到盒表之后怎么裁」。

必须两个后端各有一例（AQ-2 打 Pillow、AQ-1 打 canvas）：
只打 canvas 的话，`tools/paint_layout.py` 保持单层也全绿——这正是 D4 的由来。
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


def rd(p):
    return io.open(p, encoding="utf-8", newline="").read()


def wr(p, t):
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(t)
        f.flush()


def run_api():
    p = subprocess.run(["node", os.path.join(ROOT, "tools", "check_api.mjs")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    reds = re.findall(r"^FAIL (\S+)", p.stdout, re.M)
    return p.returncode, reds


def run_paint():
    """返回 (rc, 所有红项名, skip 数)。红项**不限** M2-AQ：变异落在共享后端上，
    老判据一起红是正常的——判定只看目标片段有没有出现。"""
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


def case(cid, path, subs, expect_paint, why):
    CASES.append(dict(id=cid, path=path, subs=subs, paint=expect_paint, why=why))


# ---- canvas 侧 ----
# AQ-1 回退单层：只裁 `b.clip` 这一盒，不沿 parent 上溯。
# 期望红：P126a（外层视口之上出现墨）、P126b（t3 的 0..12 又读到墨）。
case("AQ-1", CANVAS,
     [("""    let cur = a.parent ? CLIP_INDEX.get(a.parent) : null;""",
       """    let cur = null;   // M2-AQ 变异 AQ-1：不回上溯 = 只裁最近一层""")],
     ["外层视口之上零墨", "裁在该停处"], "回退到单层裁剪：t3 的 0..12 溢出到外层视口之上")

# AQ-3 把「求交」改成「求并」（max/min 反向）：合成一个**比任何单层都大**的矩形。
# 期望红：P126a —— 证明被咬住的是「交集」这个动作本身，而不是「动了代码就会红」。
case("AQ-3", CANVAS,
     [("""        if (cur.x > x0) x0 = cur.x;
        if (cur.y > y0) y0 = cur.y;
        if (cur.x + cur.w < x1) x1 = cur.x + cur.w;
        if (cur.y + cur.h < y1) y1 = cur.y + cur.h;""",
       """        if (cur.x < x0) x0 = cur.x;
        if (cur.y < y0) y0 = cur.y;
        if (cur.x + cur.w > x1) x1 = cur.x + cur.w;
        if (cur.y + cur.h > y1) y1 = cur.y + cur.h;""")],
     ["外层视口之上零墨"], "把交集写成并集：裁剪区反而变大")

# AQ-4 把整层裁剪切掉（`clipRectOf` 直接返回 null）：内外两刀一起丢。
# 期望红：P126a（0..12 带 0.03）、P126b（t3 的 0..12 出现墨）。
# 中间试过两版都 MISS：①起点换成盒自己（parent 链照旧上溯，交集不变）；②起点置无穷大
# （只丢内层那一刀，而内层下沿在现有样本里墨带不可达 → 记 LIM-3）。变异自己也要被检查（§6 偏差 A1）。
case("AQ-4", CANVAS,
     [("""  function clipRectOf(b) {
    if (!CLIP_INDEX) return null;""",
       """  function clipRectOf(b) {
    return null;   // M2-AQ 变异 AQ-4：整层不裁
    if (!CLIP_INDEX) return null;""")],
     ["外层视口之上零墨", "裁在该停处"], "裁剪整层消失：内外两刀都没了")

# AQ-6 合法变异：沿 `clip` 字段链上溯（等价路径）→ 必须全绿。
# ScrollView 的 clip 指向它自己的滚动祖先，所以 clip 链 = parent 链过滤掉非滚动祖先的结果。
case("AQ-6", CANVAS,
     [("""      cur = cur.parent ? CLIP_INDEX.get(cur.parent) : null;""",
       """      cur = CLIP_INDEX.get(cur.clip || cur.parent);   // M2-AQ 变异 AQ-6：走 clip 链（等价）""")],
     [], "clip 链与 parent 链在本样本上等价（inner.clip=outer、outer.clip=空）")

# ---- Pillow 侧 ----
# AQ-2 回退单层 → 只有 P127 红，canvas 三项仍绿（这就是「两个后端各判一次」的意义）。
case("AQ-2", PL,
     [("""    cur = idx.get(a0.get("parent") or "")""",
       """    cur = None   # M2-AQ 变异 AQ-2：不回上溯""")],
     ["Pillow 后端同裁"], "Pillow 回退单层：canvas 三项仍绿、唯 P127 红")

# AQ-5 Pillow 侧的合法变异：沿 `clip` 字段链上溯（等价路径）→ 必须全绿。
# 与 AQ-6 一一对应：两个后端各有一条「换条等价路走」的对照，
# 否则「判据绿」可能只是「这两行代码没被别人改过」而不是「语义没变」。
case("AQ-5", PL,
     [("""        cur = idx.get(cur.get("parent") or "")""",
       """        cur = idx.get(cur.get("clip") or cur.get("parent") or "")   # M2-AQ 变异 AQ-5：走 clip 链（等价）""")],
     [], "Pillow 侧 clip 链与 parent 链等价（inner.clip=outer、outer.clip=空）")

results = []
for c in CASES:
    path = c["path"]
    bak = rd(path)
    crlf = "\r\n" in bak
    try:
        t = bak.replace("\r\n", "\n")
        for old, new in c["subs"]:
            assert t.count(old) == 1, c["id"] + " 锚点不唯一/不在：" + old[:60]
            t = t.replace(old, new, 1)
        wr(path, t.replace("\n", "\r\n") if crlf else t)
        acode, areds = run_api()
        pcode, preds, pskips = run_paint()
        hit = all(any(e in r for r in preds) for e in c["paint"]) if c["paint"] else True
        if c["paint"]:
            okc = hit and pcode != 0 and pskips == 0 and acode == 0
        else:
            okc = acode == 0 and pcode == 0 and not areds and not preds
        results.append({"id": c["id"], "ok": okc, "apiCode": acode, "paintCode": pcode,
                        "apiReds": areds, "paintReds": preds, "paintSkips": pskips,
                        "expectPaint": c["paint"], "why": c["why"]})
        print("%-6s %s  api=%d red=%s | paint=%d skip=%d red=%s  ← %s"
              % (c["id"], "PASS" if okc else "MISS", acode, ",".join(areds) or "-",
                 pcode, pskips, " | ".join(preds) or "-", c["why"]))
    finally:
        wr(path, bak)

green = sum(1 for r in results if r["ok"])
with io.open(os.path.join(ROOT, ".csiv", "mut_aq_result.json"), "w", encoding="utf-8") as f:
    f.write(json.dumps({"total": len(results), "pass": green, "cases": results},
                       ensure_ascii=False, indent=1))
print("\nRESULT %d/%d" % (green, len(results)))

acode, areds = run_api()
pcode, preds, pskips = run_paint()
print("restore-check: api=%d red=%s | paint=%d skip=%d red=%s"
      % (acode, ",".join(areds) or "-", pcode, pskips, ",".join(preds) or "-"))
sys.exit(0 if green == len(results) and acode == 0 and pcode == 0 else 3)
