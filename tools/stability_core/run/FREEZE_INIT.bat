@echo off
setlocal
cd /d "%~dp0.."

for %%I in ("%CD%\..\..") do set "REPO=%%~fI"
set "PY=%REPO%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

"%PY%" -m scripts.stability_guard --repo "%REPO%" --config "tools/stability_core/config/stability_config.json" --mode init
pause