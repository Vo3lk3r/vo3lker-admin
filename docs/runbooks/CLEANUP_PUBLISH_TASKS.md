# Cleanup Publish Tasks

## Ziel
Lokale Task-Scheduler-Installation fuer:
1. Temp-Artefakt-Cleanup
2. Taeglichen Publish-Status-Check
3. Taegliches Local-State-Backup

## Install
```powershell
pwsh ./scripts/install_cleanup_publish_tasks.ps1
```

## Uninstall
```powershell
pwsh ./scripts/uninstall_cleanup_publish_tasks.ps1
```

## Manuell testen
```powershell
pwsh ./scripts/cleanup_publish_status.ps1
pwsh ./scripts/finalize_cleanup_publish.ps1
```

## Einheitlicher Einstieg
```powershell
pwsh ./scripts/ops_cleanup_publish.ps1 -Mode status
pwsh ./scripts/ops_cleanup_publish.ps1 -Mode refresh-report
pwsh ./scripts/ops_cleanup_publish.ps1 -Mode install-tasks
pwsh ./scripts/ops_cleanup_publish.ps1 -Mode finalize
```
