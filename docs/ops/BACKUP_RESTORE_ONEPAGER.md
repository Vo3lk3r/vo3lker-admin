# Backup/Restore One-Pager

## Zweck
Schnelle Wiederherstellung kritischer Volumes ohne Produktionsstillstand.

## Minimalablauf
1. Volume Backup
```powershell
pwsh ./tools/docker_volume_backup.ps1 -Volume vo3lkr-setup-check_redis_data -OutDir output/autopilot/docker_backups
```
2. Restore Drill (dry run)
```powershell
pwsh ./tools/autopilot_backup_restore_drill.ps1 -DryRun -OutJson output/autopilot/backup_restore_drill.json -OutMd output/autopilot/backup_restore_drill.md
```
3. Restore (wenn noetig)
```powershell
pwsh ./tools/docker_volume_restore.ps1 -Archive <backup.tgz> -Volume vo3lkr-setup-check_redis_data
```

## Erfolgsnachweise
- `output/autopilot/backup_restore_drill.json`
- `output/autopilot/backup_restore_drill.md`
- letzter Backup-Archivname + Zeitstempel

## Empfehlung
Woechentlicher Drill + monatlicher realer Restore-Test in separater Test-Volume.
