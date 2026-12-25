$ErrorActionPreference = "Stop"
cd D:\forMoonbit365\LumenUI\probe\lumen-moon
moon build --target native --release 2>&1 | Out-Null
moon build --target js --release 2>&1 | Out-Null

$exe = "_build\native\release\build\cmd\main\main.exe"
for ($n = 1; $n -le 8; $n++) {
  $raw = & $exe layout $n
  $obj = ($raw | Out-String | ConvertFrom-Json)
  $name = $obj.screen
  $file = "D:\forMoonbit365\LumenUI\assets\render\layout_" + ("{0:00}" -f $n) + "_" + ($name -replace "^0\d_", "") + ".json"
  $obj | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $file -Encoding utf8
  Write-Output ("{0}: nodes={1}" -f (Split-Path $file -Leaf), $obj.nodes)
}

Copy-Item "_build\js\release\build\cmd\api\api.js" "D:\forMoonbit365\LumenUI\assets\render\lumen_api.js" -Force
node _build\js\release\build\cmd\web\web.js > D:\forMoonbit365\LumenUI\.csiv\js_screens.txt
cd D:\forMoonbit365\LumenUI
python tools\build_viewer.py 2>&1 | Select-Object -Last 3
node tools\check_api.mjs | Select-Object -Last 5
python tools\check_pages.py | Select-Object -Last 1
python tools\paint_layout.py assets\render\layout_*.json --sheet assets\render\contact_sheet.png 2>&1 | Select-Object -Last 3