#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
export CSIV_FOUND_AT=pre-release

python scripts/记录问题.py "$P" major EXPLORE \
  'M2-F 前 5 轮实验语料自带三处错（漏 parent_id / 子挂叶子 / 用旧态坐标），连出两个假缺陷' project \
  "$P/.csiv/m2f_1.md"

python scripts/记录问题.py "$P" minor VERIFY \
  'apply_action 收的是过滤后的可见树，show 在可见树上问不出「目标是否存在」「谁挡着它」' project \
  "$P/.csiv/m2f_2.md"

python scripts/记录问题.py "$P" minor VERIFY \
  'A13 首版又用无状态 center_of 取坐标（同一坑第二次），红在 handled 而非语义' project \
  "$P/.csiv/m2f_3.md"

echo "--- tail 4 ---"
tail -n 4 "$P/.csiv/issues.jsonl" | cut -c1-100
echo "--- count ---"
grep -c '"severity"' "$P/.csiv/issues.jsonl"
