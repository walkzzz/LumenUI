# 重新落盘全部屏的 native 布局（含 vis/clip/ph）。
# 屏数不写死：layout <n> 越界会回 {"error":...}，以此为准停住——
# 写死 1..10 在加第 11 屏时会静默漏掉一屏（门禁只会报「屏数变少」而不报原因）。
$ErrorActionPreference = 'Stop'
$root = 'D:\forMoonbit365\LumenUI'
$exe = Join-Path $root 'probe\lumen-moon\_build\native\release\build\cmd\main\main.exe'
if (-not (Test-Path $exe)) { throw "no exe: $exe" }

$n = 0
for ($i = 1; ; $i++) {
  $out = & $exe layout $i 2>$null
  if ($LASTEXITCODE -ne 0) { throw "layout $i rc=$LASTEXITCODE" }
  $json = ($out | Out-String).Trim()
  $obj = $json | ConvertFrom-Json
  if ($obj.error) { break }
  $file = 'layout_{0}.json' -f $obj.screen
  $path = Join-Path $root ("assets\render\" + $file)
  [System.IO.File]::WriteAllText($path, $json + "`n", (New-Object System.Text.UTF8Encoding($false)))
  $vis = ($obj.boxes | Where-Object { $_.vis -eq $false }).Count
  $ph = ($obj.boxes | Where-Object { $_.ph -eq $true }).Count
  "$file  boxes=$($obj.boxes.Count)  vis=false=$vis  ph=$ph"
  $n = $n + 1
}
if ($n -lt 10) { throw "只落盘了 $n 屏，少于 10 屏" }
"total screens: $n"
