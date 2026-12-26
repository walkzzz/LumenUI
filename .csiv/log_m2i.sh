#!/usr/bin/env bash
# M2-I 台账：登 D30（判据子串陷阱，MUT-3 存活），关闭「selected:true 没有分组校验」
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1

echo "=== D30 登账 ==="
CSIV_FOUND_AT=pre-release python scripts/记录问题.py "$ROOT" major VERIFY \
  "门禁 17a 与用例 S20 判「诊断有没有点名某个 id」时用单字母 id 做子串断言，而父 id tabs 本身就含字母 a，msg.includes('a') 恒真：变异 MUT-3 把占位者 id 从 msg 里删掉后两条判据仍然全绿，MUT 存活" \
  "tools/check_api.mjs" \
  "$ROOT/.csiv/mut_m2i.py"
echo "rc=$?"

echo "=== 关闭「selected:true 没有分组校验」 ==="
python scripts/关闭问题.py "$ROOT" --match "selected:true 没有分组校验" \
  --resolution "check_file 加 sel_groups 跨行约束：同父第二个 selected:true 整行拒（rejected+1 + diag E-SELGROUP，msg 点名父 id 与占位者 id），顶层不参与、selected:false 不占组；用例 S20/S21/S22 与 A19/A20 钉住，门禁第 17 段 17a-17c 钉住，变异检验 .csiv/mut_m2i.py 三处全被抓；契约升 1.11.0（rejected 语义含语义冲突）；视觉证据 selgroup_accept.png" \
  --strict
echo "rc=$?"
