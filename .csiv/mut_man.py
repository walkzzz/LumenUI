# -*- coding: utf-8 -*-
"""M2-AN 变异：六例，每例只改一处，看**该红的红、不该红的不红**。

为什么五例改需求端（`rich.mbt`）或绘制端（`lumen_canvas.js`）各半：
- 改编译器：验「判据能不能抓住算错」（MAN-1 / MAN-5）
- 改绘制端：验「判据能不能抓住画错」（MAN-2 / MAN-3 / MAN-4）
- MAN-6 是**合法变更**：把链接从主色改成正文色，规则没被破坏 → 六条必须全绿。
  没有这一例，判据只会越来越紧，紧到把「换颜色」也算破坏（M2-AL/M2-AM 的同型教训）。

每例的期望（写死在这里，跑完逐条比对）：
  MAN-1 → P116 红（其余 M2-AN 项不许红）
  MAN-2 → P117 红
  MAN-3 → P119 红
  MAN-4 → P123 红
  MAN-5 → P124 红
  MAN-6 → 一条都不红
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
MOON = os.path.join(ROOT, "probe", "lumen-moon")
RICH = os.path.join(MOON, "rich.mbt")
CANVAS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
OUT = os.path.join(ROOT, ".csiv", "mut_man_result.json")


def rebuild():
    r = subprocess.run(["moon", "build", "--target", "js", "--release"], cwd=MOON,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("moon build 失败：\n" + (r.stdout or "")[-2000:] + (r.stderr or "")[-2000:])
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sync_api.py"), "--apply"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("sync_api 失败：\n" + (r.stdout or "")[-1500:])


def paint_fails():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_paint.py")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    fails = [ln.split("] ", 1)[1] for ln in (r.stdout or "").splitlines() if ln.startswith("[FAIL] ")]
    total = [ln for ln in (r.stdout or "").splitlines() if ln.startswith("TOTAL ")]
    return r.returncode, fails, (total[0] if total else "")


def read(p):
    t = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in t
    return t.replace("\r\n", "\n"), crlf


def write(p, t, crlf):
    if crlf:
        t = t.replace("\n", "\r\n")
    io.open(p, "w", encoding="utf-8", newline="").write(t)


# ---- 六个变异：(名字, 说明, 文件, 施加函数, 期望红的判据号, 是否要重建) ----

def m1(t):
    return re.sub(r"fn rt_hsize\(lv : Int\) -> Int \{.*?\n\}",
                  "fn rt_hsize(lv : Int) -> Int {\n  if lv > 0 {\n    14\n  } else {\n    14\n  }\n}",
                  t, count=1, flags=re.S)


def m2(t):
    old = "if (role === 'md_bullet') { rr(ctx, x, y, w, h, h / 2, MUTED_INK); return; }"
    new = "if (role === 'md_bullet') { ctx.fillStyle = MUTED_INK; ctx.fillRect(x, y, w, h); return; }"
    return t.replace(old, new, 1)


def m3(t):
    old = "if (role === 'md_code_block') { rr(ctx, x, y, w, h, 4 * S, CODE_BG); return; }"
    new = "if (role === 'md_code_block') { return; }"
    return t.replace(old, new, 1)


def m4(t):
    old = """          ctx.moveTo(x + w / 2, y);
          ctx.lineTo(x + w, y + h);
          ctx.lineTo(x, y + h);"""
    new = """          ctx.moveTo(x + w / 2, y + h);
          ctx.lineTo(x + w, y);
          ctx.lineTo(x, y);"""
    return t.replace(old, new, 1)


def m5(t):
    old = "  let gap = 36"
    new = "  let gap = 20"
    return t.replace(old, new, 1)


def m6(t):
    old = "if (role === 'md_link') { text(ctx, b.label, x, y + 4 * S, 14, PRIMARY); return; }"
    new = "if (role === 'md_link') { text(ctx, b.label, x, y + 4 * S, 14, INK); return; }"
    return t.replace(old, new, 1)


# 注：check_paint 的 FAIL 行只打「M2-AN <判据标题>」，不打 P 号（P 号是代码里的变量名）。
# 所以这里用标题片段匹配，并且断言「恰好红这一条」——多红一条也算失败，
# 否则变异会顺带踩坏别的量，别人看不出来。
CASES = [
    ("MAN-1", "标题字号写死 14（rt_hsize 全返回 14）", RICH, m1, ["标题分级"], True),
    ("MAN-2", "列表圆点画成方块（fillRect 取代 rr）", CANVAS, m2, ["圆点是圆的"], False),
    ("MAN-3", "代码块不铺底色（底板不画）", CANVAS, m3, ["代码块底比字浅"], False),
    ("MAN-4", "箭头三角上下翻转（尖端朝下）", CANVAS, m4, ["箭头朝上且对准"], False),
    ("MAN-5", "层间距 36 → 20（层距不再等于 h+36）", RICH, m5, ["层次等距"], True),
    ("MAN-6", "**合法**：链接不上主色（改正文色）", CANVAS, m6, [], False),
]

results = []
for name, why, path, fn, want, need_build in CASES:
    src, crlf = read(path)
    mut = fn(src)
    if mut == src:
        print("!! %s 没改到（锚点漂了）" % name)
        results.append({"id": name, "why": why, "mutation": "MISS", "ok": False})
        continue
    write(path, mut, crlf)
    try:
        if need_build:
            rebuild()
        rc, fails, total = paint_fails()
        hit = [f for f in fails]
        want_ok = all(any(w in f for f in fails) for w in want)
        ok = want_ok and len(fails) == len(want)
        print("%-6s rc=%d 红 %d 条：%s" % (name, rc, len(fails), " | ".join(hit) if hit else "（无）"))
        print("        期望 %s → %s" % (want or ["（全绿）"], "OK" if ok else "MISMATCH"))
        results.append({
            "id": name, "why": why, "ok": ok, "rc": rc, "total": total,
            "fails": hit, "want": want,
        })
    finally:
        write(path, src, crlf)
        if need_build:
            rebuild()

# 收尾：还原后再跑一次，确认基线与还原后都干净
rc, fails, total = paint_fails()
print("\n还原后：rc=%d 红=%d  %s" % (rc, len(fails), total))
io.open(OUT, "w", encoding="utf-8", newline="\n").write(
    json.dumps({"cases": results, "restore": {"rc": rc, "fails": fails, "total": total}},
               ensure_ascii=False, indent=1))
bad = [r for r in results if not r["ok"]]
print("RESULT", "OK %d/%d" % (len(results) - len(bad), len(results)) if not bad else
      "FAIL %s" % ",".join(r["id"] for r in bad))
sys.exit(0 if (not bad and rc == 0) else 1)
