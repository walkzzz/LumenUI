@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUNBUFFERED=1
echo ============================================================
echo  M2-BK finish: mtest integration (contract 1.43.0 unchanged)
echo  Live output below (also saved to .csiv\_finish_bk.log)
echo  Takes about 15-20 minutes. DO NOT close this window.
echo  Run ONLY ONE window (a second copy will refuse with [LOCKED]).
echo ============================================================
python -u .csiv\_finish_bk.py
set RC=%ERRORLEVEL%
echo.
echo exit code: %RC%
if not "%RC%"=="0" (
  echo FAILED - please send the tail of .csiv\_finish_bk.log to the assistant.
) else (
  echo ALL DONE - M2-BK committed and pushed.
)
pause
exit /b %RC%
