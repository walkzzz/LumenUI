set -u
cd /d/forMoonbit365/LumenUI
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" "/d/forMoonbit365/LumenUI" \
  --input "/d/forMoonbit365/LumenUI/.csiv/obs_m2a.json" --risk internal --derive-c --derive-d --derive-e --derive-tau \
  --diff "/d/forMoonbit365/LumenUI/.csiv/changes_m2a.diff" \
  --intervention "M2-A：状态 v2 + 选中态 + 多动作原子 + 09_tabs 屏；修 3 个真缺陷（漏 show、面板平铺、选中层不可达）" \
  > "/d/forMoonbit365/LumenUI/.csiv/m_m2a.json" 2>&1
echo rc=$?
