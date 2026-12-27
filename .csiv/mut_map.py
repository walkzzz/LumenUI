# -*- coding: utf-8 -*-
"""M2-AP 变异：判据必须先被判。五红一绿。

改动只落在**被测物**上（MoonBit 库 / canvas 绘制层 / 观测器采样带），从不碰判据本体。
每改一次 MoonBit 都要 `moon build --target js --release` + `sync_api --apply` 才生效
（M2-AJ 立下的口径：两个后端读同一份产物，否则变异读的是旧代码）。
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
PROBE = os.path.join(ROOT, "probe", "lumen-moon")
SCROLL = os.path.join(PROBE, "scroll.mbt")
CANVAS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
KIND = os.path.join(ROOT, "tools", "canvas_kind.py")


def rd(p):
    return io.open(p, encoding="utf-8", newline="").read()


def wr(p, t):
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(t)
        f.flush()


def rebuild():
    p = subprocess.run(["moon", "build", "--target", "js", "--release"],
                       cwd=PROBE, capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        raise RuntimeError("moon build 失败：" + (p.stdout or "")[-400:])
    q = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sync_api.py"), "--apply"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if q.returncode != 0:
        raise RuntimeError("sync_api 失败：" + (q.stdout or "")[-300:])


def run_api():
    p = subprocess.run(["node", os.path.join(ROOT, "tools", "check_api.mjs")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    reds = re.findall(r"^FAIL (\S+)", p.stdout, re.M) + re.findall(r"^\[FAIL\] (\S+)", p.stdout, re.M)
    return p.returncode, reds


def run_paint():
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_paint.py")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    reds = []
    for line in (p.stdout or "").splitlines():
        if line.startswith("[FAIL]"):
            m = re.search(r"\] (M2-AP [^（]+)", line)
            if m:
                reds.append(m.group(1).strip())
    return p.returncode, reds


CASES = []


def case(cid, path, subs, expect_api, expect_paint, needs_rebuild, why):
    CASES.append(dict(id=cid, path=path, subs=subs, api=expect_api, paint=expect_paint,
                      rebuild=needs_rebuild, why=why))


# MAP-1 钳位上界失效 → 41b（回显 999 而非 68）+ P125c（999 与 68 不同画）
case("MAP-1", SCROLL, [("""    } else if e.1 > m {""", """    } else if e.1 > m + 100000 {""")],
     ["41b"], ["钳位"], True, "钳位失效后 999 与 68 变成两种画法")

# MAP-2 位移不减 → 41a（f1 仍 12）
case("MAP-2", SCROLL, [("""            out[i] = copy_box(b, b.y - off)""", """            out[i] = copy_box(b, b.y)""")],
     ["41a"], [], True, "偏移算出来了但没落到盒上")

# MAP-3 可见性不看滚动祖先 → 41c（f1 在 68 时仍 true）
case("MAP-3", SCROLL, [("""    let anc = scroll_ancestors(boxes, b.id)""", """    let anc : Array[String] = []""")],
     ["41c"], [], True, "没有滚动祖先就没有裁剪，滚出的仍在")

# MAP-4 绘制层忽略 vis 与 clip → P125a（上沿带出现 f2 的上半截）
case("MAP-4", CANVAS, [("""    if (b.vis === false) return;""", """    if (false) return;"""),
                       ("""    if (b.clip) {
      // 按最近滚动祖先的视口裁一刀：ctx.save/clip 是浏览器自己的能力，不需要我们算行宽
      return drawClipped(ctx, b);
    }""", """    if (false) {
      return drawClipped(ctx, b);
    }""")],
     [], ["滚出"], False, "不裁剪时，部分滚出的元素会溢出到视口上沿以上")

# MAP-5 打**观测器本身**：把「条带」在纵向上多算 48（把 f2 的上半截包进来）→ P125a 必须红。
# 之所以不能改 check_paint 里的 scroll_spec：那是判据侧（改判据不是变异）。
# 这条证明判据绿是因为「这条带确实干净」，而不是「观测器怎么量都干净」。
case("MAP-5", KIND,
     [("""    const vb = { x: 0, y: region.y0, w: W / sc, h: region.y1 - region.y0, clip: '' };
    regionInk = +inkIn(vb, 0, region.y0, W / sc, region.y1).r.toFixed(4);""",
       """    const vb = { x: 0, y: region.y0, w: W / sc, h: region.y1 - region.y0 + 48, clip: '' };
    regionInk = +inkIn(vb, 0, region.y0, W / sc, region.y1 + 48).r.toFixed(4);""")],
     [], ["滚出"], False, "条带多算 48 后能读到墨——证明判据咬的是具体这条带")

# MAP-6 合法：偏移 0 时早退（跳过平移循环）→ 盒表逐字节不变 → 必须全绿
case("MAP-6", SCROLL, [("""      let off = offset_for(scroll, s.id)
      if off != 0 {""", """      let off = offset_for(scroll, s.id)
      if off > 0 {""")],
     [], [], True, "off>0 与 off!=0 在钳位后等价（负偏移已被钳为 0），语义无关")

results = []
for c in CASES:
    path = c["path"]
    bak = rd(path)
    canvas_bak = rd(CANVAS)
    crlf = "\r\n" in bak
    try:
        t = bak.replace("\r\n", "\n")
        for old, new in c["subs"]:
            assert old in t, c["id"] + " 锚点不在：" + old[:50]
            t = t.replace(old, new, 1)
        wr(path, t.replace("\n", "\r\n") if crlf else t)
        if c["rebuild"]:
            rebuild()
        acode, areds = run_api()
        pcode, preds = run_paint()
        hit_api = all(any(r.startswith(e) for r in areds) for e in c["api"]) if c["api"] else True
        hit_paint = all(any(e in r for r in preds) for e in c["paint"]) if c["paint"] else True
        if c["api"] or c["paint"]:
            okc = hit_api and hit_paint and (acode != 0 or pcode != 0)
        else:
            okc = acode == 0 and pcode == 0 and not areds and not preds
        results.append({"id": c["id"], "ok": okc, "apiCode": acode, "paintCode": pcode,
                        "apiReds": areds, "paintReds": preds,
                        "expectApi": c["api"], "expectPaint": c["paint"], "why": c["why"]})
        print("%-7s %s  api=%d red=%s | paint=%d red=%s  ← %s"
              % (c["id"], "PASS" if okc else "MISS", acode, ",".join(areds) or "-",
                 pcode, ",".join(preds) or "-", c["why"]))
    finally:
        wr(path, bak)
        wr(CANVAS, canvas_bak)
        if c["rebuild"]:
            rebuild()

green = sum(1 for r in results if r["ok"])
with io.open(os.path.join(ROOT, ".csiv", "mut_map_result.json"), "w", encoding="utf-8") as f:
    f.write(json.dumps({"total": len(results), "pass": green, "cases": results},
                       ensure_ascii=False, indent=1))
print("\nRESULT %d/%d" % (green, len(results)))

acode, areds = run_api()
pcode, preds = run_paint()
print("restore-check: api=%d red=%s | paint=%d red=%s"
      % (acode, ",".join(areds) or "-", pcode, ",".join(preds) or "-"))
sys.exit(0 if green == len(results) and acode == 0 and pcode == 0 else 3)
