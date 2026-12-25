set -u
cd "/d/forMoonbit365/LumenUI"
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering/scripts"

python3 "$S/关闭问题.py" "/d/forMoonbit365/LumenUI" --match "两次跨界取数" --resolution "已修：cmd/api 增 lumen_version()+lumen_render()（一次回包带 version/mounted/rejected/deferred/boxes/diags），live.js/play.js 全部改单次调用；schema/api-contract.json 绑定版本，tools/check_api.mjs 版本失配即 rc=2（实测契约改 9.9.9 → RESULT FAIL errors=1 rc=2）；用例 A05 钉住「一次调用==layout+check」与坏源码 0 盒+E1c；B1–B6 判据见 docs/规格卡-M1-B-单次调用与版本.md"
echo "rc1=$?"

python3 "$S/关闭问题.py" "/d/forMoonbit365/LumenUI" --match "提前掐断上游进程" --resolution "已沉淀：docs/规格卡-M1-B-单次调用与版本.md 第三节写明反向验证必须先 | Out-String 再取 \$LASTEXITCODE（并附首次误读 rc=0 的实测）；本轮全部反向验证已按此口径取得真实 rc=2"
echo "rc2=$?"

python3 "$S/关闭问题.py" "/d/forMoonbit365/LumenUI" --triage 2>&1 | tail -c 400
