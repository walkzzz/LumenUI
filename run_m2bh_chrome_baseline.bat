@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUNBUFFERED=1
set LUMEN_BROWSER=chrome
set LUMEN_OBSCURA=
set LUMEN_PODMAN=
python -u tools\check_paint.py > .csiv\_chrome_baseline_out.txt 2>&1
set RC=%ERRORLEVEL%
echo === default Chrome baseline check_paint rc=%RC% ===
findstr /b /c:"TOTAL " /c:"[FAIL] " /c:"[SKIP] " .csiv\_chrome_baseline_out.txt
echo (full log: .csiv\_chrome_baseline_out.txt)
pause
exit /b %RC%
