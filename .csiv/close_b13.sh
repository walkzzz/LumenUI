#!/bin/bash
set -u
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
export CSIV_FOUND_AT=pre-release

python3 "$S/scripts/关闭问题.py" "$P" --match "Dialog 覆盖层尺寸" \
  --resolution "CR-002/B13：Dialog 宽=min(父宽,max_width 缺省 320)，在 Stack 内水平+竖直居中；L20 用例钉住（含窄父级反向）；05 屏由 360x122@(0,0) 改为 320x122@(20,7)，moon test 42/42"

echo "---- 未关 ----"
python3 - <<'PY'
import json, collections
d = json.load(open('D:/forMoonbit365/LumenUI/.csiv/issues.json', encoding='utf-8'))
items = d['issues'] if isinstance(d, dict) else d
print('total', len(items), dict(collections.Counter(i.get('status') for i in items)))
for i in items:
    if i.get('status') != 'closed':
        print('OPEN', i.get('id'), i.get('severity'), i.get('stage'), (i.get('summary') or '')[:56])
PY
