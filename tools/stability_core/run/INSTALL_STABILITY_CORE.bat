@echo off
setlocal
cd /d "%~dp0.."

set "REPO=%~dp0..\.."
for %%I in ("%REPO%") do set "REPO=%%~fI"
set "DEST=C:\Users\volke\Desktop\Info für GPT"

if not exist "%REPO%\FREEZE_LIST.md" copy /Y "templates\FREEZE_LIST.md" "%REPO%\FREEZE_LIST.md" >nul
if exist "%REPO%\FREEZE_LIST.md" echo FREEZE_LIST.md ready.

if not exist "%REPO%\SSOT_RULES.md" copy /Y "templates\SSOT_RULES.md" "%REPO%\SSOT_RULES.md" >nul
if exist "%REPO%\SSOT_RULES.md" echo SSOT_RULES.md ready.

if not exist "%DEST%" mkdir "%DEST%"

echo DONE.
pause

