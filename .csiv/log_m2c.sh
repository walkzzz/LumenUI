#!/bin/bash
# M2-C 台账：登记本轮真缺陷（D17–D21），并补处置后关闭。
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
export CSIV_FOUND_AT=pre-release

python3 scripts/记录问题.py "$ROOT" major SPECIFY \
  "契约 20 个组件里没有任何输入类，01_login 的手机号/密码是 ListTile 假装的" \
  project "lumen-schema.json components=20（Column..Toast），无 TextField；01_login 用 ListTile + on_tap: focus_phone，动词不存在 → handled=false。修：CR-006 加 TextField + Text.text_from，fieldsTotal 307→324；11_form 专门验输入；01_login 迁移列 M2-D"

python3 scripts/记录问题.py "$ROOT" major TASK \
  "lumen_input 写进 pub fn 但漏进 moon.pkg exports，js 产物里没有该导出" \
  project "编译 rc=0、moon test 89/89 全绿，但浏览器里 globalThis.lumen_input undefined。修：exports 加 \"lumen_input\"；check_api.mjs 把 8 个导出全列进必查清单"

python3 scripts/记录问题.py "$ROOT" minor TASK \
  "regen_layouts.ps1 把屏数写死 1..10，加第 11 屏后静默少落一份" \
  project "脚本输出只到 layout_10_feed.json，check_api 报「屏数 10 ≠ 11」看不出原因。修：改成 layout <n> 回 error 才停的自适应循环；build_viewer.py 的 10 屏期望同步改 11"

python3 scripts/记录问题.py "$ROOT" minor VERIFY \
  "11g 门禁用例拿 max_chars=10 的 bio 测 13 码点串，被合法截断判成失败" \
  project "回包 value=bio:a~1b~2c~3d~4e~0、回读 label=a;b,c:d=e~（少 3 字）。实现正确、断言错。修：改用刚好 10 字且五分隔符全带的 a~;b,c:d=e；顺带钉住「先按码点截断后转义」"

python3 scripts/记录问题.py "$ROOT" major VERIFY \
  "play.js 的 ?type= 读取写在 const params 之前（TDZ），整页白板且 file:// 只报 Script error." \
  project "console 无信息，file:// 跨源异常被屏蔽。修：play.html 加全局 error 监听把异常贴进诊断框；用 python -m http.server 起本地 http 才读到真堆栈 Cannot access 'params' before initialization；?type= 移到 params 之后"

echo "== 台账当前 =="
python3 scripts/关闭问题.py "$ROOT" --triage 2>&1 | tail -20
