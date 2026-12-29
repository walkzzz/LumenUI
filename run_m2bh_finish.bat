@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONDONTWRITEBYTECODE=1
set PYTHONUNBUFFERED=1
set PODMAN=%LUMEN_PODMAN%
if not defined PODMAN (
  where podman >nul 2>nul
  if not errorlevel 1 set PODMAN=podman
)
if not defined PODMAN if exist "C:\Program Files\RedHat\Podman\podman.exe" set PODMAN=C:\Program Files\RedHat\Podman\podman.exe
if not defined PODMAN if exist "C:\Program Files\Podman\podman.exe" set PODMAN=C:\Program Files\Podman\podman.exe
if not defined PODMAN if exist "%LOCALAPPDATA%\Programs\Podman\podman.exe" set PODMAN=%LOCALAPPDATA%\Programs\Podman\podman.exe
if not defined PODMAN (
  echo [MISSING] podman.exe not found.
  echo M2-BH finish runs rendering in a Podman container ^(no frontend rendering^).
  echo Run run_m2bh_podman_setup.bat first, then rerun this bat.
  pause
  exit /b 9
)
set LUMEN_BROWSER=podman
if /i not "%PODMAN%"=="podman" set LUMEN_PODMAN=%PODMAN%
echo ============================================================
echo  M2-BH finish: Obscura / Podman container headless rendering
echo  LUMEN_BROWSER=podman  PODMAN=%PODMAN%
echo  Live output below (also saved to .csiv\_finish_bh.log)
echo  Run ONLY ONE window (a second copy will refuse with [LOCKED]).
echo ============================================================
python -u .csiv\_finish_bh.py
set RC=%ERRORLEVEL%
echo.
echo exit code: %RC%
if not "%RC%"=="0" (
  echo FAILED - please send the tail of .csiv\_finish_bh.log to the assistant.
) else (
  echo ALL DONE - M2-BH committed and pushed.
)
pause
exit /b %RC%
