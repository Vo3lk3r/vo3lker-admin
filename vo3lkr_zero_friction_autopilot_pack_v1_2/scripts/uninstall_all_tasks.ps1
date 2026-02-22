param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $root
. (Join-Path $PSScriptRoot "scheduler_guard.ps1")

Write-Host "Entferne alle ZeroFriction v1.2 Tasks..."
if (-not (Assert-SchedulerAccessible -Operation "Task-Entfernung")) {
    exit 1
}

& (Join-Path $PSScriptRoot "uninstall_alert_guard_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_status_badge_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_release_state_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_doctor_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_verify_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_status_board_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_ops_status_line_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_ops_health_snapshot_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_health_summary_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_snapshot_task.ps1")
& (Join-Path $PSScriptRoot "uninstall_status_task.ps1")

Write-Host "Alle Tasks entfernt."
