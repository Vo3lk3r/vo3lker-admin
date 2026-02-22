param(
    [string]$TaskName = "VO3LK3R ZeroFriction Status Badge v1.2"
)

$ErrorActionPreference = "Stop"

schtasks /Delete /TN "$TaskName" /F | Out-Host
Write-Host "Task entfernt: $TaskName"
