@echo off
setlocal

set "REPO=C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
set "TOOL=%REPO%\tools\stability_core"
set "TASKNAME=VO3LK3R__STABILITY_CHECK__ON_LOGON"
set "STATE=%TOOL%\state\autostart_state.json"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "LNK=%STARTUP%\VO3LK3R_StabilityCheck.lnk"

REM Remove task
schtasks /Query /TN "%TASKNAME%" >nul 2>&1
if %errorlevel%==0 schtasks /Delete /TN "%TASKNAME%" /F >nul

REM Remove startup link
if exist "%LNK%" del "%LNK%" >nul 2>&1

REM Remove HKCU Run key
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "VO3LK3R_StabilityCheck" /f >nul 2>&1

REM Remove state
if exist "%STATE%" del "%STATE%" >nul 2>&1

echo OK: Removed autostart (all methods attempted).
pause
