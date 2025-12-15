@echo off
cd /d %~dp0
powershell -NoProfile -ExecutionPolicy Bypass -File ".\RUN_PDF.ps1"
pause
