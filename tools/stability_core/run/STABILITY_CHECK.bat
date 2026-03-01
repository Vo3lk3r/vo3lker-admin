@echo off
setlocal
set "AUTOSTART_OUT=C:\Users\volke\Desktop\Info für GPT\stability_core\AUTOSTART_STABILITY_CHECK_OUTPUT.txt"
set "AUTOSTART_DIR=C:\Users\volke\Desktop\Info für GPT\stability_core"
if /I "%~1"=="__inner" goto RUNNER
if not exist "%AUTOSTART_DIR%" mkdir "%AUTOSTART_DIR%"
cmd /c ""%~f0" __inner > "%AUTOSTART_OUT%" 2>&1"
exit /b %ERRORLEVEL%

:RUNNER
cd /d "%~dp0.."

for %%I in ("%CD%\..\..") do set "REPO=%%~fI"
set "PY=%REPO%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

"%PY%" -m scripts.stability_guard --repo "%REPO%" --config "tools/stability_core/config/stability_config.json" --mode check
set RC=%ERRORLEVEL%

set "DEST=C:\Users\volke\Desktop\Info für GPT"
if not exist "%DEST%" mkdir "%DEST%"
if exist "%REPO%\reports\local_24x7" xcopy /E /I /Y "%REPO%\reports\local_24x7" "%DEST%\local_24x7_reports" >nul

exit /b %RC%

