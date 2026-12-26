"""查台账里时间字段的真相：τ 到底缺哪一个，缺的能不能补（不许编造）。"""
import json
import io
from collections import Counter

rows = [json.loads(l) for l in io.open(r"D:\forMoonbit365\LumenUI\.csiv\issues.jsonl", encoding="utf-8") if l.strip()]
print("条数", len(rows))
keys = Counter()
for r in rows:
    for k in r:
        keys[k] += 1
print("\n字段出现次数：")
for k, v in sorted(keys.items(), key=lambda x: -x[1]):
    print(f"  {k:22s} {v}")

def nonempty(k):
    return sum(1 for r in rows if r.get(k) not in (None, "", [], {}))

print("\n非空计数：")
for k in ("at", "closed_at", "found_at", "found_phase", "resolution", "status", "severity", "stage", "ts", "time", "created_at"):
    print(f"  {k:14s} {nonempty(k)}")

print("\n前 3 条原样：")
for r in rows[:3]:
    print(" ", json.dumps(r, ensure_ascii=False)[:400])
