#!/bin/bash
set -u
cd /d/forMoonbit365/LumenUI
# 变更集固定为 M1-A 那两个提交（1d4a599..HEAD），避免「已提交所以 diff 为空」导致 cΔ 不可测
git diff 1d4a599..HEAD -U0 -- '*.mbt' '*.mjs' '*.py' '*.html' '*.md' \
  ':!assets' > /tmp/changes_m1a3.diff
echo "diff 行数: $(wc -l < /tmp/changes_m1a3.diff)"
grep -c '^+++' /tmp/changes_m1a3.diff || true
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" /d/forMoonbit365/LumenUI \
  --input /d/forMoonbit365/LumenUI/.csiv/obs_m1a.json \
  --risk internal --derive-c --derive-d --derive-e --derive-tau --write \
  --diff /tmp/changes_m1a3.diff \
  --intervention "M1-A：导出函数 + B13 + 双门禁；api 包 A01-A04 纳入覆盖率" > /tmp/m_m1a3.json 2>&1
echo "rc=$?"
python3 - <<'PY'
import json
d = json.load(open('/tmp/m_m1a3.json'))
print('c =', d['values']['c'], ' d =', d['values']['d'], ' p =', d['values']['p'])
print('missing =', d['missing'])
print('loopValue =', d.get('loopValue'))
PY
