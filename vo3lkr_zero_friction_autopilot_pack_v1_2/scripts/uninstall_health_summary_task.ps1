param(
    [string]$TaskName = "VO3LK3R ZeroFriction Health Summary v1.2"
)

$ErrorActionPreference = "Stop"

Write-Host "Entferne Task: $TaskName"
schtasks /Delete /TN "$TaskName" /F | Out-Host

Write-Host "Task entfernt."
