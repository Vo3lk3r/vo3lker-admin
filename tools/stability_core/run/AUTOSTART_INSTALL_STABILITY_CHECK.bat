@echo off
setlocal

set "REPO=C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
set "TOOL=%REPO%\tools\stability_core"
set "OUTDIR=C:\Users\volke\Desktop\Info für GPT\stability_core"
set "TASKNAME=VO3LK3R__STABILITY_CHECK__ON_LOGON"
set "STATE=%TOOL%\state\autostart_state.json"

if not exist "%OUTDIR%" mkdir "%OUTDIR%"
if not exist "%TOOL%\state" mkdir "%TOOL%\state"

REM --- Method 1: Task Scheduler (best)
schtasks /Query /TN "%TASKNAME%" >nul 2>&1
if %errorlevel%==0 schtasks /Delete /TN "%TASKNAME%" /F >nul

schtasks /Create /TN "%TASKNAME%" /SC ONLOGON /RL LIMITED ^
 /TR "cmd /c \"\"%TOOL%\run\STABILITY_CHECK_SILENT.bat\"\"" ^
 /F > "%OUTDIR%\AUTOSTART_INSTALL_LOG.txt" 2>&1

findstr /i /c:"Zugriff verweigert" "%OUTDIR%\AUTOSTART_INSTALL_LOG.txt" >nul 2>&1
if %errorlevel%==0 goto FALLBACK_STARTUP

REM Task created?
schtasks /Query /TN "%TASKNAME%" >nul 2>&1
if %errorlevel%==0 (
  echo {"method":"schtasks","task":"%TASKNAME%"}> "%STATE%"
  echo OK: Installed via Task Scheduler. Output: %OUTDIR%\AUTOSTART_STABILITY_CHECK_OUTPUT.txt
  pause
  exit /b 0
)

:FALLBACK_STARTUP
REM --- Method 2: Startup folder (no admin)
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "LNK=%STARTUP%\VO3LK3R_StabilityCheck.lnk"

powershell -NoProfile -Command ^
  "$W=New-Object -ComObject WScript.Shell; $S=$W.CreateShortcut('%LNK%'); $S.TargetPath='cmd.exe'; $S.Arguments='/c \"\"%TOOL%\run\STABILITY_CHECK_SILENT.bat\"\"'; $S.WorkingDirectory='%TOOL%'; $S.WindowStyle=7; $S.Save();" ^
  >> "%OUTDIR%\AUTOSTART_INSTALL_LOG.txt" 2>&1

if exist "%LNK%" (
  echo {"method":"startup_link","link":"%LNK%"}> "%STATE%"
  echo OK: Installed via Startup Folder Link. Output: %OUTDIR%\AUTOSTART_STABILITY_CHECK_OUTPUT.txt
  pause
  exit /b 0
)

REM --- Method 3: HKCU Run (last resort)
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "VO3LK3R_StabilityCheck" /t REG_SZ /d "\"%TOOL%\run\STABILITY_CHECK_SILENT.bat\"" /f >> "%OUTDIR%\AUTOSTART_INSTALL_LOG.txt" 2>&1
if %errorlevel%==0 (
  echo {"method":"hkcu_run","value":"VO3LK3R_StabilityCheck"}> "%STATE%"
  echo OK: Installed via HKCU Run Key. Output: %OUTDIR%\AUTOSTART_STABILITY_CHECK_OUTPUT.txt
  pause
  exit /b 0
)

echo FAIL: Could not install autostart by any method. See %OUTDIR%\AUTOSTART_INSTALL_LOG.txt
pause
exit /b 2
