#!/bin/bash
cd "/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 scripts/度量.py /d/forMoonbit365/LumenUI \
  --input /d/forMoonbit365/LumenUI/.csiv/obs_m0b.json \
  --risk internal --derive-c --derive-d --diff /tmp/changes.diff > /tmp/m4.json 2>&1
echo "rc=$?"
head -c 1100 /tmp/m4.json
