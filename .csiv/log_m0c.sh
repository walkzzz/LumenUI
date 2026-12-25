#!/bin/bash
set -u
SK="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
cd "$SK"
export CSIV_FOUND_AT=pre-release

python3 scripts/记录问题.py "$P" major LAYOUT "Row 的自动高度算成了子宽累加，03_detail 被撑到 360x968" project "浏览器首屏截图发现 03_detail 高度 968；sizeof 的 Row 分支 acc 累加的是 cw 不是 ch；已修，L18 钉住"
python3 scripts/记录问题.py "$P" minor LAYOUT "Dialog 子内容从内容区顶部开始，按钮压住标题文字" project "Canvas 截图里 确认删除？ 与 取消/删除 重叠；已加 title_h_of 占位 30，L19 钉住"
python3 scripts/记录问题.py "$P" minor TOOLS "内置浏览器标签页 viewport=0x0，screenshot 报 BUA page viewport unavailable" project "已改用 Chrome --headless=new --screenshot 取证，画面真实且可复现"

python3 scripts/关闭问题.py "$P" --match "Row 的自动高度" --resolution "已修：sizeof 的 Row 分支改为 max(child h)+2pad+title_h；由 L18（Row 自动高度取最高子节点）钉住，03_detail 968→466"
python3 scripts/关闭问题.py "$P" --match "Dialog 子内容" --resolution "已修：新增 title_h_of，Dialog 有标题时内容区下移 30；由 L19 钉住，05_dialog 标题不再被按钮压住"
python3 scripts/关闭问题.py "$P" --match "viewport=0x0" --resolution "已处置：取证改用 Chrome --headless=new --screenshot，命令写入 M0-C 段与 README，可复现"

echo "--- retro ---"
rm -f "$P/.csiv/复盘报告-M0-B.md"
python3 scripts/事后复盘.py "$P" --skill "$SK" --task-id M0-B --level M 2>&1 | tail -1
