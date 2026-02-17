\
@echo off
setlocal
set PACK_ROOT=%~dp0
cd /d "%PACK_ROOT%"
if not exist "config\paths.json" (echo [ERROR] config\paths.json missing.& pause & exit /b 1)
if not exist "config\agents.json" (copy /y "config\agents.example.json" "config\agents.json" >nul)
python tools\supervisor_firewall.py --mode standard
pause
