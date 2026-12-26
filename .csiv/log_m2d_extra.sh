#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
export CSIV_FOUND_AT=pre-release

python scripts/记录问题.py "$P" minor VERIFY \
  'A10 数盒用 count_of 数 "id": 把回包头部的 hit id 也算进去（10!=9）' project \
  '回包同时含 hit 与 boxes；任何「数 id」断言都必须先切出 boxes 段。已改用 boxes_part(r) 只数盒表，A10 绿（cmd/api 41/41）。'

echo '--- 台账尾部 5 条 ---'
tail -n 5 "$P/.csiv/issues.jsonl"
