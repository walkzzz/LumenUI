#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
export CSIV_FOUND_AT=pre-release

python scripts/记录问题.py "$P" major VERIFY \
  'variant: Ghost 声明了但 Box 没有 tone/variant 字段，三个标签画成同一种实心蓝（.csiv/d26_variant.md）' project \
  "$P/.csiv/d26_variant.md"

python scripts/记录问题.py "$P" minor VERIFY \
  'selected:true 没有分组校验：两个同父兄弟都写就两个都亮（实测 state=selected=a,b），M2-A 的 select 动作却互斥' project \
  "$P/.csiv/m2g_2.md"

echo "--- tail 3 ---"
tail -n 3 "$P/.csiv/issues.jsonl" | cut -c1-100
echo "--- count ---"
grep -c '"severity"' "$P/.csiv/issues.jsonl"
