\
@echo off
setlocal
cd /d "%~dp0.."
python scripts\stability_guard.py --repo "..\.." --config "tools/stability_core/config/stability_config.json" --mode check
pause
