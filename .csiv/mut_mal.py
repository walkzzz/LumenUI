# -*- coding: utf-8 -*-
"""M2-AL 变异：改**绘制端**（assets/render/lumen_canvas.js 的 `case 'Chart'`），看 P110–P114 抓不抓得住。

与 mut_mak 同一口径：被测对象是绘制实现，按常规改生产代码；每例从原文重新出发，
结束时无条件写回原文，最后复跑一次确认恢复成 PASS。

**只钉目标判据**：一条变异连带红两条，说明的是「判据之间有耦合」这一事实，不是失败。
（例如把柱整体画粗会同时动 inkH 与 bot —— 那不是判据坏了，是变异不干净。所以用例里
 每条变异都尽量只动一个量：抬高柱顶（高度变、底不变）、下移柱脚（底变、高度不变）……）
"""
import io
import json
import os
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
JS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
PY = sys.executable

ORIG = io.open(JS, "r", encoding="utf-8", newline="").read()

BAR = "rr(ctx, x, y, w, h, 2 * S, PRIMARY); return;"
GRID = "ctx.fillStyle = MUTED; ctx.fillRect(x, y, w, Math.max(1, h)); return;"
LBLX = "text(ctx, label, x + w / 2, y, 10, MUTED_INK, 'center'); return;"

CASES = [
    # DAL-1 只抬柱顶：高度变、底不动 → 只有「像素 inkH ≈ 盒 h」该红
    ("DAL-1", "柱顶抬高 20%（高度与盒 h 脱钩）", BAR,
     "rr(ctx, x, y - h * 0.2, w, h * 1.2, 2 * S, PRIMARY); return;",
     {"p110": "FAIL"}),
    # DAL-2 只移柱脚：底变、高度不变 → 只有「柱脚贴轴」该红
    ("DAL-2", "柱脚整体下移 6px（越出 plot 底）", BAR,
     "rr(ctx, x, y + 6 * S, w, h, 2 * S, PRIMARY); return;",
     {"p111": "FAIL"}),
    # DAL-3 破坏网格间距：把 y 量化到 8px 栅格（33 → 32/40 交替），条数不变、颜色不变
    ("DAL-3", "网格 y 量化到 8px（间距 33 → 32/40 交替）", GRID,
     "ctx.fillStyle = MUTED; ctx.fillRect(x, Math.round(y / 8) * 8, w, Math.max(1, h)); return;",
     {"p112": "FAIL"}),
    # DAL-4 标签字号 10 → 14：墨宽 28 > 盒宽 +2（盒宽按 10px 算的）→ 出盒
    ("DAL-4", "横轴标签字号 10 → 14（墨宽超出盒宽）", LBLX,
     "text(ctx, label, x + w / 2, y, 14, MUTED_INK, 'center'); return;",
     {"p113": "FAIL"}),
    # DAL-5 柱色变网格色：barSpan 的基准色采样失效 → inkH 读成 0
    ("DAL-5", "柱色 PRIMARY → MUTED（与网格同色）", BAR,
     "rr(ctx, x, y, w, h, 2 * S, MUTED); return;",
     {"p110": "FAIL"}),
    # DAL-6 圆角 2 → 0：合法几何变更，全部应仍绿（这是「判据不许太紧」的对照）
    ("DAL-6", "柱圆角 2 → 0（合法变更，应仍绿）", BAR,
     "rr(ctx, x, y, w, h, 0, PRIMARY); return;",
     {"p110": "PASS", "p111": "PASS", "p112": "PASS", "p113": "PASS", "p114": "PASS"}),
]

LIMITS = [
    ("LIM-1", "缺省 spec 是 8 个两字标签 → 槽 38、标签宽 20 → step=1",
     "P110–P114 的缺省样本走不到抽稀分支（step>1）：P114 在缺省 spec 下只验证了 step=1 的平凡情形",
     "抽稀正确性的非平凡证据在 check_api 39f（12 点 spec、step=2、盒数 ceil(n/step)）——两层各覆盖一段，"
     "但「抽稀 + 像素」这一格目前谁都不管"),
    ("LIM-2", "绘制端只有一个 y 来源（盒表的 y）",
     "网格「画到别处」只能靠改算式（DAL-3 的量化）；换成「按索引偏移」在绘制端根本不可达",
     "可信基三行：P112 承诺「同一份盒表画出来的网格等距」，不承诺「别的实现也会等距」"),
    ("LIM-3", "barSpan 的基准色取「柱盒上方 4px 同一列」",
     "柱顶抬高超过 4px（DAL-1）时基准点落进柱体，读数从「墨高」退化成「与柱色不同的高」"
     "（实测 inkH 从 50 掉到 2.5）。判据仍红——抓得到，但读数不再等于柱高",
     "这是「观测器基准点必须落在被测物之外」这条通用前提的具体失效方式；"
     "DAL-1 同时红 P110+P111 就是这个退化造成的连带，不是两条判据串味"),
]

KEYS = {
    "p110": "M2-AL 柱高服从数据",
    "p111": "M2-AL 零基线",
    "p112": "M2-AL 刻度等距",
    "p113": "M2-AL 标签不重叠",
    "p114": "M2-AL 抽稀步长与规则一致",
}


def run_paint():
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run([PY, "tools/check_paint.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=env)
    out = (p.stdout or "") + (p.stderr or "")
    d = {"rc": p.returncode, "total": None, "lines": []}
    for k in KEYS:
        d[k] = None
    for ln in out.splitlines():
        s = ln.strip()
        if s.startswith("TOTAL "):
            d["total"] = s
        for k, mark in KEYS.items():
            if mark in s:
                d[k] = "PASS" if "[PASS]" in s else ("FAIL" if "[FAIL]" in s else "SKIP")
                d["lines"].append(s[:220])
    return d


def dump(results):
    summary = {
        "cases": len(results),
        "ok": sum(1 for r in results if r["verdict"] == "OK"),
        "mismatch": sum(1 for r in results if r["verdict"] != "OK"),
        "limits": len(LIMITS),
    }
    out = dict(summary)
    out["cases_detail"] = results
    out["limits_detail"] = [{"id": a, "label": b, "why": c, "note": d} for a, b, c, d in LIMITS]
    io.open(os.path.join(ROOT, ".csiv", "mut_mal_result.json"), "w",
            encoding="utf-8", newline="\n").write(json.dumps(out, ensure_ascii=False, indent=1))
    return summary


def resume():
    """只复用「被钉的判据都读到过」的 OK 例——空读数正是本段最容易出的坏法（仪器没采到）。"""
    p = os.path.join(ROOT, ".csiv", "mut_mal_result.json")
    if not os.path.exists(p):
        return {}
    try:
        d = json.load(io.open(p, encoding="utf-8"))
    except Exception:
        return {}
    keep = {}
    for r in d.get("cases_detail") or []:
        if r.get("verdict") != "OK":
            continue
        ob = r.get("observed") or {}
        if all(ob.get(k) for k in (r.get("want") or {})):
            keep[r["id"]] = r
    return keep


def main():
    have = resume()
    if have:
        print("RESUME 复用 %d 例：%s" % (len(have), ", ".join(sorted(have))))
    results = []
    try:
        base = run_paint()
        print("BASE rc=%d %s | %s" % (base["rc"], {k: base[k] for k in KEYS}, (base["total"] or "")[:70]))
        assert base["rc"] == 0 and all(base[k] == "PASS" for k in KEYS), "基准不是绿，先修基线"

        for cid, label, old, new, want in CASES:
            if cid in have:
                results.append(have[cid])
                print("%-6s %-9s （复用）%s" % (cid, "OK", label))
                continue
            assert ORIG.count(old) == 1, (cid, "锚点命中 %d 次" % ORIG.count(old))
            io.open(JS, "w", encoding="utf-8", newline="").write(ORIG.replace(old, new, 1))
            try:
                got = run_paint()
            finally:
                io.open(JS, "w", encoding="utf-8", newline="").write(ORIG)
            bad = [k for k, v in want.items() if got.get(k) != v]
            results.append({"id": cid, "label": label, "want": want,
                            "verdict": "OK" if not bad else "MISMATCH",
                            "observed": {k: got[k] for k in KEYS},
                            "rc": got["rc"], "total": got["total"], "lines": got["lines"]})
            dump(results)
            print("%-6s %-9s %s rc=%d  %s"
                  % (cid, "OK" if not bad else "MISMATCH",
                     " ".join("%s=%s" % (k, got[k]) for k in KEYS), got["rc"], label))
            if bad:
                print("       期望不符：%s" % bad)

        back = run_paint()
        print("RESTORED rc=%d %s | %s"
              % (back["rc"], {k: back[k] for k in KEYS}, (back["total"] or "")[:70]))
    finally:
        io.open(JS, "w", encoding="utf-8", newline="").write(ORIG)

    summary = dump(results)
    print("SUMMARY " + json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if summary["mismatch"] == 0 else 1)


main()
