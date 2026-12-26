#!/usr/bin/env bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
export CSIV_FOUND_AT=pre-release

# 1) 密码明文显示（真缺陷，已修）
python scripts/记录问题.py "$P" major VERIFY \
  '密码框把输入原样画在屏上：TextField 没有任何字段能表达「这是密码」，M2-D 交付了一个错的东西' project \
  'CR-007 加 TextField.secure + Box.sec，掩码在库的 field_text 里做，API 1.7.0。沉淀物：S12/S13 + A11/A12 + 门禁 13a-13c + 准出判据 E38-E40'

# 2) A05 版本断言硬编码（判据脆弱）
python scripts/记录问题.py "$P" minor VERIFY \
  'A05 把 "version":"1.6.0" 写死在断言里，升版就用例红——判据抄了产物里的常量' project \
  '改成 count_of(one, "\\"version\\":\\"" + lumen_version() + "\\"")，从产物自证。沉淀物：api_wbtest.mbt A05 新写法 + 本段升版时实测红过一次（旧断言必红，新断言绿）'

# 3) S13 初版期望错：with_values 可注入超长值，显示层没钳
python scripts/记录问题.py "$P" minor VERIFY \
  'S13 期望「max_chars 10 注入 13 码点得 10 个点」实测 12 个：截断只在输入侧，with_values 可注入任意长' project \
  '补「显示层也按 max_chars 钳一次」（field_text 里 trunc_chars），对合法输入无影响。沉淀物：S13 + 门禁 13c（9 码点 + max_chars 4 → 4 个点）'

# 4) 13c 首版用例错：在 Column 上写 secure 会被 check 整行拒
python scripts/记录问题.py "$P" minor VERIFY \
  '门禁 13c 首版拿「Column 上写 secure:true 应被忽略」当判据，实际 check 拒整行、lumen_input 返回 rejected，用例自己崩' project \
  '改成「相邻非 secure 框一个点都没有」。沉淀物：check_api.mjs 13c 现写法（同时钉作用域与截断顺序）'
echo "--- tail 5 ---"
tail -n 5 "$P/.csiv/issues.jsonl" | cut -c1-120
