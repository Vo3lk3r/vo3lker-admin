\
@echo off
setlocal
cd /d "%~dp0"

python doc_sync_engine.py --apply
pause
