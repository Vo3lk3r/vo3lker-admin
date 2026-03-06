@echo off
setlocal
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_control_center_ux_refresh.ps1" %*
exit /b %ERRORLEVEL%
