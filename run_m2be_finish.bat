@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUNBUFFERED=1
echo ============================================================
echo  M2-BE finish: live output below (also saved to .csiv\_finish_be.log)
echo  Takes about 5-8 minutes. DO NOT close this window.
echo  Run ONLY ONE window (a second copy will refuse with [LOCKED]).
echo  Script v2: strict CAUGHT (needs the [FAIL] M2-BE red line) + single-instance lock.
echo ============================================================
python -u .csiv\_finish_be.py
set RC=%ERRORLEVEL%
echo.
echo exit code: %RC%
if not "%RC%"=="0" (
  echo FAILED - please send the tail of .csiv\_finish_be.log to the assistant.
) else (
  echo ALL DONE - M2-BE finished, committed and pushed.
)
pause
exit /b %RC%
