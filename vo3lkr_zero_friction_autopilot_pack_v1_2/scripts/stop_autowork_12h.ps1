param(
    [string]$TaskName = "VO3LK3R ZeroFriction AutoWork 12h v1.2"
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot
. (Join-Path $PSScriptRoot "scheduler_guard.ps1")

if (Test-Path "logs\autowork_window.json") {
    Remove-Item "logs\autowork_window.json" -Force
}

if (-not (Assert-SchedulerAccessible -Operation "AutoWork-Stop")) {
    Write-Host "Hinweis: autowork_window.json wurde bereits entfernt."
    exit 1
}

schtasks /Delete /TN "$TaskName" /F | Out-Host

Write-Host "AutoWork 12h gestoppt und Task entfernt."
