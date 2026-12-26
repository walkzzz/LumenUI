# 实验：issues.jsonl（真相源）与 issues.json（复盘派生视图）的字段差多少、能不能按 (at, summary) 对上
import json
from pathlib import Path

ROOT = Path(r"D:\forMoonbit365\LumenUI\.csiv")
jl = [json.loads(l) for l in (ROOT / "issues.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
js = json.loads((ROOT / "issues.json").read_text(encoding="utf-8"))["issues"]

print("jsonl", len(jl), "json", len(js))

FIELDS = ("found_at", "found_phase", "closed_at", "resolution", "fix_hint", "detail", "target", "stage", "severity", "status")
for f in FIELDS:
    a = sum(1 for r in jl if r.get(f))
    b = sum(1 for r in js if r.get(f))
    print(f"{f:12s} jsonl={a:3d}  json={b:3d}")

# 匹配键：at + summary 前 40 字
def key(r):
    return (r.get("at"), (r.get("summary") or "")[:40])

jlk = {}
for r in jl:
    jlk.setdefault(key(r), []).append(r)

hit = miss = dup = 0
for r in js:
    c = jlk.get(key(r))
    if not c:
        miss += 1
    elif len(c) > 1:
        dup += 1
    else:
        hit += 1
print(f"按 (at,summary40) 匹配：命中 {hit}，重复 {dup}，未命中 {miss}")

# 未命中的长什么样
for r in js:
    if key(r) not in jlk:
        print("MISS", r.get("at"), (r.get("summary") or "")[:50])
        break
