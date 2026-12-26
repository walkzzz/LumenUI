#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1

python scripts/关闭问题.py "$P" --match '密码框把输入原样画在屏上' \
  --resolution 'CR-007 加 TextField.secure（fieldsTotal 325）+ Box.sec；掩码在库的 field_text 里做（按码点/先截断后掩码/空值走占位符）；API 1.7.0。沉淀物：用例 S12/S13、A11/A12、门禁第 13 段 13a-13c、准出判据 E38-E40'

python scripts/关闭问题.py "$P" --match 'A05 把' \
  --resolution '断言改成 count_of(one, "\"version\":\"" + lumen_version() + "\"")，从产物自证不抄常量。沉淀物：api_wbtest.mbt A05 新写法（旧断言在升版时实测必红，新断言绿）'

python scripts/关闭问题.py "$P" --match 'S13 期望' \
  --resolution '显示层也按 max_chars 钳一次（field_text 内 trunc_chars），对合法输入无影响。沉淀物：用例 S13（emoji 4 码点→4 点、超长注入被钳）+ 门禁 13c（9 码点 + max_chars 4 → 4 个点）'

python scripts/关闭问题.py "$P" --match '门禁 13c 首版' \
  --resolution '判据改成「相邻非 secure 框一个点都没有」，同时钉作用域与截断顺序。沉淀物：check_api.mjs 第 13 段 13c 现写法（守卫值与断言都在同一段）'
