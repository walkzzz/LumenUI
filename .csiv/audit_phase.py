# -*- coding: utf-8 -*-
"""M2-AF 起点审计：台账里 found_phase / found_at 的分布，以及 e 的分母到底由谁构成。

只读，不改任何东西。
"""
import io
import json
import re

P = r"D:\forMoonbit365\LumenUI\.csiv\issues.jsonl"
rows = [json.loads(l) for l in io.open(P, encoding="utf-8") if l.strip()]

print("总条数", len(rows))

# 1. found_phase 分布
from collections import Counter
ph = Counter(str(r.get("found_phase")) for r in rows)
print("\n[found_phase 分布]")
for k, v in ph.most_common():
    print("  %-16s %d" % (k, v))

# 2. found_at 是时间戳还是阶段标签
TS = re.compile(r"^\d{4}-\d{2}-\d{2}")
buckets = {"time": [], "phase": [], "other": [], "none": []}
for i, r in enumerate(rows):
    fa = r.get("found_at")
    if not fa:
        buckets["none"].append(i)
    elif TS.match(str(fa)):
        buckets["time"].append(i)
    elif str(fa) in ("pre-release", "post-release"):
        buckets["phase"].append(i)
    else:
        buckets["other"].append(i)
print("\n[found_at 形态]")
for k, v in buckets.items():
    print("  %-8s %d" % (k, len(v)))

# 3. post-release 到底是哪几条
print("\n[post-release 条目]")
for i, r in enumerate(rows):
    if str(r.get("found_phase")) == "post-release":
        print("  #%d %s | %s | stage=%s | found_at=%s"
              % (i, r.get("severity"), str(r.get("summary"))[:60],
                 r.get("stage"), r.get("found_at")))

# 4. 缺 found_phase 的条目
print("\n[缺 found_phase]")
for i, r in enumerate(rows):
    if r.get("found_phase") in (None, ""):
        print("  #%d %s | %s | stage=%s | found_at=%s"
              % (i, r.get("severity"), str(r.get("summary"))[:56],
                 r.get("stage"), r.get("found_at")))

# 5. found_at 是时间戳但没有 found_phase（misplaced）
print("\n[found_at 是时间戳但无 found_phase —— misplaced]")
n = 0
for i, r in enumerate(rows):
    fa = r.get("found_at")
    if fa and TS.match(str(fa)) and r.get("found_phase") in (None, ""):
        n += 1
        print("  #%d %s | %s" % (i, r.get("severity"), str(r.get("summary"))[:60]))
print("  共", n)

# 6. 现状 e 的算法复现
tagged = [r for r in rows if r.get("found_phase") in ("pre-release", "post-release")]
post = [r for r in tagged if r.get("found_phase") == "post-release"]
print("\n[e 复现] 可判 %d / 总 %d = %.4f；post %d；e = %d/%d = %.4f"
      % (len(tagged), len(rows), len(tagged) / len(rows), len(post),
         len(post), len(tagged), len(post) / len(tagged) if tagged else 0))
