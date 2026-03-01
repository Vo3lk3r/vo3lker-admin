param(
    [string]$CleanupTaskName = "TempArtifactCleanup",
    [string]$StatusTaskName = "CleanupPublishStatusDaily",
    [string]$BackupTaskName = "LocalStateBackupDaily",
    [string]$CleanupTime = "03:30",
    [string]$StatusTime = "04:00",
    [string]$BackupTime = "04:30"
)

$ErrorActionPreference = "Stop"

$repo = (& git rev-parse --show-toplevel).Trim()
if (-not $repo) { throw "Kein Git-Repository erkannt." }

$cleanupScript = Join-Path $repo "tools\cleanup_temp_artifacts.ps1"
$statusScript = Join-Path $repo "scripts\cleanup_publish_status.ps1"
$backupScript = Join-Path $repo "scripts\backup_local_state.ps1"

if (-not (Test-Path -LiteralPath $cleanupScript)) { throw "Fehlt: $cleanupScript" }
if (-not (Test-Path -LiteralPath $statusScript)) { throw "Fehlt: $statusScript" }
if (-not (Test-Path -LiteralPath $backupScript)) { throw "Fehlt: $backupScript" }

$cleanupTr = "pwsh -NoProfile -ExecutionPolicy Bypass -File `"$cleanupScript`" -Mode cleanup -WriteLocalExclude"
$statusTr = "pwsh -NoProfile -ExecutionPolicy Bypass -File `"$statusScript`""
$backupTr = "pwsh -NoProfile -ExecutionPolicy Bypass -File `"$backupScript`" -KeepLatest 20"

& "C:\Windows\System32\schtasks.exe" /Create /SC DAILY /TN $CleanupTaskName /TR $cleanupTr /ST $CleanupTime /F | Out-Null
& "C:\Windows\System32\schtasks.exe" /Create /SC DAILY /TN $StatusTaskName /TR $statusTr /ST $StatusTime /F | Out-Null
& "C:\Windows\System32\schtasks.exe" /Create /SC DAILY /TN $BackupTaskName /TR $backupTr /ST $BackupTime /F | Out-Null

Write-Host "Installed tasks:"
& "C:\Windows\System32\schtasks.exe" /Query /TN $CleanupTaskName /V /FO LIST | Select-String "Aufgabenname|Nächste Laufzeit|Status"
& "C:\Windows\System32\schtasks.exe" /Query /TN $StatusTaskName /V /FO LIST | Select-String "Aufgabenname|Nächste Laufzeit|Status"
& "C:\Windows\System32\schtasks.exe" /Query /TN $BackupTaskName /V /FO LIST | Select-String "Aufgabenname|Nächste Laufzeit|Status"
