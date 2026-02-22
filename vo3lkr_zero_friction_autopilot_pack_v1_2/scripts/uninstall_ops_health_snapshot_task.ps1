param(
    [string]$TaskName = "VO3LK3R ZeroFriction OPS Snapshot v1.2"
)

$ErrorActionPreference = "Stop"

schtasks /Delete /TN "$TaskName" /F | Out-Host
Write-Host "Task entfernt: $TaskName"
