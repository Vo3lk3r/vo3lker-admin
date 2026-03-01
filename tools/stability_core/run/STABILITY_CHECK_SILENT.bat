@echo off
setlocal EnableExtensions

set "REPO=C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
set "TOOL=%REPO%\tools\stability_core"
set "DESK=C:\Users\volke\Desktop\Info für GPT\stability_core"
set "DESK_OUTFILE=%DESK%\AUTOSTART_STABILITY_CHECK_OUTPUT.txt"
set "REPO_REPORT_DIR=%REPO%\reports\stability_core"
set "REPO_OUTFILE=%REPO_REPORT_DIR%\AUTOSTART_STABILITY_CHECK_OUTPUT.txt"

if not exist "%REPO_REPORT_DIR%" mkdir "%REPO_REPORT_DIR%"
if not exist "%DESK%" mkdir "%DESK%" >nul 2>&1

cd /d "%TOOL%"
set "PYTHONPATH=%TOOL%;%PYTHONPATH%"

set "PY=%REPO%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

call "%PY%" "%TOOL%\scripts\stability_guard.py" --repo "%REPO%" --config "tools/stability_core/config/stability_config.json" --mode check > "%REPO_OUTFILE%" 2>&1
copy /Y "%REPO_OUTFILE%" "%DESK_OUTFILE%" >nul 2>&1

findstr /R /C:"RESULT:[ ][ ]*PASS" "%REPO_OUTFILE%" >nul 2>&1
if %ERRORLEVEL%==0 (
  exit /b 0
)

exit /b 1