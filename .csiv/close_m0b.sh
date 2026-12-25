#!/bin/bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
cd "$SK"

python3 scripts/关闭问题.py "$P" --match "DEFAULT_COLUMN" --resolution "已修：parse.mbt 新增 strip_spreads（CR-001/N4），展开按 schema 默认值补齐；由 T07（改写后）与 L14 钉住，02 屏从 0 盒变 9 盒"
python3 scripts/关闭问题.py "$P" --match "画布溢出" --resolution "已修：Row 内 Text 改取内在宽度（字数×字号，夹 [20,可用宽]），emit 收显式尺寸；由 L13、L15 钉住（08_profile 1008→360 宽）"
python3 scripts/关闭问题.py "$P" --match "cobertura" --resolution "已处置：在 .csiv/cov.sh 里给 basename 补 probe/lumen-moon/ 前缀后再算 cΔ，产出 c=0.7402；口径写进规格卡 M0-B §六"
python3 scripts/关闭问题.py "$P" --match "Array<T>" --resolution "已修：layout.mbt 全量改 Array[T]；编译错误 [3002] 由 moon test 全绿钉住（37/37）"
python3 scripts/关闭问题.py "$P" --match "enable-coverage" --resolution "已处置：改用 --enable-coverage 双横线，生成 .csiv/coverage.xml 并据此算 cΔ；命令写进 cov.sh 可复现"
echo "--- 复盘 ---"
rm -f "$P/.csiv/复盘报告-M0-B.md"
python3 scripts/事后复盘.py "$P" --skill "$SK" --task-id M0-B --level M 2>&1 | tail -2
