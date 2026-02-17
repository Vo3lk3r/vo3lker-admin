# Docker + Scheduler Runbook

## Ziel
Docker Desktop und Windows Tasks fuer Autopilot stabil und reproduzierbar betreiben.

## Baseline Checks
1. `docker --version`
2. `docker compose version`
3. `pwsh ./tools/docker_desktop_doctor.ps1 -IncludeComposePs`
4. `pwsh ./tools/docker_compose_lint.ps1`

## Geplante Health Jobs
- `VO3LK3R\\Autopilot\\Docker_Health_6h_Lite`
- `VO3LK3R\\Autopilot\\Docker_Health_Daily_Full`

## Recovery
1. Watchdog:
   - `pwsh ./tools/autopilot_watchdog.ps1 -Remediate`
2. Backup:
   - `pwsh ./tools/docker_volume_backup.ps1 -Volume <name> -OutDir output/autopilot/docker_backups`
3. Restore:
   - `pwsh ./tools/docker_volume_restore.ps1 -Archive <file> -Volume <name>`

## DoD
- `docker_desktop_doctor.json` status ok/warn only
- geplanter 6h Job liefert neue Dateien in `output/autopilot/docker_health/`
- letzter Restore Drill dokumentiert
