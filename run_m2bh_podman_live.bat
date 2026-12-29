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
  echo [MISSING] podman.exe not found. Run run_m2bh_podman_setup.bat first.
  pause
  exit /b 9
)
set LUMEN_BROWSER=podman
if /i not "%PODMAN%"=="podman" set LUMEN_PODMAN=%PODMAN%
set IMAGE=%LUMEN_OBSCURA_IMAGE%
if not defined IMAGE set IMAGE=docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d
set LUMEN_OBSCURA_IMAGE=%IMAGE%
echo ============================================================
echo  M2-BH Podman live: virtual rendering in container (no frontend)
echo  LUMEN_BROWSER=podman  PODMAN=%PODMAN%
echo  IMAGE=%IMAGE%
echo ============================================================
echo Checking Podman machine...
%PODMAN% info >nul 2>nul
if errorlevel 1 (
  echo Podman machine not ready; trying podman machine start...
  %PODMAN% machine start
  %PODMAN% info >nul 2>nul
  if errorlevel 1 (
    echo [FAIL] Podman machine is not running. Run run_m2bh_podman_setup.bat first.
    pause
    exit /b 8
  )
)
echo Checking image %IMAGE% ...
%PODMAN% image exists %IMAGE% >nul 2>nul
if errorlevel 1 (
  echo Image not found locally; pulling ^(may take several minutes^)...
  %PODMAN% pull %IMAGE%
  if errorlevel 1 (
    echo [FAIL] podman pull failed. Check network/registry mirror, then rerun setup bat.
    pause
    exit /b 7
  )
)
echo Smoke test: %PODMAN% run --rm %IMAGE% --version
%PODMAN% run --rm %IMAGE% --version
if errorlevel 1 (
  echo [FAIL] container smoke test failed.
  pause
  exit /b 6
)
echo.
python -u tools\check_obscura.py > .csiv\_check_obscura_out.txt 2>&1
set RC=%ERRORLEVEL%
type .csiv\_check_obscura_out.txt
if not "%RC%"=="0" (
  echo [FAIL] check_obscura adapter checks failed ^(log: .csiv\_check_obscura_out.txt^).
  pause
  exit /b %RC%
)
echo.
echo === Real container canvas pixel collection (check_paint, A' dual-track) ===
python -u tools\obscura_live_check.py
set RC=%ERRORLEVEL%
if not "%RC%"=="0" (
  echo.
  echo [NOT-GREEN] A' Podman/Obscura track rc=%RC% -- log: .csiv\_obscura_live_out.txt
  echo Expected: TOTAL 154, red 0, skip 12 ^(all canvas-text-gap^).
  pause
  exit /b %RC%
)
echo.
echo === Acceptance screenshot via Podman container ===
python -u .csiv\_shot_bh.py
set RC2=%ERRORLEVEL%
if not "%RC2%"=="0" (
  echo [FAIL] _shot_bh.py rc=%RC2%
  pause
  exit /b %RC2%
)
echo.
echo [OK] Podman container virtual rendering passed check_paint + screenshot.
pause
exit /b 0
