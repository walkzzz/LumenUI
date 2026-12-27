# -*- coding: utf-8 -*-
"""M2-AM 变异：改**编译器**（probe/lumen-moon/chart.mbt 的 R6 抽稀），看 P115 抓不抓得住。

## 为什么这一段的变异打在编译器、不打在绘制端（规格卡 §2 D4）

M2-AL 的 `mut_mal.py` 打绘制端，因为那时被测的是「盒表 → 像素」这一段保真。
抽稀不是绘制端的概念 —— `lumen_canvas.js` 只画盒表给它的盒，它根本不知道「该不该少」。
「少不少」这个决定只在 `chart.mbt` 里做过一次。**一条规则一个主人**：
要证明「抽稀判据抓得住抽稀的坏」，坏必须注入到做决定的那一侧。

## 代价：每例都要重建两面

改 `.mbt` 之后必须 `moon build --target js --release` + `tools/sync_api.py --apply`，
否则 check_paint 读的是旧副本（M2-AJ 的 D96 已把这条钉成 P0 前置）。
每例「改 → 建 → 判 → 还原 → 重建」一次，全程五次构建。

## 三例

  MAM-1  step 恒 1（不抽稀）        -> P115 红（标签 12 ≠ 6）
  MAM-2  标签整体平移一个槽（错位）  -> P115 红（对柱偏移 25，间距与不相交都不变）
  MAM-3  柱宽 6/10 → 5/10（合法）   -> P110–P115 全绿（反向：判据不许太紧）

MAM-2 选「整体平移」而不是「把标签序号当柱序号用」：后者的像素后果是 6 个标签挤在前半，
同时冲撞「不相交」与「不对柱」两条分项，**分不清是哪条抓到的**。整体平移只动 e。
"""
import io
import json
import os
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
MBT = os.path.join(ROOT, "probe", "lumen-moon", "chart.mbt")
PROBE = os.path.join(ROOT, "probe", "lumen-moon")
PY = sys.executable

ORIG = io.open(MBT, "r", encoding="utf-8", newline="").read()
EOL = "\r\n" if ORIG.count("\r\n") else "\n"


def anchor(s):
    """把 LF 写的锚点换成文件真实行尾。"""
    return s.replace("\n", EOL)


STEP_ANCHOR = anchor("  } else if lw <= slot {\n")
CX_ANCHOR = anchor("      let cx = plot_x + i * slot + slot / 2\n")
BW_ANCHOR = anchor("  let bw = slot * 6 / 10\n")

CASES = [
    ("MAM-1", "step 恒 1（不抽稀：该少的没少）", STEP_ANCHOR,
     anchor("  } else if true {\n"),
     {"p115": "FAIL"}),
    ("MAM-2", "标签中心整体平移一个槽（6 个标签仍不相交，但每个都对到隔壁柱）", CX_ANCHOR,
     anchor("      let cx = plot_x + i * slot + slot / 2 + slot\n"),
     {"p115": "FAIL"}),
    ("MAM-3", "柱宽 slot*6/10 → slot*5/10（合法几何变更，应仍绿）", BW_ANCHOR,
     anchor("  let bw = slot * 5 / 10\n"),
     {"p110": "PASS", "p111": "PASS", "p112": "PASS", "p113": "PASS",
      "p114": "PASS", "p115": "PASS"}),
]

LIMITS = [
    ("LIM-1", "P115 只钉 `ceil(n/step)` 与「对柱」两条",
     "P115 不验「抽稀是否就该抽这么多」——step 的算法由 check_api 39f 与 P114 的「槽宽×步长 ≥ 最宽标签」钉",
     "两层分工是刻意的：像素层判「画出来对不对」，盒层判「算得对不对」。若像素层也重算 step，"
     "就成了同一份实现的第二个副本（规则 13①）"),
    ("LIM-2", "第二屏的柱数（12）与标签宽（30）是样本性质，不是判据性质",
     "换一个 6 点 4 字标签的样本，step 仍是 2 而柱数变 6，P115 的 a/b 会同时变",
     "所以 P115 的 a/b 常数是从 CHART_SPEC2 推出来的（12 / ceil(12/2)），两者写在同一处；"
     "改样本必须同时改这两项，不能只改一侧凑绿"),
    ("LIM-3", "MAM-2 的整体平移在盒表里是合法的几何（x 变、w 不变、不越界）",
     "盒层没有任何判据能抓到它——39f 只看盒数与步长，P114 只看步长与槽宽",
     "这正是 P115 存在的理由：**索引错位是盒层不可见、像素层可见**的一类坏法"),
]

KEYS = {
    "p110": "M2-AL 柱高服从数据",
    "p111": "M2-AL 零基线",
    "p112": "M2-AL 刻度等距",
    "p113": "M2-AL 标签不重叠",
    "p114": "M2-AL 抽稀步长与规则一致",
    "p115": "M2-AM 抽稀的像素证据",
}


def sh(cmd, cwd):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    return p.returncode, ((p.stdout or "") + (p.stderr or ""))


def rebuild():
    """改完 .mbt 的两步同样是「判据要读的那一面」：构建 + 拷贝。返回 (ok, why)。"""
    rc, out = sh(["moon", "build", "--target", "js", "--release"], PROBE)
    if rc != 0:
        return False, "moon build rc=%d %s" % (rc, out.strip().splitlines()[-3:])
    rc, out = sh([PY, "tools/sync_api.py", "--apply"], ROOT)
    if rc != 0:
        return False, "sync_api --apply rc=%d %s" % (rc, out.strip()[-200:])
    return True, ""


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
                d["lines"].append(s[:260])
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
    io.open(os.path.join(ROOT, ".csiv", "mut_mam_result.json"), "w",
            encoding="utf-8", newline="\n").write(json.dumps(out, ensure_ascii=False, indent=1))
    return summary


def resume():
    p = os.path.join(ROOT, ".csiv", "mut_mam_result.json")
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
        ok, why = rebuild()
        assert ok, "基准重建失败：" + why
        base = run_paint()
        print("BASE rc=%d %s | %s" % (base["rc"], {k: base[k] for k in KEYS}, (base["total"] or "")[:70]))
        assert base["rc"] == 0 and all(base[k] == "PASS" for k in KEYS), "基准不是绿，先修基线"

        for cid, label, old, new, want in CASES:
            if cid in have:
                results.append(have[cid])
                print("%-6s %-9s （复用）%s" % (cid, "OK", label))
                continue
            assert ORIG.count(old) == 1, (cid, "锚点命中 %d 次" % ORIG.count(old))
            io.open(MBT, "w", encoding="utf-8", newline="").write(ORIG.replace(old, new, 1))
            try:
                ok, why = rebuild()
                if not ok:
                    got = {"rc": -1, "total": "BUILD-ERR " + why, "lines": [why[:200]]}
                    for k in KEYS:
                        got[k] = None
                    results.append({"id": cid, "label": label, "want": want,
                                    "verdict": "BUILD-ERR", "observed": got,
                                    "rc": -1, "total": got["total"], "lines": got["lines"]})
                    dump(results)
                    print("%-6s BUILD-ERR %s" % (cid, why[:120]))
                    continue
                got = run_paint()
            finally:
                io.open(MBT, "w", encoding="utf-8", newline="").write(ORIG)
                ok2, why2 = rebuild()
                if not ok2:
                    print("!! 还原后重建失败：%s" % why2)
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
                for ln in got["lines"]:
                    if ln.startswith("[FAIL]") or ln.startswith("[SKIP]"):
                        print("       " + ln[:240])

        back = run_paint()
        print("RESTORED rc=%d %s | %s"
              % (back["rc"], {k: back[k] for k in KEYS}, (back["total"] or "")[:70]))
        rc, out = sh([PY, "tools/sync_api.py", "--check"], ROOT)
        print("SYNC rc=%d %s" % (rc, out.strip().splitlines()[-1] if out.strip() else ""))
    finally:
        io.open(MBT, "w", encoding="utf-8", newline="").write(ORIG)

    summary = dump(results)
    print("SUMMARY " + json.dumps(summary, ensure_ascii=False))
    sys.exit(0 if summary["mismatch"] == 0 else 1)


main()
