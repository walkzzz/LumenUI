#!/bin/bash
set -u
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
python3 "$S/scripts/事后复盘.py" "$P" --skill "$S" --task-id M0D --level M > /tmp/re_m0d.txt 2>&1
echo "rc=$?"
head -c 1500 /tmp/re_m0d.txt
echo
ls -la "$P/.csiv" | grep -i 复盘
