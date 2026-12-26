#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
git -C "$ROOT" diff HEAD -- probe/ tools/ schema/ > "$ROOT/.csiv/changes_m2e.diff"
python scripts/度量.py "$ROOT" \
  --input "$ROOT/.csiv/obs_m2e.json" \
  --risk internal \
  --derive-c --derive-d --derive-e --derive-tau \
  --diff "$ROOT/.csiv/changes_m2e.diff" \
  --coverage "$ROOT/.csiv/coverage.xml" \
  2>/dev/null > "$ROOT/.csiv/m_m2e.json"
echo "measure rc=$?"
python - <<'PY'
import json
d = json.load(open("/d/forMoonbit365/LumenUI/.csiv/m_m2e.json", encoding="utf-8"))
v = d["values"]
print("status", d["status"], "H", d["H"])
print({k: v[k] for k in ("p", "c", "d", "e", "tau", "tfb", "f")})
cd = d["changeCoverageDerivation"]
print("measurable", cd["measurableLines"], "covered", cd["coveredLines"], "changedFiles", cd["changedFiles"])
for f in cd["files"]:
    if f["measurable"]:
        print(" ", f["file"], f["measurable"], f["covered"])
print("loopValue", d["loopValue"])
PY
