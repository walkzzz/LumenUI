#!/bin/bash
set -u
cd /d/forMoonbit365/LumenUI
git add -A >/dev/null 2>&1
# 只取「人写的」变更：生成物（screens.js / layout_*.json / 9.9MB 产物副本 / png）不计入 d，
# 否则一行 MoonBit 的改动会被几万行生成物淹没，d 变成噪声。
git diff --cached -U0 -- '*.mbt' '*.mjs' '*.py' '*.html' '*.md' 'assets/render/*.js' \
  ':!assets/render/screens.js' ':!assets/render/lumen_api.js' ':!assets/render/moon_live.js' \
  > /tmp/changes_m1a.diff
wc -l /tmp/changes_m1a.diff
sed -i 's|filename="\([^"]*\.mbt\)"|filename="probe/lumen-moon/\1"|g' .csiv/coverage.xml
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" /d/forMoonbit365/LumenUI \
  --input /d/forMoonbit365/LumenUI/.csiv/obs_m1a.json \
  --risk internal --derive-c --derive-d --derive-e --derive-tau --write \
  --diff /tmp/changes_m1a.diff \
  --intervention "M1-A：cmd/api 导出三个函数（iife/globalThis）替代 console 劫持；CR-002/B13 Dialog 覆盖层居中；门禁 check_api.mjs + check_pages.py" > /tmp/m_m1a.json 2>&1
echo "rc=$?"
head -c 700 /tmp/m_m1a.json
echo
