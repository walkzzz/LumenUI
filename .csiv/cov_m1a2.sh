#!/bin/bash
set -u
cd /d/forMoonbit365/LumenUI/probe/lumen-moon
rm -f _build/moonbit_coverage_*.txt
echo "== 默认包集 =="
moon test --enable-coverage 2>&1 | tail -1
echo "== foreign_library 包（默认不收集，必须显式 -p）=="
moon test -p walkzzz/lumen-moon/cmd/api --enable-coverage 2>&1 | tail -1
moon coverage report -f cobertura -o ../../.csiv/coverage.xml 2>&1 | tail -2
echo "coverage.xml 大小: $(stat -c%s ../../.csiv/coverage.xml)"
sed -i 's|filename="\([^"]*\.mbt\)"|filename="probe/lumen-moon/\1"|g' ../../.csiv/coverage.xml
cd /d/forMoonbit365/LumenUI
git add -A >/dev/null 2>&1
git diff --cached -U0 -- '*.mbt' '*.mjs' '*.py' '*.html' '*.md' 'assets/render/*.js' \
  ':!assets/render/screens.js' ':!assets/render/lumen_api.js' ':!assets/render/moon_live.js' \
  > /tmp/changes_m1a2.diff
wc -l < /tmp/changes_m1a2.diff
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" /d/forMoonbit365/LumenUI \
  --input /d/forMoonbit365/LumenUI/.csiv/obs_m1a.json \
  --risk internal --derive-c --derive-d --derive-e --derive-tau --write \
  --diff /tmp/changes_m1a2.diff \
  --intervention "M1-A 补测：api 包 A01-A04 显式纳入覆盖率（foreign_library 默认不收集）" > /tmp/m_m1a2.json 2>&1
echo "rc=$?"
head -c 520 /tmp/m_m1a2.json
echo
