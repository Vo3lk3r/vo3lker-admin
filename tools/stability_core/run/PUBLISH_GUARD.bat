@echo off
setlocal EnableExtensions
cd /d "%~dp0"

for %%I in ("%CD%\..\..\..") do set "REPO=%%~fI"
set "PY=%REPO%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

set "REPORT_SRC=%REPO%\reports\publish_guard"
set "DESK=C:\Users\volke\Desktop\Info für GPT\publish_guard"

"%PY%" "%REPO%\tools\publish_guard.py" --repo "%REPO%"
set "RC=%ERRORLEVEL%"

if not exist "%DESK%" mkdir "%DESK%" >nul 2>&1
if exist "%REPORT_SRC%\PUBLISH_INVENTORY.txt" copy /Y "%REPORT_SRC%\PUBLISH_INVENTORY.txt" "%DESK%\" >nul 2>&1
if exist "%REPORT_SRC%\BLOCKED_DOCS.md" copy /Y "%REPORT_SRC%\BLOCKED_DOCS.md" "%DESK%\" >nul 2>&1
if exist "%REPORT_SRC%\CONTEXT_USED.json" copy /Y "%REPORT_SRC%\CONTEXT_USED.json" "%DESK%\" >nul 2>&1
if exist "%REPORT_SRC%\PUBLISH_GUARD_DONE.md" copy /Y "%REPORT_SRC%\PUBLISH_GUARD_DONE.md" "%DESK%\" >nul 2>&1

exit /b %RC%
