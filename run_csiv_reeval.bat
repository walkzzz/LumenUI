@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo ============================================================
echo  csiv-runtime re-eval (no --observation: auto uses metrics.json latest.values)
echo  layers: .csiv/layers.json (unit 275 / api 100 / e2e null)
echo ============================================================
pushd "C:\Users\Administrator\.openseek\skills\csiv-runtime"
python -m csiv_runtime ask "这个仓库能不能发" --project "D:\forMoonbit365\LumenUI" --risk b2b --layers ".csiv/layers.json"
set RC=%ERRORLEVEL%
popd
echo.
echo exit code: %RC%
pause
exit /b %RC%
