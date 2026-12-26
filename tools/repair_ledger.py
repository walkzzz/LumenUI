"""从 issues.jsonl（真相源）回填 issues.json（复盘派生视图）丢掉的字段。

铁律（照 CSIV 台账纪律）：
1. **只补缺、不改已有值**——json 里已有非空值一律不覆盖，避免拿旧记录盖掉新处置；
2. **只从 jsonl 搬，不推断**——不填当前时间、不按 stage 推 found_phase、不批量填同一时间；
3. **匹配不上就不写**——按 summary 全等匹配（实测 52/52 命中、无重复）；有一条对不上就整体拒绝并报数，
   绝不按顺序猜（顺序一变就张冠李戴，等于给 RCA 造一条假时间线）。

用法：python tools/repair_ledger.py [--dry-run] [--rebuild]

`--rebuild`：jsonl 里新增了条目时用。json 是按行数对账的派生视图，只补缺会让
「jsonl 58 条 / json 55 条」一直红下去（2026-12-26 M2-J 就撞上了）。重建规则同铁律：
以 jsonl 为骨架（顺序、条数、status 全听它），json 只提供 jsonl 里缺的字段。
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSIV = ROOT / ".csiv"
JSONL = CSIV / "issues.jsonl"
JSON = CSIV / "issues.json"

CARRY = ("found_at", "found_phase", "closed_at", "resolution", "fix_hint", "detail")


def rebuild(jl, js, doc, dry):
    idx = {}
    for r in js:
        idx.setdefault((r.get("summary") or "").strip(), []).append(r)
    rows = []
    added = 0
    for r in jl:
        row = dict(r)
        cand = idx.get((row.get("summary") or "").strip())
        if cand and len(cand) == 1:
            for f in CARRY:
                if not row.get(f) and cand[0].get(f):
                    row[f] = cand[0][f]
        elif cand is None:
            added += 1
        rows.append(row)
    print(f"按 jsonl 重建：jsonl {len(jl)} 条、json 原 {len(js)} 条、jsonl 独有 {added} 条")
    if dry:
        print("dry-run：未写盘")
        return 0
    if isinstance(doc, dict) and "issues" in doc:
        doc["issues"] = rows
        out = doc
    else:
        out = rows
    JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已写回 {JSON}")
    return 0


def main():
    dry = "--dry-run" in sys.argv
    jl = [json.loads(x) for x in JSONL.read_text(encoding="utf-8").splitlines() if x.strip()]
    doc = json.loads(JSON.read_text(encoding="utf-8"))
    js = doc["issues"] if isinstance(doc, dict) and "issues" in doc else doc

    if "--rebuild" in sys.argv:
        return rebuild(jl, js, doc, dry)

    idx = {}
    for r in jl:
        k = (r.get("summary") or "").strip()
        idx.setdefault(k, []).append(r)

    filled = {}
    unmatch = []
    for r in js:
        k = (r.get("summary") or "").strip()
        cand = idx.get(k)
        if not cand or len(cand) != 1:
            unmatch.append(k[:60])
            continue
        src = cand[0]
        for f in CARRY:
            if src.get(f) and not r.get(f):
                r[f] = src[f]
                filled[f] = filled.get(f, 0) + 1

    print("回填统计：", filled or "无需回填")
    if unmatch:
        print(f"REFUSE 有 {len(unmatch)} 条在 jsonl 里匹配不到唯一来源，整体拒绝写盘：")
        for u in unmatch[:5]:
            print("   ", u)
        return 2

    if dry:
        print("dry-run：未写盘")
        return 0
    JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已写回 {JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
