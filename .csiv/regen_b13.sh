#!/bin/bash
set -u
cd /d/forMoonbit365/LumenUI/probe/lumen-moon
moon build --target native --release >/dev/null 2>&1
moon build --target js --release >/dev/null 2>&1
mkdir -p ../../assets/render
for n in 1 2 3 4 5 6 7 8; do
  ./_build/native/release/build/cmd/main/main.exe layout $n > /tmp/lay_$n.json
  python - "$n" <<'PY'
import json, sys, shutil, pathlib
n = int(sys.argv[1])
d = json.load(open('/tmp/lay_%d.json' % n, encoding='utf-8'))
p = pathlib.Path('/d/forMoonbit365/LumenUI/assets/render/layout_%02d_%s.json' % (n, d['screen'].split('_', 1)[1]))
p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
print(p.name, d['nodes'], 'boxes')
PY
done
cp _build/js/release/build/cmd/api/api.js ../../assets/render/lumen_api.js
cd /d/forMoonbit365/LumenUI
node tools/check_api.mjs | tail -4
python tools/paint_layout.py assets/render/layout_*.json --sheet assets/render/contact_sheet.png 2>&1 | tail -3
