set -u
cd /d/forMoonbit365/LumenUI
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/记录问题.py" "/d/forMoonbit365/LumenUI" major M2-A "两段式采集覆盖率会读陈旧计数，静默产出残缺 coverage.xml（event.mbt 整类缺失，cΔ 假低 0.67）" "tools/merge_coverage.py + .csiv/cov_m2a.sh" "moon test 与 moon test -p cmd/api 各写一份 _build/moonbit_coverage_*.txt；两段混进同一次 coverage report 会报 counter length mismatch，被 2>/dev/null 吞掉后写到一半的 xml 仍然留在原地。表现：measurableLines 只剩 3，cΔ=0.6667 而不是 1.0。修法：每次 report 前 rm -f _build/moonbit_coverage_*.txt，两段各出一份 xml，再用 tools/merge_coverage.py 按行取或合并，并把文件名规范成项目相对路径（MoonBit 报的是相对模块根）" 2>&1 | tail -3
