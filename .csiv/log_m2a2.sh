set -u
cd /d/forMoonbit365/LumenUI
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
CSIV_FOUND_AT=pre-release python3 "$S/scripts/记录问题.py" "/d/forMoonbit365/LumenUI" minor M2-A "语料 09_tabs 首版把面板平铺成兄弟，隐藏标题文本后列表行仍留在屏幕上" "probe/lumen-moon/corpus.mbt" "tabs_a.png 首版肉眼可见：点「全部」后底部两行订单还在。改为每个面板一个 Column 容器，隐藏容器即隐藏子树（盒数 15→8），判据 E22" 2>&1 | tail -2
