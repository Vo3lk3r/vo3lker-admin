param(
    [string]$CleanupTaskName = "TempArtifactCleanup",
    [string]$StatusTaskName = "CleanupPublishStatusDaily",
    [string]$BackupTaskName = "LocalStateBackupDaily"
)

$ErrorActionPreference = "Continue"

& "C:\Windows\System32\schtasks.exe" /Delete /TN $StatusTaskName /F | Out-Null
& "C:\Windows\System32\schtasks.exe" /Delete /TN $CleanupTaskName /F | Out-Null
& "C:\Windows\System32\schtasks.exe" /Delete /TN $BackupTaskName /F | Out-Null

Write-Host "Removed tasks (if present): $CleanupTaskName, $StatusTaskName, $BackupTaskName"
