set -u
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" "/d/forMoonbit365/LumenUI" \
  --input "/d/forMoonbit365/LumenUI/.csiv/obs_m1d.json" --risk internal --derive-c --derive-d \
  --diff "/d/forMoonbit365/LumenUI/.csiv/changes_m1d_code.diff" \
  > "/d/forMoonbit365/LumenUI/.csiv/m_m1d_code.json" 2>&1
echo rc=$?
grep -o '"c": [0-9.]*' /d/forMoonbit365/LumenUI/.csiv/m_m1d_code.json | head -1

