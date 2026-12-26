#!/usr/bin/env bash
# D28 重关：--strict 要求处置落到 用例/规则/门禁/阈值 之一，上一版只写了「构造语料/变异检验」
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1
python scripts/关闭问题.py "$ROOT" --match "10_feed 的两个按钮" \
  --resolution "门禁第 16 段 16f 改判据：用构造语料（ScrollView 内含 inner_ghost/inner_danger，点 pull 真滚 96）断言 tone 仍为 ghost/danger 且 y 已平移，规则写进规格卡 §8.4「判据必须覆盖它自称在测的那条路径」；变异检验 .csiv/mut_m2h.py 把 copy_box 的 tone 改成常量即 FAIL 滚动复制丢了 tone，三处变异全被抓" \
  --strict
echo "rc=$?"
