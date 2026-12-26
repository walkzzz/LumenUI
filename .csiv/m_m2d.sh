#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
python scripts/度量.py "$ROOT" \
  --input "$ROOT/.csiv/obs_m2d.json" \
  --risk internal \
  --derive-c --derive-d --derive-e --derive-tau \
  --diff "$ROOT/.csiv/changes_m2d.diff" \
  --coverage "$ROOT/.csiv/coverage.xml" \
  --intervention "M2-D：01_login 迁 TextField（真首屏输入）；API 版本保持 1.6.0（只改语料，不新增导出/字段/动词）；门禁加第 12 段 12a-12c 覆盖 E35-E37；测试基线 96/41" \
  --write > "$ROOT/.csiv/m_m2d.json"
echo "rc=$?"
python - <<'PY'
import json
d = json.load(open("/d/forMoonbit365/LumenUI/.csiv/m_m2d.json", encoding="utf-8"))
v = d["values"]
print("status", d["status"], "H", d["H"])
print("p", v["p"], "c", v["c"], "d", v["d"], "e", v["e"], "tau", v["tau"], "tfb", v.get("tfb"), "f", v.get("f"))
cd = d["changeCoverageDerivation"]
print("measurable", cd["measurableLines"], "covered", cd["coveredLines"])
gaps = [(f["file"].split("/")[-1], f["measurable"], f["covered"]) for f in cd["files"] if f["measurable"] and f["covered"] < f["measurable"]]
print("gaps", gaps)
print("loopValue", d["loopValue"])
print("missing", d.get("missing"))
PY
