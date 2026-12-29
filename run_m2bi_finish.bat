@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUNBUFFERED=1
echo ============================================================
echo  M2-BI finish: hover state (contract 1.42.0)
echo  Live output below (also saved to .csiv\_finish_bi.log)
echo  Takes about 12-18 minutes. DO NOT close this window.
echo  Run ONLY ONE window (a second copy will refuse with [LOCKED]).
echo ============================================================
python -u .csiv\_finish_bi.py
set RC=%ERRORLEVEL%
echo.
echo exit code: %RC%
if not "%RC%"=="0" (
  echo FAILED - please send the tail of .csiv\_finish_bi.log to the assistant.
) else (
  echo ALL DONE - M2-BI committed and pushed.
)
pause
exit /b %RC%
