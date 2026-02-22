param()

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "scheduler_guard.ps1")

if (-not (Assert-SchedulerAccessible -Operation "Task-Start (run_all_tasks_once)")) {
    exit 1
}

$tasks = @(
    "VO3LK3R ZeroFriction Status v1.2",
    "VO3LK3R ZeroFriction Snapshot v1.2",
    "VO3LK3R ZeroFriction Health Summary v1.2",
    "VO3LK3R ZeroFriction OPS Snapshot v1.2",
    "VO3LK3R ZeroFriction Alert Guard v1.2",
    "VO3LK3R ZeroFriction Status Badge v1.2",
    "VO3LK3R ZeroFriction Release State v1.2",
    "VO3LK3R ZeroFriction Doctor v1.2",
    "VO3LK3R ZeroFriction Verify-All v1.2",
    "VO3LK3R ZeroFriction Status Board v1.2",
    "VO3LK3R ZeroFriction OPS Status Line v1.2"
)

foreach ($task in $tasks) {
    Write-Host "Starte: $task"
    schtasks /Run /TN "$task" | Out-Host
}

Write-Host "Warte auf Ausführung..."
Start-Sleep -Seconds 4

Write-Host "Prüfe Gesamtstatus..."
& (Join-Path $PSScriptRoot "check_all_tasks.ps1")
