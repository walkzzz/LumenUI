#!/usr/bin/env bash
# 关闭本轮自己登的两条（D27 规格空话、D28 空判据），处置都已落到门禁与变异检验
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1

echo "=== D27 dry-run ==="
python scripts/关闭问题.py "$ROOT" --match "大小写不敏感" --dry-run
echo "rc=$?"

echo "=== D27 关闭 ==="
python scripts/关闭问题.py "$ROOT" --match "大小写不敏感" \
  --resolution "规格卡 §2.5/§5/§8.2 改成实情（variant 精确拼写，GHOST 整行被 check 拒），tone_of 删掉永不执行的 to_lower 并加注释说明闸门更早更严；门禁 16d「GHOST 被闸门整行拒绝（不静默回落 primary）」钉住该口径，规格与实现不再分叉" \
  --strict
echo "rc=$?"

echo "=== D28 dry-run ==="
python scripts/关闭问题.py "$ROOT" --match "16f" --dry-run
echo "rc=$?"

echo "=== D28 关闭 ==="
python scripts/关闭问题.py "$ROOT" --match "16f" \
  --resolution "16f 改用构造语料（ScrollView 内含 inner_ghost/inner_danger，点 pull 真滚 96 后断言 tone 仍 ghost/danger 且 y 已平移），并经变异检验证实：把 copy_box 的 tone 改成常量即 FAIL 滚动复制丢了 tone；同时规格卡 §8.4 记下这次空判据，.csiv/mut_m2h.py 三处变异全被抓" \
  --strict
echo "rc=$?"
