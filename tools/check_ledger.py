"""台账字段自检（M2-H 新增，钉住 D29）。

为什么需要这个门禁：`事后复盘.py` 重建 `.csiv/issues.json` 时只搬 id/summary/severity/
stage/status/target/resolution/detail，**丢掉 `found_at` / `found_phase` / `closed_at`**。
而 `度量.py` 的 `--derive-e` 读的是 issues.json，于是：
  - 逃逸率 e 永远 `tagged=0`，被判「没有一条带发现阶段」——即使 jsonl 里 44 条都写着；
  - MTTR τ 永远不可测。
这不是「数据缺失」，是工具把数据丢了。真相源是 `issues.jsonl`，json 只是派生视图，
所以判据只有一条：**派生视图不许比真相源少字段**。

用法：python tools/check_ledger.py [--strict-exit]
退出码：0 = 一致；3 = 派生视图丢字段（红的，去跑 tools/repair_ledger.py）
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSIV = ROOT / ".csiv"
JSONL = CSIV / "issues.jsonl"
JSON = CSIV / "issues.json"

# 这四个字段一旦在派生视图里消失，对应的度量就结构性不可测：
# found_at → τ 的起点；found_phase → e 的分子分母；closed_at → τ 的终点；resolution → 定律 7 的沉淀证据
WATCHED = ("found_at", "found_phase", "closed_at", "resolution")


def load_jsonl():
    if not JSONL.exists():
        return []
    return [json.loads(x) for x in JSONL.read_text(encoding="utf-8").splitlines() if x.strip()]


def load_json():
    if not JSON.exists():
        return []
    doc = json.loads(JSON.read_text(encoding="utf-8"))
    return doc.get("issues", doc if isinstance(doc, list) else [])


def main():
    jl = load_jsonl()
    js = load_json()
    if not jl:
        print("SKIP 没有 .csiv/issues.jsonl，台账尚未开始")
        return 0
    if not js:
        print("SKIP 没有 .csiv/issues.json（还没跑过 事后复盘.py）")
        return 0

    bad = 0
    print(f"jsonl {len(jl)} 条 / json {len(js)} 条")
    # 两种红要分开说，修法完全不同：条数不等 = 派生视图没刷新（跑复盘）；
    # 条数相等而字段少 = 复盘把字段抹了（跑回填）。混成一句会让人修错地方。
    if len(js) != len(jl):
        bad += 1
        print(f"FAIL 条数不一致：jsonl {len(jl)} / json {len(js)}"
              f"——派生视图未刷新，先跑 scripts/事后复盘.py 再跑 tools/repair_ledger.py")
    for f in WATCHED:
        a = sum(1 for r in jl if r.get(f))
        b = sum(1 for r in js if r.get(f))
        if b < a:
            bad += 1
            why = "派生视图丢了" if len(js) == len(jl) else "派生视图未刷新，相差"
            print(f"FAIL {f}: jsonl 有 {a} 条，json 只剩 {b} 条——{why} {a - b} 条证据")
        else:
            print(f"PASS {f}: json {b} / jsonl {a}")

    # e 的可判覆盖率：低于 80% 时度量只能给 ePartial，这一项要提前说清
    tagged = sum(1 for r in jl if r.get("found_phase"))
    cov = tagged / len(jl) if jl else 0.0
    print(f"INFO 发现阶段可判覆盖率 {tagged}/{len(jl)} = {cov:.1%}（<80% 时 e 只能作参考值）")

    if bad:
        print(f"RESULT FAIL errors={bad}（跑 python tools/repair_ledger.py 从 jsonl 回填）")
        return 3
    print("RESULT OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
