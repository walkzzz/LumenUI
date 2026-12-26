set -u
cd /d/forMoonbit365/LumenUI
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" "/d/forMoonbit365/LumenUI" --input "/d/forMoonbit365/LumenUI/.csiv/obs_m2a.json" --risk internal --derive-c --diff "/d/forMoonbit365/LumenUI/.csiv/changes_m2a.diff" --coverage "/d/forMoonbit365/LumenUI/.csiv/cov_lib.xml" > "/d/forMoonbit365/LumenUI/.csiv/m_try_lib.json" 2>&1
echo lib_rc=$?
python3 "$S/scripts/度量.py" "/d/forMoonbit365/LumenUI" --input "/d/forMoonbit365/LumenUI/.csiv/obs_m2a.json" --risk internal --derive-c --diff "/d/forMoonbit365/LumenUI/.csiv/changes_m2a.diff" --coverage "/d/forMoonbit365/LumenUI/.csiv/coverage.xml" > "/d/forMoonbit365/LumenUI/.csiv/m_try_merged.json" 2>&1
echo merged_rc=$?
