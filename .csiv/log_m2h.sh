#!/usr/bin/env bash
# M2-H 台账：登 D27/D28，关闭 D26（variant 无人搬）
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
ROOT="/d/forMoonbit365/LumenUI"
cd "$SK" || exit 1

echo "=== D27 登账 ==="
CSIV_FOUND_AT=pre-release python scripts/记录问题.py "$ROOT" minor VERIFY \
  "规格卡 M2-H 写「variant 大小写不敏感，GHOST 也认」，实测语法闸门整行拒绝（rejected=1，节点不进盒表），tone_of 里的 to_lower 归一化永不执行" \
  "docs/规格卡-M2-H-tone.md" \
  "$ROOT/docs/规格卡-M2-H-tone.md"
echo "rc=$?"

echo "=== D28 登账 ==="
CSIV_FOUND_AT=pre-release python scripts/记录问题.py "$ROOT" major VERIFY \
  "门禁 16f 初版用真语料 10_feed 断言滚动复制保住 tone，但 10_feed 的两个按钮挂在 root 下、不走 copy_box；变异 MUT-3 把 copy_box 改坏后仍全绿——判据测的不是它自称在测的路径" \
  "tools/check_api.mjs" \
  "$ROOT/.csiv/mut_m2h.py"
echo "rc=$?"

echo "=== D26 关闭 ==="
python scripts/关闭问题.py "$ROOT" --match "tone/variant 字段" \
  --resolution "Box.tone + tone_of 落地（Button 四值精确映射，非 Button 空串），layout_json 吐 tone，两份绘制后端按 tone 四路取色；API 升 1.10.0；门禁第 16 段 16a-16f 钉住（四值齐/缺省与空串/几何不变/精确拼写/真语料配色/滚动复制不丢），变异检验 .csiv/mut_m2h.py 三处全被抓；视觉证据 dialog_tone.png 与 tabs_tone.png" \
  --strict
echo "rc=$?"
