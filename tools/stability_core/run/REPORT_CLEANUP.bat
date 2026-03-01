@echo off
setlocal EnableExtensions
cd /d "%~dp0"

for %%I in ("%CD%\..\..\..") do set "REPO=%%~fI"
set "TOOL=%REPO%\tools\stability_core"
set "PY=%REPO%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

set "ARGS=%*"

REM Guard: if call starts with --files and value is empty/quote-empty, drop the pair.
if /I "%~1"=="--files" (
  if "%~2"=="" (
    shift
    shift
    set "ARGS=%*"
  ) else if "%~2"=="\"\"" (
    shift
    shift
    set "ARGS=%*"
  ) else if "%~2"=="\"\"\"\"" (
    shift
    shift
    set "ARGS=%*"
  )
)

REM Trim leading spaces
for /f "tokens=* delims= " %%A in ("%ARGS%") do set "ARGS=%%A"

REM Additional guard for cases where shell collapses empty argument
if /I "%ARGS%"=="--files" set "ARGS="
if /I "%ARGS%"=="--files \"\"" set "ARGS="
if /I "%ARGS%"=="--files \"\"\"\"" set "ARGS="
if /I "%ARGS%"=="--files ''" set "ARGS="

"%PY%" "%TOOL%\scripts\report_cleanup.py" --repo "%REPO%" %ARGS%
set "RC=%ERRORLEVEL%"

if %RC%==0 (
  echo REPORT_CLEANUP completed successfully.
) else (
  echo REPORT_CLEANUP completed with errors.
)

exit /b %RC%