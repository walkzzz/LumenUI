set -u
cd /d/forMoonbit365/LumenUI
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" "/d/forMoonbit365/LumenUI" \
  --input "/d/forMoonbit365/LumenUI/.csiv/obs_m1b.json" \
  --risk internal --derive-c --derive-d --derive-e --derive-tau --write \
  --diff /d/forMoonbit365/LumenUI/.csiv/changes_m1b.diff \
  --intervention "M1-B：lumen_render 单次调用 + lumen_version 版本协商（契约失配 rc=2）+ 页面改单调用" \
  > /d/forMoonbit365/LumenUI/.csiv/m_m1b.json 2>&1
echo "metric rc=$?"
tail -c 700 /d/forMoonbit365/LumenUI/.csiv/m_m1b.json
