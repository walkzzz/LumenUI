#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1

python scripts/关闭问题.py "$P" --match '受控输入只在为验证自造的 11_form' \
  --resolution '01_login 迁 TextField（10 行 / 100 盒）+ 回显行 + submit 换 hide:hint；沉淀物：门禁第 12 段 12a-12c（E35-E37，check_api.mjs）+ S10/S11 + A08/A09/A10 + docs/准出判据.md E35-E37'

python scripts/关闭问题.py "$P" --match 'live.html 逐屏渐进绘制' \
  --resolution 'Chrome 无头预算 6000→20000；沉淀物：README「M2-D 首屏真输入」节的截图坑 + 判据「stats 行必须写 11 屏」，实测 canvas_live.png 172KB/11 屏/盒合计 100'

python scripts/关闭问题.py "$P" --match 'check_tests.py 基线写 93' \
  --resolution '基线改 DEFAULT_MIN_TESTS=96 与 cmd/api 41；沉淀物：check_tests.py 自身「所有含测试的包都已登记」+ 本文件 rc=0 输出 96/41（按脚本收集口径复核，不用心算单包数）'

python scripts/关闭问题.py "$P" --match 'A10 数盒用 count_of' \
  --resolution '改用 boxes_part(r) 只数盒表；沉淀物：cmd/api/m2d_wbtest.mbt 的 A10（41/41 绿）+ 门禁 12c 同口径（数 boxes.length）'
