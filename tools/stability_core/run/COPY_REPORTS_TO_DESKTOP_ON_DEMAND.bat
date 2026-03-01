@echo off
setlocal EnableExtensions

set "REPO=C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
set "SRC=%REPO%\reports\stability_core"
set "DESK=C:\Users\volke\Desktop\Info für GPT\stability_core"
set "LOG=%SRC%\DESKTOP_COPY_ON_DEMAND_LOG.txt"

echo ============================ > "%LOG%"
echo DESKTOP COPY ON DEMAND       >> "%LOG%"
echo Time: %date% %time%          >> "%LOG%"
echo Src:  %SRC%                  >> "%LOG%"
echo Desk: %DESK%                 >> "%LOG%"
echo ============================ >> "%LOG%"
echo. >> "%LOG%"

if not exist "%DESK%" mkdir "%DESK%" >> "%LOG%" 2>&1

echo [1] Copy *.md + *.txt >> "%LOG%"
xcopy /Y "%SRC%\*.md" "%DESK%\" >> "%LOG%" 2>&1
xcopy /Y "%SRC%\*.txt" "%DESK%\" >> "%LOG%" 2>&1

echo. >> "%LOG%"
echo [2] Copy desktop_mirror selftest report (if present) >> "%LOG%"
if exist "%SRC%\desktop_mirror\AUTOSTART_SELFTEST_REPORT.txt" (
  if not exist "%DESK%\desktop_mirror" mkdir "%DESK%\desktop_mirror" >> "%LOG%" 2>&1
  copy /Y "%SRC%\desktop_mirror\AUTOSTART_SELFTEST_REPORT.txt" "%DESK%\desktop_mirror\" >> "%LOG%" 2>&1
) else (
  echo missing: %SRC%\desktop_mirror\AUTOSTART_SELFTEST_REPORT.txt >> "%LOG%"
)

echo. >> "%LOG%"
echo Done. Log: %LOG% >> "%LOG%"
echo DONE. See log: %LOG%
REM --- Summary (one-line) ---
set "COPY_STATUS=OK"
set "COPY_REASON=OK"

REM If desktop folder still missing -> warn
if not exist "%DESK%" (
  set "COPY_STATUS=WARN"
  set "COPY_REASON=DESKTOP_MISSING"
)

REM Detect AccessDenied from log text (DE/EN)
findstr /I /C:"Zugriff verweigert" /C:"Access is denied" "%LOG%" >nul 2>&1
if %errorlevel%==0 (
  set "COPY_STATUS=WARN"
  set "COPY_REASON=ACCESS_DENIED_DESKTOP"
)

REM If no access-denied but log indicates generic errors -> warn
if "%COPY_STATUS%"=="OK" (
  findstr /I /C:"Fehler" /C:"error" "%LOG%" >nul 2>&1
  if %errorlevel%==0 (
    set "COPY_STATUS=WARN"
    set "COPY_REASON=UNKNOWN_COPY_ERROR"
  )
)

echo.>> "%LOG%"
echo SUMMARY: CopyStatus=%COPY_STATUS% Reason=%COPY_REASON% >> "%LOG%"
pause