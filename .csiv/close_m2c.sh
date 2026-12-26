#!/bin/bash
# 关闭 M2-C 五条：全部已修 + 有沉淀物（用例/门禁/脚本），写清证据。
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1

python3 scripts/关闭问题.py "$ROOT" --match "契约 20 个组件里没有任何输入类" \
  --resolution "CR-006 加 TextField（value/placeholder/max_chars/on_change）+ Text.text_from，fieldsTotal 307→324（python tools/gen_schema.py 幂等产出，schema/manifest.json 已核对）；第 11 屏 11_form 专门验输入。沉淀物：api_wbtest I01–I07、lumen_wbtest S04–S07、check_api 第 11 段 11a–11h、准出判据 E30–E34"

python3 scripts/关闭问题.py "$ROOT" --match "漏进 moon.pkg exports" \
  --resolution "cmd/api/moon.pkg 的 exports 加 \"lumen_input\"；copy 后浏览器里 globalThis.lumen_input=function（.csiv/probe_api.html 实测 version=1.6.0 screens=11）。沉淀物：check_api.mjs 的 need 表列全 8 个导出，缺一个即 RESULT FAIL"

python3 scripts/关闭问题.py "$ROOT" --match "regen_layouts.ps1 把屏数写死" \
  --resolution "tools/regen_layouts.ps1 改成 for(;;) 循环、layout <n> 回 error 才停，并打印 total screens；实测输出 11 屏（layout_11_form.json boxes=10 ph=2）与 total screens: 11。沉淀物：check_api 的屏数/盒数断言（11 屏 97 盒）与 build_viewer 的 11 屏期望"

python3 scripts/关闭问题.py "$ROOT" --match "11g 门禁用例拿 max_chars=10" \
  --resolution "用例改用刚好 10 个字且含全部五个分隔符的 a~;b,c:d=e，实测 PASS 值内转义：state=value=bio:a~0~1b~2c~3d~4e，回读 label 一字不差。沉淀物：准出判据 E34 写明「先按码点截断、后转义」；check_api 11g 注释留因"

python3 scripts/关闭问题.py "$ROOT" --match "TDZ" \
  --resolution "play.js 的 ?type= 读取移到 const params 之后；play.html 加全局 error 监听把异常写进诊断框。实测 form_typed.png 里 bio 由灰占位符变墨色「写代码的人」、state=value=bio:写代码的人。沉淀物：play.html 的 error 兜底（白板不再无解释）+ 规格卡 §11 记下「file:// 读不到真堆栈要用本地 http」"

echo "== 复核 =="
python3 scripts/关闭问题.py "$ROOT" --triage 2>&1 | python3 -c "import sys,json; d=json.load(sys.stdin); print('onlyInJsonl',d.get('onlyInJsonl')); print('onlyInJson',d.get('onlyInJson'))"
