set -u
cd /d/forMoonbit365/LumenUI
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" "/d/forMoonbit365/LumenUI" \
  --input "/d/forMoonbit365/LumenUI/.csiv/obs_m1d.json" --risk internal --derive-c --derive-d --derive-e --derive-tau \
  --diff "/d/forMoonbit365/LumenUI/.csiv/changes_m1d.diff" \
  --intervention "M1-D：事件执行器 + CR-003 + CR-004；补 A12/A13 覆盖 show 与子树隐藏" \
  > "/d/forMoonbit365/LumenUI/.csiv/m_m1d.json" 2>&1
echo rc=$?
