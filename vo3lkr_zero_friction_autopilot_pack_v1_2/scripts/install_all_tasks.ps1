param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $root
. (Join-Path $PSScriptRoot "scheduler_guard.ps1")

Write-Host "Installiere alle ZeroFriction v1.2 Tasks..."
if (-not (Assert-SchedulerAccessible -Operation "Task-Installation")) {
    exit 1
}

& (Join-Path $PSScriptRoot "install_status_task.ps1")
& (Join-Path $PSScriptRoot "install_snapshot_task.ps1")
& (Join-Path $PSScriptRoot "install_health_summary_task.ps1")
& (Join-Path $PSScriptRoot "install_ops_health_snapshot_task.ps1")
& (Join-Path $PSScriptRoot "install_alert_guard_task.ps1")
& (Join-Path $PSScriptRoot "install_status_badge_task.ps1")
& (Join-Path $PSScriptRoot "install_release_state_task.ps1")
& (Join-Path $PSScriptRoot "install_doctor_task.ps1")
& (Join-Path $PSScriptRoot "install_verify_task.ps1")
& (Join-Path $PSScriptRoot "install_status_board_task.ps1")
& (Join-Path $PSScriptRoot "install_ops_status_line_task.ps1")

Write-Host "Alle Tasks installiert."
Write-Host "Nächste Schritte:"
Write-Host "1) Testlauf: powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tasks_once.ps1"
Write-Host "2) Check: powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1"
