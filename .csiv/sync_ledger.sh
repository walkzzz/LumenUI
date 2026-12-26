#!/usr/bin/env bash
# 台账三连：复盘（重建派生视图）→ 从 jsonl 回填被丢的字段 → 自检。
# 为什么不能只跑其中一个：复盘一定会把 found_at/found_phase/closed_at 抹掉（D29），
# 回填不做就没法算 e 与 τ；而回填完不自检，下次抹掉又只能等度量报 tagged=0 才发现。
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1

echo "=== 1/3 复盘 ==="
python scripts/事后复盘.py "$ROOT" --skill "$SK" --task-id "${1:-M2H}" --level "${2:-M}"
echo "rc=$?"

echo "=== 2/3 回填 ==="
cd "$ROOT" || exit 1
python tools/repair_ledger.py --rebuild
echo "rc=$?"

echo "=== 3/3 自检 ==="
python tools/check_ledger.py
echo "rc=$?"
