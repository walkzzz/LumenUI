set -u
cd "/d/forMoonbit365/LumenUI"
export CSIV_FOUND_AT=pre-release
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering/scripts"

python3 "$S/记录问题.py" "/d/forMoonbit365/LumenUI" major M+C "hit_path 用「矩形包含」推祖先：重叠兄弟被当成祖先，05_dialog 给出 root/bg/confirm/row2/acts/ok 假链" project "check_api 第 7 段实测两条 FAIL；row2 y=72..120 与按钮 y=61..105 重叠" "改用 Box.parent（声明父）回溯并反转；A06 钉住 ok 命中 path 不含 row2"

python3 "$S/记录问题.py" "/d/forMoonbit365/LumenUI" minor M+C "单趟解析只省 0.7% 时间（2.42→2.40 ms/8 屏），不值当性能卖点" project ".csiv/perf_m1c.js 8 屏×40 轮；省下的时间远小于布局本身" "规格卡 M1-C 第二节写明：价值在语义同源，不许宣称提速"

python3 "$S/关闭问题.py" "/d/forMoonbit365/LumenUI" --match "矩形包含" --resolution "已修：Box 增声明 parent（layout_json 同步输出），hit_path 沿 parent 回溯再反转；A06 断言 (60,70) 命中 ok 且 path 自洽；check_api 第 7 段「每屏最深盒中心均命中同深度且 path 自洽」把 8 屏全量钉住，改前实测 RESULT FAIL errors=1"
echo "rc=$?"
python3 "$S/关闭问题.py" "/d/forMoonbit365/LumenUI" --match "只省 0.7%" --resolution "已沉淀为规则：docs/规格卡-M1-C 第二节给出 2.40 vs 2.42 ms 对照并写明「不许当性能优化卖点，价值是几何与诊断同源」，避免下次有人拿它做提速结论"
echo "rc=$?"
