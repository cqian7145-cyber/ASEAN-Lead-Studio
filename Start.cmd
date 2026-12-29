@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1
if not errorlevel 1 (
  python -c "import sys;sys.exit(sys.version_info<(3,10))" >nul 2>&1
  if not errorlevel 1 (
    python server.py
    if errorlevel 1 pause
    exit /b
  )
)
where py >nul 2>&1
if not errorlevel 1 (
  py -3 server.py
  if errorlevel 1 pause
  exit /b
)
echo Python 3.10 or newer is required. See README.md.
pause
