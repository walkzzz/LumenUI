#!/usr/bin/env bash
# M2-I 补登 D31：度量.py 的 τ 只认 at，写侧写 found_at；诊断文案还把缺项方向说反
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1

CSIV_FOUND_AT=pre-release python scripts/记录问题.py "$ROOT" major METRICS \
  "τ 结构性不可测不是缺数据而是字段名断层：度量.py 的 derive_mttr 只解析 at，记录问题.py 写的是 found_at（54 条全是时间戳），且其 note 写成「台账缺 closed_at」而实际 closed_at 有 49 条、缺的是记录时刻——方向说反" \
  "tools/mttr.py" \
  "$ROOT/.csiv/exp_ledger_time.py"
echo "rc=$?"
