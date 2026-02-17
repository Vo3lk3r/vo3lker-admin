\
@echo off
setlocal
set PACK_ROOT=%~dp0
cd /d "%PACK_ROOT%"
if not exist "config\telegram.json" (
  copy /y "config\telegram.example.json" "config\telegram.json" >nul
  echo [NEXT] Edit config\telegram.json: token/chat_id + change PIN.
)
python tools\telegram_bridge.py
pause
