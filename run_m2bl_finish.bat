@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUNBUFFERED=1
echo ============================================================
echo  M2-BL finish: Divider.color / Icon.color (contract 1.44.0)
echo  Live output below (also saved to .csiv\_finish_bl.log)
echo  Takes about 10-15 minutes. DO NOT close this window.
echo  Run ONLY ONE window (a second copy will refuse with [LOCKED]).
echo ============================================================
python -u .csiv\_finish_bl.py
set RC=%ERRORLEVEL%
echo.
echo exit code: %RC%
if not "%RC%"=="0" (
  echo FAILED - please send the tail of .csiv\_finish_bl.log to the assistant.
) else (
  echo ALL DONE - M2-BL committed and pushed.
)
pause
exit /b %RC%
