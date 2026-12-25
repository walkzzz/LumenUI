#!/bin/bash
cd "/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 scripts/度量.py /d/forMoonbit365/LumenUI \
  --input /d/forMoonbit365/LumenUI/.csiv/obs_m0b.json \
  --risk internal --derive-c --derive-d --derive-e --derive-tau --write \
  --diff /tmp/changes.diff \
  --intervention "M0-B：新增布局核 layout.mbt + N4 展开归一；cΔ 由 basename 前缀修正后可测（0.7402）" > /tmp/m5.json 2>&1
echo "rc=$?"
head -c 800 /tmp/m5.json
