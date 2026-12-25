set -u
cd "/d/forMoonbit365/LumenUI"
export CSIV_FOUND_AT=pre-release
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"

python3 "$S/scripts/记录问题.py" "/d/forMoonbit365/LumenUI" major METRICS "度量.py 在 H 不可测（status=insufficient-data）时拒绝 --write：metrics.json 的 history 恒为空，趋势与 H 无法回溯" skill "实测：--write 跑完 rc=3，.csiv/metrics.json 仍是 22:47 那份、history=0；源码 1183 行 if args.write and m['status']=='ok'" "建议：insufficient-data 也落一条带 missing 字段的条目（标记 partial），否则度量永远起不来"

python3 "$S/scripts/记录问题.py" "/d/forMoonbit365/LumenUI" minor METRICS "台账 21 条历史记录无 found_phase，逃逸率 e 只能给 ePartial 不许驱动 H（本轮新增 2 条已带 pre-release）" project "derive_escape_rate: 台账 21 条 tagged 覆盖不足；H 因此仍 null" "补法：补字段.py --template 生成表后回填 found_phase=pre-release（本项目全部缺陷都在发布前发现）"

echo "== 复盘 =="
python3 "$S/scripts/事后复盘.py" "/d/forMoonbit365/LumenUI" --skill "$S" --task-id M1B --level M 2>&1 | tail -c 800
