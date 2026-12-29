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
if not defined PODMAN if exist "%LOCALAPPDATA%\Programs\Podman\podman.exe" set PODMAN=%LOCALAPPDATA%\Programs\Podman\podman.exe
if not defined PODMAN if exist "C:\Program Files\RedHat\Podman\podman.exe" set PODMAN=C:\Program Files\RedHat\Podman\podman.exe
if not defined PODMAN (
  echo [MISSING] podman.exe not found.
  pause
  exit /b 9
)
set LUMEN_BROWSER=podman
if /i not "%PODMAN%"=="podman" set LUMEN_PODMAN=%PODMAN%
set LUMEN_PODMAN_FONT_SRC=/mnt/c/Windows/Fonts
set LUMEN_OBSCURA_WAIT=2
python -u tools\obscura_canvas_probe2.py > .csiv\_canvas_probe2_out.txt 2>&1
set RC=%ERRORLEVEL%
type .csiv\_canvas_probe2_out.txt
echo.
echo exit code: %RC%
pause
exit /b %RC%
