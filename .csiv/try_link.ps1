$ErrorActionPreference = "Continue"
cd D:\forMoonbit365\LumenUI\probe\lumen-moon
$cands = @{
  "C1" = 'link(js: { exports: ["lumen_layout"] })'
  "C2" = 'link(js: { "exports": ["lumen_layout"] })'
  "C3" = 'link(js: { exports: [ "lumen_layout" ], format: "esm" })'
}
foreach ($k in @("C1","C2","C3")) {
  $pkg = 'import {' + "`n" + '  "walkzzz/lumen-moon" @lib,' + "`n" + '}' + "`n" + $cands[$k]
  Set-Content cmd\api\moon.pkg $pkg -Encoding utf8
  Write-Output "===== $k ====="
  $out = moon build --target js --release 2>&1
  ($out | Select-Object -First 3) -join " | "
  $js = "_build\js\release\build\cmd\api\api.js"
  if (Test-Path $js) {
    Write-Output ("生成: " + (Get-Item $js).Length + " B")
    (Select-String -Path $js -Pattern "^export |module\.exports" | Select-Object -First 3 | ForEach-Object { $_.Line.Trim() }) -join " ;; "
  }
}
