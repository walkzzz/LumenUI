#!/bin/bash
# M2-C 度量落盘：覆盖率 + cΔ + d + e + τ，并把干预写进历史（M5 需要）。
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
python3 scripts/度量.py "$ROOT" \
  --input "$ROOT/.csiv/obs_m2c.json" \
  --risk internal \
  --derive-c --derive-d --derive-e --derive-tau \
  --diff "$ROOT/.csiv/changes_m2c.diff" \
  --coverage "$ROOT/.csiv/coverage.xml" \
  --intervention "M2-C：state v4 新增 value 段；新增 lumen_input 导出（输入不进 dispatch）；值内转义改 ~0–~4 以穿 URL 两层；max_chars 先按码点截断后转义；Box 增 ph" \
  --write > "$ROOT/.csiv/m_m2c.json"
echo "rc=$?"
python3 - <<'PY'
import json
d = json.load(open("/d/forMoonbit365/LumenUI/.csiv/m_m2c.json", encoding="utf-8"))
v = d["values"]
print("status", d["status"], "H", d["H"])
print("p", v["p"], "c", v["c"], "d", v["d"], "e", v["e"], "tau", v["tau"])
cd = d["changeCoverageDerivation"]
print("measurable", cd["measurableLines"], "covered", cd["coveredLines"])
gaps = [(f["file"], f["measurable"], f["covered"]) for f in cd["files"] if f["measurable"] and f["covered"] < f["measurable"]]
print("gaps", gaps)
print("loopValue", d["loopValue"])
PY
