param(
    [string]$TaskName = "VO3LK3R ZeroFriction OPS Status Line v1.2"
)

$ErrorActionPreference = "Stop"

Write-Host "Entferne Task: $TaskName"
schtasks /Delete /TN "$TaskName" /F | Out-Host
Write-Host "Task entfernt."
