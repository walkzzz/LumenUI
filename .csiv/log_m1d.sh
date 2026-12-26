set -u
cd "/d/forMoonbit365/LumenUI"
export CSIV_FOUND_AT=pre-release
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering/scripts"

python3 "$S/记录问题.py" "/d/forMoonbit365/LumenUI" major M+D "on_tap 原只挂在 Button/ListTile 上，容器一律 E1a 拒绝：冒泡这条路在真实 schema 下走不通" project "实测 Row { on_tap: ... } → E1a Row 无字段 on_tap，且子节点变 E2 延迟；A10 首版即因此 hit=false" "CR-003：on_tap 移入 common（20 组件通用），重生成 schema_gen（288→306 字段），逐行闸门仍 62/63"

python3 "$S/记录问题.py" "/d/forMoonbit365/LumenUI" minor M+D "A11 首版用例让按钮 toggle 自己：点一次按钮消失，第二次无处可点，往返用例前提就错了" project "lumen_dispatch(src,'hidden=ok',60,30) → hit=false, handled=false" "改为「开关按钮 + 面板」：按钮常驻、面板可隐可回；用例注释写明这个坑"

python3 "$S/关闭问题.py" "/d/forMoonbit365/LumenUI" --match "on_tap 原只挂在" --resolution "已修并沉淀：schema 的 on_tap 进入 common（CR-003），check_api 第 8 段用「容器 on_tap 可执行」的 A10 用例钉住冒泡（handler=acts），逐行闸门 62/63 与 8 屏 62 盒均未回归"
echo "rc=$?"
python3 "$S/关闭问题.py" "/d/forMoonbit365/LumenUI" --match "toggle 自己" --resolution "已修并沉淀：A11 改为 toggle:panel 的开关往返用例，断言 state 由 hidden=panel 回到空串且 panel 盒回到盒子表；规格卡 M1-D 第三节记录该前提错误"
echo "rc=$?"
