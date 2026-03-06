@echo off
setlocal
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_control_center_diagnose.ps1" %*
exit /b %ERRORLEVEL%
