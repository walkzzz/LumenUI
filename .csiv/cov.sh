#!/bin/bash
set -u
cd /d/forMoonbit365/LumenUI
# cobertura 里是 basename，diff 里是仓库相对路径，先补齐目录前缀再算 cΔ
sed -i 's|filename="\([^"]*\.mbt\)"|filename="probe/lumen-moon/\1"|g' .csiv/coverage.xml
grep -o 'filename="[^"]*"' .csiv/coverage.xml | head -3
git add -A >/dev/null 2>&1
git diff --cached -U0 > /tmp/changes.diff
cd "/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 scripts/度量.py /d/forMoonbit365/LumenUI \
  --input /d/forMoonbit365/LumenUI/.csiv/obs_m0b.json \
  --risk internal --derive-c --derive-d --diff /tmp/changes.diff > /tmp/m3.json 2>&1
echo "rc=$?"
python3 -c "
import json
d=json.load(open('/tmp/m3.json'))
print(json.dumps({k:d.get(k) for k in ['status','H','band','values','missing','changeCoverage','hint']}, ensure_ascii=False)[:1200])
"
