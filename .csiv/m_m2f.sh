#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
python scripts/度量.py "$ROOT" \
  --input "$ROOT/.csiv/obs_m2f.json" \
  --risk internal \
  --derive-c --derive-d --derive-e --derive-tau \
  --diff "$ROOT/.csiv/changes_m2f.diff" \
  --coverage "$ROOT/.csiv/coverage.xml" \
  2>/dev/null > "$ROOT/.csiv/m_m2f.json"
echo "measure rc=$?"
python - <<'PY'
import json
d = json.load(open("/d/forMoonbit365/LumenUI/.csiv/m_m2f.json", encoding="utf-8"))
v = d["values"]
print("status", d["status"], "H", d["H"], "loopValue", d["loopValue"])
print({k: v[k] for k in ("p", "c", "d", "e", "tau", "tfb", "f")})
cd = d.get("changeCoverageDerivation", {})
print("measurable", cd.get("measurableLines"), "covered", cd.get("coveredLines"), "files", cd.get("changedFiles"))
PY
