set -u
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
cd "$S"
python3 scripts/sync_publish.py --mode auto --project-root "/d/forMoonbit365/LumenUI" 2>&1 | tail -2
bash scripts/doctor.sh "/d/forMoonbit365/LumenUI" 2>&1 | tail -6
echo "doctor rc=$?"
