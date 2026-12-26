set -u
cd /d/forMoonbit365/LumenUI
git add -A
git diff --cached bcc525b -U0 -- '*.mbt' '*.mjs' '*.js' '*.py' '*.html' '*.json' '*.md' ':!assets' ':!.csiv' > /d/forMoonbit365/LumenUI/.csiv/changes_m1d.diff
echo "diff 行数: $(wc -l < /d/forMoonbit365/LumenUI/.csiv/changes_m1d.diff)  文件数: $(grep -c '^+++' /d/forMoonbit365/LumenUI/.csiv/changes_m1d.diff || true)"

cd probe/lumen-moon
moon test --enable-coverage > /dev/null 2>&1; echo "ut_all rc=$?"
moon test -p walkzzz/lumen-moon/cmd/api --enable-coverage > /dev/null 2>&1; echo "ut_api rc=$?"
moon coverage report -f cobertura -o /d/forMoonbit365/LumenUI/.csiv/coverage.xml > /dev/null 2>&1
echo "coverage.xml $(wc -c < /d/forMoonbit365/LumenUI/.csiv/coverage.xml) bytes"

S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" "/d/forMoonbit365/LumenUI" \
  --input "/d/forMoonbit365/LumenUI/.csiv/obs_m1d.json" \
  --risk internal --derive-c --derive-d --derive-e --derive-tau \
  --diff "/d/forMoonbit365/LumenUI/.csiv/changes_m1d.diff" \
  --intervention "M1-D：事件执行器 lumen_dispatch + CR-003 on_tap 进 common + CR-004 语料动作动词化" \
  > "/d/forMoonbit365/LumenUI/.csiv/m_m1d.json" 2>&1
echo "metric rc=$?"
grep -o '"c": [0-9.]*' /d/forMoonbit365/LumenUI/.csiv/m_m1d.json | head -2
grep -o '"d": [0-9.]*' /d/forMoonbit365/LumenUI/.csiv/m_m1d.json | head -2
