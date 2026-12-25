set -u
cd "/d/forMoonbit365/LumenUI"
export CSIV_FOUND_AT=pre-release
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering/scripts"

echo "== 记录：两次跨界+无版本号 =="
python3 "$S/记录问题.py" "/d/forMoonbit365/LumenUI" major M+B "宿主用 lumen_layout+lumen_check 两次跨界取数，且接口无版本号：产物与页面版本错配时只会安静画出错几何，无检出力" project "M1-A 后 live.js/play.js 两次调用同源解析两遍；globalThis 只有函数无版本常量；check_api 无版本断言" "合并为一次 lumen_render 回包 {version,mounted,rejected,deferred,boxes,diags}，加 lumen_version() 与 schema/api-contract.json 绑定，门禁比对失配即 rc=2"

echo "== 记录：PowerShell 退出码读错 =="
python3 "$S/记录问题.py" "/d/forMoonbit365/LumenUI" minor M+B "PowerShell 里 node ... | Select-Object -First N 会提前掐断上游进程，\$LASTEXITCODE 读到 0，反向验证看起来像没失败" project "实测：契约改 9.9.9 时首次测 rc_neg=0；改 Out-String 收完后 rc_neg=2" "反向验证必须先 | Out-String 再取 \$LASTEXITCODE"

echo "== 分诊 =="
python3 "$S/关闭问题.py" "/d/forMoonbit365/LumenUI" --triage 2>&1 | tail -c 900
