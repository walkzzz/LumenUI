set -u
cd /d/forMoonbit365/LumenUI
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/关闭问题.py" "/d/forMoonbit365/LumenUI" --match "两段式采集覆盖率" --resolution "已修：.csiv/cov_m2a.sh 每段前 rm -f _build/moonbit_coverage_*.txt，两段各出 xml，tools/merge_coverage.py 按行取或并规范化路径；同一份代码 cΔ 由 0.6667 回到 1.00；判据 E23" 2>&1 | tail -4
python3 "$S/scripts/关闭问题.py" "/d/forMoonbit365/LumenUI" --match "面板平铺成兄弟" --resolution "已修：09_tabs 每个面板包一层 Column，藏容器即藏子树（盒数 15→8）；判据 E22 + 用例 A17/A19" 2>&1 | tail -4
