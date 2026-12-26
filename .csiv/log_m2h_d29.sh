#!/usr/bin/env bash
# D29：事后复盘.py 重建 issues.json 时丢掉 found_at/found_phase/closed_at，导致 e 与 τ 结构性不可测
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1

echo "=== D29 登账 ==="
CSIV_FOUND_AT=pre-release python scripts/记录问题.py "$ROOT" major VERIFY \
  "事后复盘.py 重建 issues.json 只搬 id/summary/severity/stage/status/target/resolution/detail，丢掉 found_at/found_phase/closed_at：jsonl 里 44 条有 found_phase、47 条有 closed_at，json 里全是 0，于是 e 永远 tagged=0（被判成没有一条带发现阶段）而 τ 永远不可测" \
  "scripts/事后复盘.py" \
  "$ROOT/tools/check_ledger.py"
echo "rc=$?"

echo "=== D29 关闭 ==="
python scripts/关闭问题.py "$ROOT" --match "重建 issues.json 只搬" \
  --resolution "在项目侧加门禁 tools/check_ledger.py（规则：派生视图不许比真相源少字段，found_at/found_phase/closed_at/resolution 四项逐项比条数，少一条即 RESULT FAIL 退 3）+ 回填工具 tools/repair_ledger.py（只补缺不改值、只从 jsonl 搬、按 summary 全等匹配，52/52 命中无重复，匹配不上整体拒绝写盘）；回填后 check_ledger RESULT OK，度量 e 从 tagged=0 变成 44/52=84.6% 可判、e=0.0、H 首次非空 0.3853" \
  --strict
echo "rc=$?"
