#!/bin/bash
set -u
cd /d/forMoonbit365/LumenUI
git add -A
git diff --cached ce8cb83 -U0 -- '*.mbt' '*.mjs' '*.py' '*.html' '*.json' '*.md' \
  ':!assets' ':!.csiv' > /tmp/changes_m1b.diff
echo "diff 行数: $(wc -l < /tmp/changes_m1b.diff)  文件数: $(grep -c '^+++' /tmp/changes_m1b.diff || true)"
cd probe/lumen-moon
moon test --enable-coverage > /tmp/ut1.txt 2>&1; echo "ut_all rc=$? $(tail -1 /tmp/ut1.txt)"
moon test -p walkzzz/lumen-moon/cmd/api --enable-coverage > /tmp/ut2.txt 2>&1; echo "ut_api rc=$? $(tail -1 /tmp/ut2.txt)"
moon coverage report -f cobertura -o /d/forMoonbit365/LumenUI/.csiv/coverage.xml > /tmp/cov.txt 2>&1; echo "cov rc=$? $(ls -l /d/forMoonbit365/LumenUI/.csiv/coverage.xml | awk '{print $5}') bytes"

S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" /d/forMoonbit365/LumenUI \
  --input /d/forMoonbit365/LumenUI/.csiv/obs_m1b.json \
  --risk internal --derive-c --derive-d --derive-e --derive-tau --write \
  --diff /tmp/changes_m1b.diff \
  --intervention "M1-B：lumen_render 单次调用 + lumen_version 版本协商（契约失配 rc=2）+ 页面改单调用" > /tmp/m_m1b.json 2>&1
echo "metric rc=$?"
python3 - <<'PY'
import json
d=json.load(open('/tmp/m_m1b.json'))
v=d.get('values',{})
for k in ('c','d','p','e','tau','H'):
    if k in v: print(f'{k} = {v[k]}')
print('missing =', d.get('missing'))
print('band =', d.get('band'))
PY
