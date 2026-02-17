$ErrorActionPreference = 'Stop'
pwsh "$PSScriptRoot/autopilot_backup_restore_drill.ps1" -DryRun -OutJson "output/autopilot/backup_restore_drill.json" -OutMd "output/autopilot/backup_restore_drill.md"
