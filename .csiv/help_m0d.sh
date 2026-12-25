#!/bin/bash
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$S/scripts/记录问题.py" --help 2>&1 | head -30
echo "=====关闭====="
python3 "$S/scripts/关闭问题.py" --help 2>&1 | head -20
