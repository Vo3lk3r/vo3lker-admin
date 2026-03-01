param(
    [string]$CleanupTaskName = "TempArtifactCleanup",
    [string]$StatusTaskName = "CleanupPublishStatusDaily"
)

$ErrorActionPreference = "Continue"

& "C:\Windows\System32\schtasks.exe" /Delete /TN $StatusTaskName /F | Out-Null
& "C:\Windows\System32\schtasks.exe" /Delete /TN $CleanupTaskName /F | Out-Null

Write-Host "Removed tasks (if present): $CleanupTaskName, $StatusTaskName"
