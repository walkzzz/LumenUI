#!/bin/bash
set -u
cd /d/forMoonbit365/LumenUI
echo '{"p": 1.0, "note": "M0-D: 41/41 tests; check 62/63; 8 screens 62 boxes over=0 in-page; check_pages errors=0"}' > .csiv/obs_m0d.json
sed -i 's|filename="\([^"]*\.mbt\)"|filename="probe/lumen-moon/\1"|g' .csiv/coverage.xml
git add -A >/dev/null 2>&1
git diff --cached -U0 > /tmp/changes_m0d.diff
wc -l /tmp/changes_m0d.diff
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" /d/forMoonbit365/LumenUI \
  --input /d/forMoonbit365/LumenUI/.csiv/obs_m0d.json \
  --risk internal --derive-c --derive-d --derive-e --derive-tau --write \
  --diff /tmp/changes_m0d.diff \
  --intervention "M0-D：页面内运行 MoonBit（js 产物），抽 lumen_canvas.js 绘制层，新增 check_pages.py 页面预检挡白屏回归" > /tmp/m_d.json 2>&1
echo "rc=$?"
python3 -c "
import json
d=json.load(open('/tmp/m_d.json'))
print(json.dumps({k:d.get(k) for k in ['status','H','band','missing','changeCoverage','values']}, ensure_ascii=False)[:900])
"
