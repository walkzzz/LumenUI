set -u
cd /d/forMoonbit365/LumenUI
git diff 2a4127b..HEAD -U0 -- '*.mbt' '*.mjs' '*.js' '*.py' '*.html' '*.json' '*.md' ':!assets' ':!.csiv' > /d/forMoonbit365/LumenUI/.csiv/changes_m1c.diff
echo "diff 行数: $(wc -l < /d/forMoonbit365/LumenUI/.csiv/changes_m1c.diff)  文件数: $(grep -c '^+++' /d/forMoonbit365/LumenUI/.csiv/changes_m1c.diff || true)"

cd probe/lumen-moon
moon test --enable-coverage > /dev/null 2>&1; echo "ut_all rc=$?"
moon test -p walkzzz/lumen-moon/cmd/api --enable-coverage > /dev/null 2>&1; echo "ut_api rc=$?"
moon coverage report -f cobertura -o /d/forMoonbit365/LumenUI/.csiv/coverage.xml > /dev/null 2>&1
echo "coverage.xml $(wc -c < /d/forMoonbit365/LumenUI/.csiv/coverage.xml) bytes"

S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" "/d/forMoonbit365/LumenUI" \
  --input "/d/forMoonbit365/LumenUI/.csiv/obs_m1c.json" \
  --risk internal --derive-c --derive-d --derive-e --derive-tau \
  --diff "/d/forMoonbit365/LumenUI/.csiv/changes_m1c.diff" \
  --intervention "M1-C：单趟解析 + lumen_hittest 命中测试 + Box.parent" \
  > "/d/forMoonbit365/LumenUI/.csiv/m_m1c.json" 2>&1
echo "metric rc=$?"
python3 - <<'PY'
import json
d = json.load(open('/d/forMoonbit365/LumenUI/.csiv/m_m1c.json'))
v = d.get('values', {})
print({k: v.get(k) for k in ('c', 'd', 'p', 'e', 'tau')})
print('H =', v.get('H'), 'band =', d.get('band'), 'missing =', d.get('missing'))
PY
