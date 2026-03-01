@echo off
setlocal
set SCRIPT_DIR=%~dp0
pwsh -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%CODEX_SESSION_RUNNER.ps1" %*
exit /b %ERRORLEVEL%
