\
@echo off
setlocal
set PACK_ROOT=%~dp0
cd /d "%PACK_ROOT%"
python tools\weekly_report.py
pause
