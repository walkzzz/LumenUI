# 重新落盘 10 屏 native 布局（含 vis/clip）
$ErrorActionPreference = 'Stop'
$root = 'D:\forMoonbit365\LumenUI'
$exe = Join-Path $root 'probe\lumen-moon\_build\native\release\build\cmd\main\main.exe'
if (-not (Test-Path $exe)) { throw "no exe: $exe" }

$names = 1..10 | ForEach-Object {
  $out = & $exe layout $_ 2>$null
  if ($LASTEXITCODE -ne 0) { throw "layout $_ rc=$LASTEXITCODE" }
  $json = ($out | Out-String).Trim()
  $obj = $json | ConvertFrom-Json
  if ($obj.error) { throw "screen $_ error: $json" }
  $obj.screen
}
"names: $($names -join ', ')"

for ($i = 1; $i -le 10; $i++) {
  $out = & $exe layout $i 2>$null
  $json = ($out | Out-String).Trim()
  $obj = $json | ConvertFrom-Json
  $file = 'layout_{1}.json' -f $i, $obj.screen
  $path = Join-Path $root ("assets\render\" + $file)
  [System.IO.File]::WriteAllText($path, $json + "`n", (New-Object System.Text.UTF8Encoding($false)))
  $vis = ($obj.boxes | Where-Object { $_.vis -eq $false }).Count
  "$file  boxes=$($obj.boxes.Count)  vis=false=$vis"
}

