#!/bin/bash
set -u
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
export CSIV_FOUND_AT=pre-release

# 1) 抽绘制层导致离线页白屏（截图逮到，已修）
python3 "$S/scripts/记录问题.py" "$P" minor M0-D \
  "抽出 lumen_canvas.js 后 viewer.html 漏引该脚本，离线页白屏" \
  "assets/render/viewer.html" \
  "D-REG-01：新 viewer.js 依赖 window.LumenCanvas，未定义时 Cannot read properties of undefined 中断脚本，页面只剩标题。moon test 41/41 与 build_viewer.py 8/8 均不报此错，仅截图能发现。已在 viewer.html 于 viewer.js 之前补 <script src=lumen_canvas.js>，重截 8 屏正常。"
python3 "$S/scripts/关闭问题.py" "$P" --match "漏引该脚本" \
  --resolution "viewer.html 补引 lumen_canvas.js 并置于 viewer.js 之前，canvas_8screens.png 复核 8 屏/62 盒/越界 0"

# 2) 页面内取结果的通道是劫持 console.log（非稳定接口）
python3 "$S/scripts/记录问题.py" "$P" minor M0-D \
  "页面内运行靠劫持 console.log 取结果，非稳定接口" \
  "assets/render/live.html" \
  "moon_live.js 是非 ESM 普通脚本、无导出符号，只能靠 console.log 传递 SCREEN 行。若 MoonBit 改 println 落地方式或产物改 ESM，本页失效（但会显式打印「没有产出」，不静默）。长期解：给 cmd/web 加导出符号 + js FFI，属 M1。"

# 3) 覆盖层尺寸未定
python3 "$S/scripts/记录问题.py" "$P" minor M0-D \
  "Dialog 覆盖层尺寸未定：宽撑满全屏、高与画布差 14px" \
  "probe/lumen-moon/layout.mbt" \
  "05_dialog 实测 Dialog 360x122，画布 360x136（背景列高度），底部留白 14px；且无 max-width。属视觉规格缺失，不影响 D1-D5，需在 M1 组件规格里补齐。"
echo "---- 台账现状 ----"
python3 -c "
import json,collections
p='/d/forMoonbit365/LumenUI/.csiv/issues.json'
d=json.load(open(p,encoding='utf-8'))
items=d['issues'] if isinstance(d,dict) and 'issues' in d else d
print('total',len(items))
c=collections.Counter(i.get('status') for i in items)
print(dict(c))
for i in items:
    if i.get('status')!='closed':
        print('OPEN', i.get('id'), i.get('severity'), i.get('summary')[:60])
"
