# Cleanup Publish Tasks

## Ziel
Lokale Task-Scheduler-Installation fuer:
1. Temp-Artefakt-Cleanup
2. Taeglichen Publish-Status-Check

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
