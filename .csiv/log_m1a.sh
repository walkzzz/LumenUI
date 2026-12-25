#!/bin/bash
set -u
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
export CSIV_FOUND_AT=pre-release

# 1) 关闭「靠劫持 console.log 取结果」——已由 iife 导出函数取代
python3 "$S/scripts/关闭问题.py" "$P" --match "劫持 console.log" \
  --resolution "M1-A 已给布局核装上导出符号：cmd/api 以 foreign_library + options(link js iife) 导出 lumen_layout/lumen_check/lumen_corpus，页面改调 window.lumen_layout(source)；门禁 tools/check_api.mjs 自动判 8/8 逐字段一致 + 62/63 逐行闸门"

# 2) 新问题：esm 格式在 file:// 下被 CORS 拦（已解决，留档避免下次再踩）
python3 "$S/scripts/记录问题.py" "$P" minor M1-A \
  "js 导出默认 esm 格式在 file:// 下被 CORS 拦，页面无法双击打开" \
  "probe/lumen-moon/cmd/api/moon.pkg" \
  "moon 的 js 导出默认 format=esm，产物尾部是 export{...}；Chrome 对 file:// 的模块脚本按 origin null 做 CORS 拦截，直接双击 live.html 会静默失败。改用 format=iife 后导出为 globalThis.lumen_layout，普通脚本可加载。已在 moon.pkg 固化并写进规格卡第四节。"
python3 "$S/scripts/关闭问题.py" "$P" --match "CORS 拦" \
  --resolution "cmd/api 改用 format=iife（globalThis 导出），live/play 两页复核可 file:// 直开；check_pages.py 增加 lumen_api.js 加载顺序校验"

echo "---- 台账 ----"
python3 - <<'PY'
import json, collections
p = '/d/forMoonbit365/LumenUI/.csiv/issues.jsonl'
items = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
by = {}
for i in items:
    by[i.get('id')] = i
items = list(by.values())
print('total', len(items), dict(collections.Counter(i.get('status', 'open') for i in items)))
for i in items:
    if i.get('status') != 'closed':
        print('OPEN', i.get('severity'), i.get('stage'), (i.get('summary') or '')[:56])
PY
