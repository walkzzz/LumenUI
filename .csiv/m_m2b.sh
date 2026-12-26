set -u
cd /d/forMoonbit365/LumenUI
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/度量.py" "/d/forMoonbit365/LumenUI" \
  --input "/d/forMoonbit365/LumenUI/.csiv/obs_m2b.json" --risk internal --derive-c --derive-d --derive-e --derive-tau \
  --diff "/d/forMoonbit365/LumenUI/.csiv/changes_m2b.diff" \
  --intervention "M2-B：state v3 scroll 段 + scrollto/scrollby + Box.vis/clip + 视口裁剪 + 10_feed 屏；CR-005 给 ScrollView 补 padding（ieldsTotal 306→307）；修 D15" \
  > "/d/forMoonbit365/LumenUI/.csiv/m_m2b.json" 2>&1
echo rc=$?
