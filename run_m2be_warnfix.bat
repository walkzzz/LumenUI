@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUNBUFFERED=1
echo ============================================================
echo  M2-BE warnfix: #export_name migration + zero-warning build
echo  Live output below (also saved to .csiv\_finish_warnfix.log)
echo  Takes about 3-6 minutes. DO NOT close this window.
echo  Run ONLY ONE window (a second copy will refuse with [LOCKED]).
echo ============================================================
python -u .csiv\_finish_warnfix.py
set RC=%ERRORLEVEL%
echo.
echo exit code: %RC%
if not "%RC%"=="0" (
  echo FAILED - please send the tail of .csiv\_finish_warnfix.log to the assistant.
) else (
  echo ALL DONE - warnfix committed and pushed.
)
pause
exit /b %RC%
