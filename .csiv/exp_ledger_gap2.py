# 第二轮实验：json 的 at 被复盘统一改写成复盘时刻（52 条同值），改按 summary 匹配
import json
from pathlib import Path

ROOT = Path(r"D:\forMoonbit365\LumenUI\.csiv")
jl = [json.loads(l) for l in (ROOT / "issues.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
js = json.loads((ROOT / "issues.json").read_text(encoding="utf-8"))["issues"]

print("json 的 at 去重后条数:", len({r.get("at") for r in js}), "| jsonl:", len({r.get("at") for r in jl}))
print("jsonl 里有「项目未纳入 git」吗:", any("未纳入 git" in (r.get("summary") or "") for r in jl))


def key(r):
    return (r.get("summary") or "").strip()


jlk = {}
for r in jl:
    jlk.setdefault(key(r), []).append(r)

hit = dup = miss = 0
missed = []
for r in js:
    c = jlk.get(key(r))
    if not c:
        miss += 1
        missed.append(r)
    elif len(c) > 1:
        dup += 1
    else:
        hit += 1
print(f"按 summary 全等匹配：命中 {hit}，重复 {dup}，未命中 {miss}")
for r in missed[:3]:
    print("MISS:", repr(key(r))[:70])
