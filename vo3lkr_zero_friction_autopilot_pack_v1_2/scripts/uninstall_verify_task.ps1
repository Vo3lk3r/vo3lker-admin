param(
    [string]$TaskName = "VO3LK3R ZeroFriction Verify-All v1.2"
)

$ErrorActionPreference = "Stop"

schtasks /Delete /TN "$TaskName" /F | Out-Host
Write-Host "Task entfernt: $TaskName"
