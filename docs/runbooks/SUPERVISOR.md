# SUPERVISOR

## Purpose
Run local service supervisors in restart loops with log capture and clear failure behavior.

## Start
- `.\scripts\supervisor-telegram.ps1`
- `.\scripts\supervisor-autopilot.ps1`
- `.\scripts\supervisor-dashboard.ps1`

## Stop
- Close the PowerShell window running the supervisor.
- Or stop task instances with:
  - `schtasks /End /TN "VO3LK3R Telegram Supervisor"`
  - `schtasks /End /TN "VO3LK3R Autopilot Supervisor"`

## Troubleshooting
- If a service keeps restarting, inspect the latest log.
- If env is missing, supervisor exits non-zero and logs the missing key.
- If entrypoint is missing, supervisor exits with: `Entrypoint not found. Skipping.`

## Logs
- `logs/supervisor/telegram_YYYYMMDD_HHMMSS.log`
- `logs/supervisor/autopilot_YYYYMMDD_HHMMSS.log`
- `logs/supervisor/dashboard_YYYYMMDD_HHMMSS.log`
- `logs/supervisor/health_report_YYYYMMDD_HHMMSS.txt`
