# -*- coding: utf-8 -*-
"""台账 `found_phase` 的**受限纠错**工具（M2-AF，收口 D76）。

为什么不能直接手改 jsonl：
  纠错与「伪造历史」在字节层面长得一模一样。区别只有两点——**方向受限**与**留痕**。
  所以这个脚本只做一件事：把 `post-release` 改成 `pre-release`（单向），
  并且要求调用者给出能核对的证据串，写回时把原值、理由、证据、时刻一起记进 `phase_fix`。

三条硬约束：
  1. 只允许 post-release → pre-release。反向（pre → post）直接拒：
     那是把开发期缺陷改写成线上事故，会让 `e` 虚高、`H` 虚低，看起来「更严格」，实则造假。
  2. `--evidence` 必须是该条 `detail` 里的子串（≥8 字）。写不出证据就无法证明这是错标。
  3. 不改 `at`、不改 `found_at`：那样会连带重置发现时间线。

用法：
  python tools/fix_phase.py --match "用删功能补覆盖率" --why "…" --evidence "…" [--dry-run]
"""
import argparse
import io
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 可测性注入：变异检验要在副本上验证「反向被拒」，不能碰真台账。
JSONL = Path(os.environ.get("LUMEN_ISSUES") or (ROOT / ".csiv" / "issues.jsonl"))

ALLOWED = ("post-release", "pre-release")
MIN_EVIDENCE = 8


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", required=True, help="summary 子串，必须唯一命中")
    ap.add_argument("--from", dest="src", default="post-release")
    ap.add_argument("--to", dest="dst", default="pre-release")
    ap.add_argument("--why", required=True)
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if (a.src, a.dst) != ALLOWED:
        print(json.dumps({"status": "refused", "reason":
                          "只允许 post-release → pre-release（反向等于把开发期缺陷改写成线上事故）"},
                         ensure_ascii=False))
        return 3

    text = io.open(JSONL, encoding="utf-8", newline="").read()
    lines = text.split("\n")
    hits = []
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        r = json.loads(line)
        if a.match in str(r.get("summary") or ""):
            hits.append((i, r))
    if len(hits) != 1:
        print(json.dumps({"status": "refused", "reason":
                          "--match 命中 %d 条（必须唯一）" % len(hits)}, ensure_ascii=False))
        return 3

    i, r = hits[0]
    cur = str(r.get("found_phase") or "")
    if cur != a.src:
        print(json.dumps({"status": "refused", "reason":
                          "该条 found_phase=%r，不是 %r（不做事就不改）" % (cur, a.src)},
                         ensure_ascii=False))
        return 3
    if len(a.evidence.strip()) < MIN_EVIDENCE:
        print(json.dumps({"status": "refused", "reason": "证据串短于 %d 字" % MIN_EVIDENCE},
                         ensure_ascii=False))
        return 3
    if a.evidence not in str(r.get("detail") or ""):
        print(json.dumps({"status": "refused", "reason":
                          "证据串在该条 detail 里找不到——写不出可核对的证据，就不是错标而是偏好"},
                         ensure_ascii=False))
        return 3

    r["found_phase"] = a.dst
    r["phase_fix"] = {"from": a.src, "to": a.dst, "why": a.why,
                      "evidence": a.evidence, "at": now()}
    new_line = json.dumps(r, ensure_ascii=False)
    lines[i] = new_line

    out = {"status": "dry-run" if a.dry_run else "fixed",
           "index": i, "summary": str(r.get("summary"))[:48],
           "from": a.src, "to": a.dst, "phase_fix": r["phase_fix"]}
    if not a.dry_run:
        io.open(JSONL, "w", encoding="utf-8", newline="").write("\n".join(lines))
        out["wrote"] = str(JSONL)
        out["next"] = "python tools/repair_ledger.py .csiv --rebuild && python tools/check_ledger.py"
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
