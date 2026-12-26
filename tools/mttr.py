"""τ（MTTR）项目侧计算：`found_at -> closed_at`。

为什么需要它：技能自带的 `度量.py --derive-tau` 只认 `at` 字段，而 `记录问题.py`
写的是 `found_at`（54 条全是时间戳）——读侧与写侧字段名不一致，τ 结构性不可测，
且它的诊断文案还把缺项方向说反（说「缺 closed_at」，实际 closed_at 有 49 条、缺的是 at）。
共享技能目录不动（多会话共用），所以在项目侧把这条口径钉死：

    τ = mean(closed_at - found_at)  仅取 severity <= major（即 major/critical/blocker）
    只收「两边都是时间戳且 closed_at >= found_at」的条目，其余各自报数、不进样本。

用法：
    python tools/mttr.py            # 人读
    python tools/mttr.py --json     # 机器读（给 度量.py 的 obs 用）
"""
import json
import io
import sys
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / ".csiv" / "issues.jsonl"
SEV = ("blocker", "critical", "major", "minor", "trivial")
FLOOR = SEV.index("major")  # 只算 major 及以上（默认口径，与技能一致）


def parse(s):
    if not s:
        return None
    try:
        return dt.datetime.strptime(str(s).replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
    except (TypeError, ValueError):
        return None


def main():
    rows = [json.loads(l) for l in io.open(LEDGER, encoding="utf-8") if l.strip()]
    pairs, no_found, no_closed, deep, skew = [], 0, 0, 0, 0
    for r in rows:
        sev = str(r.get("severity") or "").lower()
        if sev in SEV and SEV.index(sev) > FLOOR:
            deep += 1
            continue
        a, b = parse(r.get("found_at")), parse(r.get("closed_at"))
        if a is None:
            no_found += 1
        elif b is None:
            no_closed += 1          # 未关闭，正常
        elif b < a:
            skew += 1               # 关得比记的还早：时间戳不可信，不进样本
        else:
            pairs.append((b - a).total_seconds() / 3600.0)

    out = {
        "tau": round(sum(pairs) / len(pairs), 4) if pairs else None,
        "samples": len(pairs),
        "skippedBelowMajor": deep,
        "skippedNoFoundAt": no_found,
        "skippedStillOpen": no_closed,
        "skippedSkew": skew,
        "total": len(rows),
        "unit": "hours",
        "note": (
            "口径 found_at -> closed_at（技能的 --derive-tau 只认 at，写侧写的是 found_at，"
            "字段名不一致导致结构性不可测）；只取 major 及以上、两边都是时间戳且顺序合法"
        ),
    }
    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False))
        return 0
    print(f"τ = {out['tau']} 小时（样本 {out['samples']} 条）")
    print(f"  跳过：低于 major {deep} / 缺 found_at {no_found} / 仍开着 {no_closed} / 时间倒挂 {skew}")
    print(f"  台账共 {len(rows)} 条")
    return 0


sys.exit(main())
