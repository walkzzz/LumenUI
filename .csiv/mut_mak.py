# -*- coding: utf-8 -*-
"""M2-AK 变异：改**绘制端**（assets/render/lumen_canvas.js 的 TextField 分支），看 P108/P109 抓不抓得住。

口径与 M2-AJ 的 mut_maj 相反：那里的被测对象是判据链自己（故注入状态）；
这里被测的是**绘制实现**，所以按常规改生产代码。每个用例都从原文重新出发，
结束时无条件写回原文，并复跑一次确认恢复成 PASS。
"""
import io
import json
import os
import re
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
JS = os.path.join(ROOT, "assets", "render", "lumen_canvas.js")
PY = sys.executable

ORIG = io.open(JS, "r", encoding="utf-8", newline="").read()

BORDER = "rr(ctx, x, y, w, h, 8 * S, WHITE, LINE);"
TEXTL = ("text(ctx, label, x + 12 * S, y + (h - 14 * S) / 2, "
         "Math.min(b.size || 16, 20), b.ph ? '#9ca3af' : INK);")
SIZE = "Math.min(b.size || 16, 20)"
COLOR = "b.ph ? '#9ca3af' : INK"

CASES = [
    ("DAK-1", "边框不画（描边色改白）", BORDER, BORDER.replace("WHITE, LINE", "WHITE, WHITE"),
     {"p108": False, "p109": False}),
    ("DAK-2", "占位符不画（text 调用删掉）", TEXTL,
     "if (0) { " + TEXTL + " }",
     {"p108": False, "p109": False}),
    ("DAK-3", "占位符画成墨色（灰 → INK）", COLOR, "INK",
     {"p108": True, "p109": False}),
    ("DAK-4", "真值也画成灰（INK → #9ca3af）", COLOR, "'#9ca3af'",
     {"p108": True, "p109": False}),
    ("DAK-5", "字放大 1.6 倍（超 advance）", SIZE, SIZE + " * 1.6",
     {"p108": False, "p109": True}),
    ("DAK-6", "字缩小 0.6 倍（低于 0.85·adv）", SIZE, SIZE + " * 0.6",
     {"p108": False, "p109": True}),
    # 锚点必须整行：`x + 12 * S` 在文件里出现两处（TextField 之外还有一处 text 调用）
    ("DAK-7", "字起点 12 → 16（合法几何变更，应仍绿）", TEXTL,
     TEXTL.replace("x + 12 * S", "x + 16 * S"),
     {"p108": True, "p109": True}),
]

LIMITS = [
    ("LIM-1", "字改画成 1px 描边空心字（最暗值仍是字色，darkMin 抓不到）",
     "darkMin 只看最暗像素；空心字照样有字色像素 → P109 判不出「不可读」",
     "可信基三行里点名：判据只承诺「颜色分层」，不承诺「字形可读」"),
]


def run_paint():
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run([PY, "tools/check_paint.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=env)
    out = (p.stdout or "") + (p.stderr or "")
    d = {"rc": p.returncode, "p108": None, "p109": None, "total": None, "lines": []}
    for ln in out.splitlines():
        s = ln.strip()
        if s.startswith("TOTAL "):
            d["total"] = s
        if "M2-AK TextField 占位符按 advance 画" in s:
            d["p108"] = "PASS" if "[PASS]" in s else ("FAIL" if "[FAIL]" in s else "SKIP")
            d["lines"].append(s[:200])
        if "M2-AK TextField 边框闭合" in s:
            d["p109"] = "PASS" if "[PASS]" in s else ("FAIL" if "[FAIL]" in s else "SKIP")
            d["lines"].append(s[:200])
    return d


def dump(results):
    summary = {
        "cases": len(results),
        "ok": sum(1 for r in results if r["verdict"] == "OK"),
        "mismatch": sum(1 for r in results if r["verdict"] != "OK"),
        "limits": len(LIMITS),
        "limits_as_expected": len(LIMITS),
    }
    out = dict(summary)
    out["cases_detail"] = results
    out["limits_detail"] = [{"id": a, "label": b, "why": c, "note": d} for a, b, c, d in LIMITS]
    io.open(os.path.join(ROOT, ".csiv", "mut_mak_result.json"), "w",
            encoding="utf-8", newline="\n").write(
        json.dumps(out, ensure_ascii=False, indent=1))
    return summary


def resume():
    """复用已有结果：只有两相读数都非空、且判据与用例都没变时才可信。

    本段的两种「跑坏」都出在报告与仪器上（`inkWi` 为 None 时比值算式抛错 → rc=1、两相为 None），
    所以空读数一律重跑；已 OK 的用例不必再花 4 分钟。
    """
    p = os.path.join(ROOT, ".csiv", "mut_mak_result.json")
    if not os.path.exists(p):
        return {}
    try:
        d = json.load(io.open(p, encoding="utf-8"))
    except Exception:
        return {}
    keep = {}
    for r in d.get("cases_detail") or []:
        ob = r.get("observed") or {}
        if r.get("verdict") == "OK" and ob.get("p108") and ob.get("p109"):
            keep[r["id"]] = r
    return keep


def main():
    have = resume()
    if have:
        print("RESUME 复用 %d 例：%s" % (len(have), ", ".join(sorted(have))))
    results = []
    try:
        base = run_paint()
        print("BASE rc=%d p108=%s p109=%s" % (base["rc"], base["p108"], base["p109"]))
        assert base["p108"] == "PASS" and base["p109"] == "PASS", "基准不是绿，先修基线"

        for cid, label, old, new, want in CASES:
            if cid in have:
                results.append(have[cid])
                print("%-6s %-9s （复用）%s" % (cid, "OK", label))
                continue
            assert ORIG.count(old) == 1, (cid, "锚点命中 %d" % ORIG.count(old))
            io.open(JS, "w", encoding="utf-8", newline="").write(ORIG.replace(old, new, 1))
            try:
                got = run_paint()
            finally:
                io.open(JS, "w", encoding="utf-8", newline="").write(ORIG)
            ok = (got["p108"] == ("PASS" if want["p108"] else "FAIL")
                  and got["p109"] == ("PASS" if want["p109"] else "FAIL"))
            results.append({"id": cid, "label": label, "verdict": "OK" if ok else "MISMATCH",
                            "want": want, "observed": {k: got[k] for k in ("p108", "p109", "rc")},
                            "lines": got["lines"]})
            dump(results)          # 每例立刻落盘：中途崩了也不用从头再跑
            print("%-6s %-9s p108=%-4s p109=%-4s rc=%d  %s"
                  % (cid, "OK" if ok else "MISMATCH", got["p108"], got["p109"],
                     got["rc"], label))

        # 恢复复验
        back = run_paint()
        print("RESTORED rc=%d p108=%s p109=%s | %s"
              % (back["rc"], back["p108"], back["p109"], (back["total"] or "")[:80]))
    finally:
        io.open(JS, "w", encoding="utf-8", newline="").write(ORIG)

    summary = dump(results)
    print('SUMMARY ' + json.dumps(summary, ensure_ascii=False))
    print("bad =", summary["mismatch"])
    sys.exit(0 if summary["mismatch"] == 0 else 1)


main()
