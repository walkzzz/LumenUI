# -*- coding: utf-8 -*-
"""M2-AF 变异检验：打 `tools/check_phase.py`（T1–T5）与 `tools/fix_phase.py`（单向 / 证据）。

做法：先用**真台账**造四份坏样本（每份只触发一条 T），再逐条把判据改坏，看坏样本还能不能红。
判据改坏后仍 PASS（rc=0）= 变异存活 = 判据其实没在测东西。

样本（均落在 .csiv/_maf/，_ 前缀已 gitignore）：
  A  一条 post-release + 与之相符的 e        → 只该 T1 红
  B  一条 found_phase="pre"（别名）           → 只该 T2 红
  C  台账 e=0 但 metrics 写 0.05             → 只该 T3 红
  D  19 条未标，其中 1 条在起点之后            → 只该 T5 红
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
CK = ROOT / "tools" / "check_phase.py"
FX = ROOT / "tools" / "fix_phase.py"
LEDGER = ROOT / ".csiv" / "issues.jsonl"
METRICS = ROOT / ".csiv" / "metrics.json"
TMP = ROOT / ".csiv" / "_maf"
QW = "M2-AF 变异：样本驱动"
EV = "M2-U 收官后在 API 1.23.0 上重跑全量审计"


def rows():
    out = []
    for line in open(LEDGER, encoding="utf-8"):
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def dump(rs, path):
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rs) + "\n",
                    encoding="utf-8", newline="")


def metrics_with(e, path):
    doc = json.loads(METRICS.read_text(encoding="utf-8"))
    entry = dict((doc.get("history") or [{}])[-1])
    entry["values"] = dict(entry.get("values") or {})
    entry["values"]["e"] = e
    path.write_text(json.dumps({"history": [entry]}, ensure_ascii=False), encoding="utf-8", newline="")


def build_samples():
    TMP.mkdir(parents=True, exist_ok=True)
    base = rows()

    a = [dict(r) for r in base]
    for r in a:
        if "named_ink 删掉 primary 映射" in str(r.get("summary") or ""):
            r["found_phase"] = "post-release"
            r.pop("phase_fix", None)
    dump(a, TMP / "A.jsonl")
    metrics_with(0.0093, TMP / "A_metrics.json")

    b = [dict(r) for r in base]
    # 改一条**已标**的条目，避免连带改动 T5 的未标条数
    victim_b = next(i for i, r in enumerate(b) if str(r.get("found_phase") or "") == "pre-release")
    b[victim_b]["found_phase"] = "pre"
    dump(b, TMP / "B.jsonl")
    metrics_with(0.0, TMP / "B_metrics.json")

    dump(base, TMP / "C.jsonl")
    metrics_with(0.05, TMP / "C_metrics.json")

    d = [dict(r) for r in base]
    un = [i for i, r in enumerate(d) if not str(r.get("found_phase") or "").strip()]
    # 最后一条未标的补上（总数仍 19），再挑一条已标的清空并挪到起点之后
    d[un[-1]]["found_phase"] = "pre-release"
    victim = next(i for i, r in enumerate(d) if i not in un and i != un[-1])
    d[victim]["found_phase"] = ""
    d[victim]["at"] = "2026-12-27T05:00:00Z"
    dump(d, TMP / "D.jsonl")
    metrics_with(0.0, TMP / "D_metrics.json")

    # R：模拟「该条本来就是 pre-release」，用来测反向（pre→post）是否被拒。
    # 若用 A 测反向，会被 cur != a.src 这道守卫先挡住，测不到 ALLOWED 这一道。
    r = [dict(x) for x in base]
    for x in r:
        if "named_ink 删掉 primary 映射" in str(x.get("summary") or ""):
            x["found_phase"] = "pre-release"
            x.pop("phase_fix", None)
    dump(r, TMP / "R.jsonl")

    return {"A": (TMP / "A.jsonl", TMP / "A_metrics.json"),
            "B": (TMP / "B.jsonl", TMP / "B_metrics.json"),
            "C": (TMP / "C.jsonl", TMP / "C_metrics.json"),
            "D": (TMP / "D.jsonl", TMP / "D_metrics.json"),
            "R": (TMP / "R.jsonl", TMP / "A_metrics.json")}


def run_ck(issues, metrics):
    env = dict(os.environ, LUMEN_ISSUES=str(issues), LUMEN_METRICS=str(metrics))
    p = subprocess.run([PY, str(CK)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    return p.returncode, (p.stdout or "")


def run_fx(issues, frm, to, evidence):
    copy = TMP / "fix_copy.jsonl"
    shutil.copyfile(issues, copy)
    env = dict(os.environ, LUMEN_ISSUES=str(copy))
    p = subprocess.run([PY, str(FX), "--match", "named_ink 删掉 primary 映射",
                        "--from", frm, "--to", to, "--why", QW, "--evidence", evidence],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return p.returncode, (p.stdout or "")


# (id, 文件, 原串, 替换, 判定函数, 说明)
def judge_ck(sample, expect_rc_good):
    def f():
        s = SAMPLES[sample]
        rc_before, _ = run_ck(*s)
        return rc_before, "样本%s 正确实现 rc=%d（应 3）" % (sample, rc_before)
    return f


MUTS = [
    ("MAF-1", CK, "    t1 = not posts", "    t1 = True",
     lambda: (run_ck(*SAMPLES["A"])[0], "样本A（含 post-release）"),
     "T1 恒真：post-release 躺着也能绿"),
    ("MAF-2", CK, "    t2 = not illegal", "    t2 = True",
     lambda: (run_ck(*SAMPLES["B"])[0], "样本B（found_phase=pre）"),
     "T2 恒真：别名混进台账也能绿"),
    ("MAF-3", CK, "abs(float(e_obs) - float(e_calc)) < 1e-4", "abs(float(e_obs) - float(e_calc)) < 1.0",
     lambda: (run_ck(*SAMPLES["C"])[0], "样本C（metrics e=0.05 vs 台账 0）"),
     "T3 容差放到 1.0：两套口径随便差"),
    ("MAF-4", CK, "    t5 = (len(unphased) == UNPHASED_QUOTA) and (not new) and (len(old) == len(unphased))",
     "    t5 = (len(unphased) == UNPHASED_QUOTA)",
     lambda: (run_ck(*SAMPLES["D"])[0], "样本D（19 条但 1 条在起点后）"),
     "T5 只数条数：新缺口冒充老缺口"),
    ("MAF-5", FX, "    if (a.src, a.dst) != ALLOWED:", "    if (a.src, a.dst) not in (ALLOWED, ALLOWED[::-1]):",
     lambda: (run_fx(TMP / "R.jsonl", "pre-release", "post-release", EV)[0], "反向 pre→post（该条本就是 pre）"),
     "fix 允许反向：把开发期缺陷改写成线上事故"),
    ("MAF-6", FX, '    if a.evidence not in str(r.get("detail") or ""):',
     '    if False and a.evidence not in str(r.get("detail") or ""):',
     lambda: (run_fx(TMP / "A.jsonl", "post-release", "pre-release", "这句话在 detail 里根本不存在啊")[0],
              "证据串不在 detail"),
     "fix 不核证据：留痕变成自说自话"),
]

SAMPLES = {}


def main(only=None):
    global SAMPLES
    SAMPLES = build_samples()

    # 前置：正确实现下每条变异的目标样本都必须红（rc=3），否则变异无意义
    pre = {}
    for sid, path, old, new, judge, _ in MUTS:
        if only and sid not in only:
            continue
        rc, ctx = judge()
        pre[sid] = rc
        if rc != 3:
            print(f"== {sid} 前置不成立：{ctx} rc={rc}（应 3，正确实现本该拦住）")
            return 3

    results = []
    for sid, path, old, new, judge, desc in MUTS:
        if only and sid not in only:
            continue
        src = path.read_text(encoding="utf-8")
        if old not in src:
            results.append({"id": sid, "verdict": "BAD-MUT", "desc": desc})
            print(f"[BAD-MUT] {sid} {desc}：原串没找到")
            continue
        bak = path.with_suffix(path.suffix + ".mafbak")
        shutil.copyfile(path, bak)
        try:
            path.write_text(src.replace(old, new, 1), encoding="utf-8", newline="")
            rc, ctx = judge()
            # 语义：变异后坏样本被放过（rc=0）说明这条判据确实在起作用 → CAUGHT；
            #       仍然红（rc=3）说明改坏这一处无关紧要（或有别的判据替它兜住）→ SURVIVED。
            verdict = "CAUGHT" if rc == 0 else ("SURVIVED" if rc == 3 else "OTHER")
            if rc not in (0, 3):
                ctx += f" rc={rc}"
        finally:
            shutil.copyfile(bak, path)
            bak.unlink()
        results.append({"id": sid, "verdict": verdict, "desc": desc, "ctx": ctx})
        print(f"[{verdict}] {sid} {desc}｜{ctx}")

    caught = sum(1 for r in results if r["verdict"] == "CAUGHT")
    other = sum(1 for r in results if r["verdict"] not in ("CAUGHT", "SURVIVED"))
    print(f"== {caught}/{len(results)} CAUGHT" + (f"，{other} 异常" if other else "") + " ==")
    (ROOT / ".csiv" / "mut_maf_result.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8", newline="")
    return 0 if caught == len(results) else 3


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:]) or None))
