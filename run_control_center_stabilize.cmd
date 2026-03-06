@echo off
setlocal
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_control_center_stabilize.ps1" %*
exit /b %ERRORLEVEL%
