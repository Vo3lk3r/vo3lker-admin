@echo off
setlocal EnableExtensions

set "REPO=C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
set "TOOL=%REPO%\tools\stability_core"
set "DESK=C:\Users\volke\Desktop\Info für GPT\stability_core"
set "DESK_OUTFILE=%DESK%\AUTOSTART_STABILITY_CHECK_OUTPUT.txt"
set "REPO_OUTFILE=%REPO%\reports\stability_core\AUTOSTART_STABILITY_CHECK_OUTPUT.txt"
set "OUTFILE="
set "STATE=%TOOL%\state\autostart_state.json"
set "RPT_REPO=%REPO%\reports\stability_core\AUTOSTART_SELFTEST_REPORT.txt"
set "RPT_DESK=%DESK%\AUTOSTART_SELFTEST_REPORT.txt"
set "MIRROR_FALLBACK=%REPO%\reports\stability_core\desktop_mirror"
set "RPT_FALLBACK=%MIRROR_FALLBACK%\AUTOSTART_SELFTEST_REPORT.txt"
set "MIRROR_SYNC=SKIP"
set "MIRROR_REASON=NOT_RUN"
set "MIRROR_PATH_USED=%RPT_DESK%"

REM --- SYNC_ID (timestamp independent mirror proof) ---
set "SYNC_ID=%date%_%time%"
set "SYNC_ID=%SYNC_ID: =_%"
set "SYNC_ID=%SYNC_ID::=-%"
set "SYNC_ID=%SYNC_ID:.=-%"
set "SYNC_ID=%SYNC_ID:/=-%"

set "FINAL_RC=1"

if not exist "%DESK%" mkdir "%DESK%" >nul 2>&1
if not exist "%REPO%\reports\stability_core" mkdir "%REPO%\reports\stability_core"

echo ============================ > "%RPT_REPO%"
echo VO3LK3R AUTOSTART SELFTEST   >> "%RPT_REPO%"
echo ============================ >> "%RPT_REPO%"
echo Time: %date% %time%          >> "%RPT_REPO%"
echo SYNC_ID=%SYNC_ID%            >> "%RPT_REPO%"
echo Repo: %REPO%                 >> "%RPT_REPO%"
echo Tool: %TOOL%                 >> "%RPT_REPO%"
echo.                             >> "%RPT_REPO%"

echo [0] Autostart state... >> "%RPT_REPO%"
if exist "%STATE%" (
  type "%STATE%" >> "%RPT_REPO%"
) else (
  echo MISSING: %STATE% >> "%RPT_REPO%"
)
echo. >> "%RPT_REPO%"

echo [1] Run Silent Stability Check... >> "%RPT_REPO%"
call "%TOOL%\run\STABILITY_CHECK_SILENT.bat"
set "RUN_RC=%ERRORLEVEL%"
echo Silent runner exit code: %RUN_RC% >> "%RPT_REPO%"
echo. >> "%RPT_REPO%"

echo [2] Resolve output artifact... >> "%RPT_REPO%"
if exist "%REPO_OUTFILE%" (
  set "OUTFILE=%REPO_OUTFILE%"
  echo OK: using REPO output ^(authoritative^) >> "%RPT_REPO%"
) else if exist "%DESK_OUTFILE%" (
  set "OUTFILE=%DESK_OUTFILE%"
  echo WARN: repo output unavailable, using DESKTOP output >> "%RPT_REPO%"
) else (
  echo FAIL: Missing output files ^(repo+desktop^) >> "%RPT_REPO%"
  goto FINALIZE
)
for %%A in ("%OUTFILE%") do echo OK: %%~fA size=%%~zA bytes modified=%%~tA >> "%RPT_REPO%"
echo. >> "%RPT_REPO%"

echo [3] Validate RESULT: PASS in output... >> "%RPT_REPO%"
findstr /R /C:"RESULT:[ ][ ]*PASS" "%OUTFILE%" >nul 2>&1
if %ERRORLEVEL%==0 (
  echo OK: RESULT PASS found >> "%RPT_REPO%"
  if "%RUN_RC%"=="0" set "FINAL_RC=0"
) else (
  echo FAIL: RESULT PASS not found ^(check OUTFILE^) >> "%RPT_REPO%"
)
echo. >> "%RPT_REPO%"

if not "%FINAL_RC%"=="0" (
  echo [3b] Diagnostic tail ^(last 50 lines^)... >> "%RPT_REPO%"
  powershell -NoProfile -Command "if(Test-Path('%OUTFILE%')){Get-Content -Path '%OUTFILE%' -Tail 50}" >> "%RPT_REPO%" 2>&1
  echo. >> "%RPT_REPO%"
)

echo [4] Autostart Status... >> "%RPT_REPO%"
call "%TOOL%\run\AUTOSTART_STATUS.bat" >> "%RPT_REPO%" 2>&1
echo. >> "%RPT_REPO%"

echo [5] Artifacts... >> "%RPT_REPO%"
echo OUTFILE_DESKTOP=%DESK_OUTFILE% >> "%RPT_REPO%"
echo OUTFILE_REPO=%REPO_OUTFILE% >> "%RPT_REPO%"
echo OUTFILE_USED=%OUTFILE% >> "%RPT_REPO%"
echo REPORT_REPO=%RPT_REPO% >> "%RPT_REPO%"
echo REPORT_DESKTOP=%RPT_DESK% >> "%RPT_REPO%"

:FINALIZE
set "FINAL_RES=FAIL"
if "%FINAL_RC%"=="0" set "FINAL_RES=PASS"

REM --- Mirror proof by SYNC_ID (Desktop best-effort with fallback) ---
if not exist "%MIRROR_FALLBACK%" mkdir "%MIRROR_FALLBACK%"

copy /Y "%RPT_REPO%" "%RPT_DESK%" >nul 2>&1
if not %errorlevel%==0 (
  set "MIRROR_SYNC=SKIP"
  set "MIRROR_REASON=ACCESS_DENIED_DESKTOP"
  set "MIRROR_PATH_USED=%RPT_FALLBACK%"
  copy /Y "%RPT_REPO%" "%RPT_FALLBACK%" >nul 2>&1
  if exist "%RPT_FALLBACK%" (
    echo SYNC_ID=%SYNC_ID%>> "%RPT_FALLBACK%"
  ) else (
    set "MIRROR_SYNC=WARN"
    set "MIRROR_REASON=FALLBACK_WRITE_FAILED"
    set "MIRROR_PATH_USED=%RPT_REPO%"
  )
) else (
  set "MIRROR_PATH_USED=%RPT_DESK%"
  echo SYNC_ID=%SYNC_ID%>> "%RPT_DESK%"
  findstr /C:"SYNC_ID=%SYNC_ID%" "%RPT_DESK%" >nul 2>&1
  if not %errorlevel%==0 (
    set "MIRROR_SYNC=WARN"
    set "MIRROR_REASON=SYNC_ID_MISMATCH"
  ) else (
    set "MIRROR_SYNC=OK"
    set "MIRROR_REASON=OK"
  )
)

echo MIRROR_SYNC=%MIRROR_SYNC% >> "%RPT_REPO%"
echo MIRROR_SYNC_REASON=%MIRROR_REASON% >> "%RPT_REPO%"
echo MIRROR_PATH_USED=%MIRROR_PATH_USED% >> "%RPT_REPO%"

set "SELFTEST_STATE_DIR=%TOOL%\state"
set "SELFTEST_STATE_FILE=%SELFTEST_STATE_DIR%\selftest_last.json"
if not exist "%SELFTEST_STATE_DIR%" mkdir "%SELFTEST_STATE_DIR%"
powershell -NoProfile -Command "$obj=[ordered]@{time=(Get-Date).ToString('yyyy-MM-dd HH:mm:ss');result='%FINAL_RES%';exitcode=%FINAL_RC%;repo_report='%RPT_REPO%';desktop_report='%RPT_DESK%';mirror_sync='%MIRROR_SYNC%';mirror_reason='%MIRROR_REASON%';mirror_path_used='%MIRROR_PATH_USED%'}; $enc=New-Object System.Text.UTF8Encoding($false); [System.IO.File]::WriteAllText('%SELFTEST_STATE_FILE%',($obj | ConvertTo-Json -Compress),$enc)"

echo Report (repo): %RPT_REPO%
echo Report (desk): %RPT_DESK%
exit /b %FINAL_RC%