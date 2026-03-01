@echo off
setlocal EnableExtensions
set "REPO=C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
set "TOOL=%REPO%\tools\stability_core"
set "OUTDIR=C:\Users\volke\Desktop\Info für GPT\stability_core"
set "STATE=%TOOL%\state\autostart_state.json"
set "LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\VO3LK3R_StabilityCheck.lnk"
set "TASK=VO3LK3R__STABILITY_CHECK__ON_LOGON"
set "RUNKEY=HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
set "RUNVAL=VO3LK3R_StabilityCheck"
set "OUTFILE=%OUTDIR%\AUTOSTART_STABILITY_CHECK_OUTPUT.txt"
set "SELFTEST_STATE=%TOOL%\state\selftest_last.json"
set "SELFTEST_REPO=%REPO%\reports\stability_core\AUTOSTART_SELFTEST_REPORT.txt"
set "SELFTEST_DESK=%OUTDIR%\AUTOSTART_SELFTEST_REPORT.txt"
set "PY=%REPO%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
if not exist "%OUTDIR%" mkdir "%OUTDIR%"

echo ============================
echo VO3LK3R AUTOSTART STATUS
echo ============================

echo SELFTEST_LAST_RESULT (authoritative):
"%PY%" -c "import json,os; p=r'%SELFTEST_STATE%'; d=json.load(open(p,'r',encoding='utf-8',errors='ignore')) if os.path.exists(p) else {}; print('SELFTEST_LAST_RESULT=' + str(d.get('result','UNKNOWN')) + ' @ ' + str(d.get('time','UNKNOWN'))); print('MIRROR_SYNC=' + str(d.get('mirror_sync','WARN')) + ' REASON=' + str(d.get('mirror_reason','NO_STATE')) + ' PATH=' + str(d.get('mirror_path_used','-')))"
echo.

echo [1] State (chosen method):
if exist "%STATE%" (
  type "%STATE%"
) else (
  echo MISSING: %STATE%
)
echo.

echo [2] Startup link:
if exist "%LNK%" (
  echo OK: %LNK%
) else (
  echo MISSING: %LNK%
)
echo.

echo [3] Task Scheduler entry (may be blocked):
schtasks /Query /TN "%TASK%" >nul 2>&1
if %errorlevel%==0 (
  echo OK: Task exists: %TASK%
) else (
  echo NOT FOUND or BLOCKED: %TASK% errorlevel=%errorlevel%
)
echo.

echo [4] HKCU Run key:
reg query "%RUNKEY%" /v "%RUNVAL%" >nul 2>&1
if %errorlevel%==0 (
  echo OK: HKCU Run value exists: %RUNVAL%
) else (
  echo NOT SET: %RUNVAL%
)
echo.

echo [5] Output file:
if exist "%OUTFILE%" (
  for %%A in ("%OUTFILE%") do echo OK: %%~fA size=%%~zA bytes modified=%%~tA
) else (
  echo MISSING: %OUTFILE%
)
echo.

echo [6] Selftest last result (state):
if exist "%SELFTEST_STATE%" (
  type "%SELFTEST_STATE%"
) else (
  echo MISSING: %SELFTEST_STATE%
)
echo.


echo Done.