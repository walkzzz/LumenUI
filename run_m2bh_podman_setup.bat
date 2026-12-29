@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo  M2-BH Podman setup: pull Obscura image + smoke test
echo  (virtual rendering in a Podman container; no frontend browser)
echo ============================================================
set PODMAN=%LUMEN_PODMAN%
if not defined PODMAN (
  where podman >nul 2>nul
  if not errorlevel 1 set PODMAN=podman
)
if not defined PODMAN if exist "C:\Program Files\RedHat\Podman\podman.exe" set PODMAN=C:\Program Files\RedHat\Podman\podman.exe
if not defined PODMAN if exist "C:\Program Files\Podman\podman.exe" set PODMAN=C:\Program Files\Podman\podman.exe
if not defined PODMAN if exist "%LOCALAPPDATA%\Programs\Podman\podman.exe" set PODMAN=%LOCALAPPDATA%\Programs\Podman\podman.exe
if not defined PODMAN if exist "%ProgramFiles%\Podman Desktop\resources\podman.exe" set PODMAN=%ProgramFiles%\Podman Desktop\resources\podman.exe
if not defined PODMAN (
  echo [MISSING] podman.exe not found.
  echo Install Podman Desktop or Podman CLI first ^(Windows x64 needs WSL2^):
  echo   winget install -e --id RedHat.Podman-Desktop
  echo   or winget install -e --id Podman.CLI
  echo   or https://podman-desktop.io/downloads/windows
  echo After install, reopen this window and run this bat again.
  echo If podman is installed elsewhere, run: set LUMEN_PODMAN=^<full path to podman.exe^>
  pause
  exit /b 9
)
echo Using podman: %PODMAN%
%PODMAN% --version
if errorlevel 1 (
  echo [FAIL] podman --version failed.
  pause
  exit /b 8
)
echo Starting Podman machine (init if needed)...
%PODMAN% machine start
if errorlevel 1 (
  echo podman machine start failed; trying podman machine init...
  %PODMAN% machine init
  %PODMAN% machine start
)
echo Pulling Obscura image (docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d)...
%PODMAN% pull docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d
if errorlevel 1 (
  echo [FAIL] podman pull failed. Check network/proxy, then rerun this bat.
  pause
  exit /b 7
)
echo Smoke test: image --version
%PODMAN% run --rm docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d --version
if errorlevel 1 (
  echo [FAIL] image smoke test failed.
  pause
  exit /b 6
)
echo.
echo [OK] Podman + Obscura image ready.
echo Next: run run_m2bh_podman_live.bat (real container check_paint + screenshot),
echo then run_m2bh_finish.bat (full finish, forces LUMEN_BROWSER=podman).
pause
exit /b 0
