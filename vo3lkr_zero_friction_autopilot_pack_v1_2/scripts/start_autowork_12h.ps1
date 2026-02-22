param(
    [string]$TaskName = "VO3LK3R ZeroFriction AutoWork 12h v1.2",
    [int]$IntervalMinutes = 60
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot
. (Join-Path $PSScriptRoot "scheduler_guard.ps1")

if (-not (Assert-SchedulerAccessible -Operation "AutoWork-Start")) {
    exit 1
}

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$start = Get-Date
$end = $start.AddHours(12)
$state = [pscustomobject]@{
    start_time = $start.ToString("yyyy-MM-dd HH:mm:ss")
    end_time = $end.ToString("yyyy-MM-dd HH:mm:ss")
    interval_minutes = $IntervalMinutes
    task_name = $TaskName
}
$state | ConvertTo-Json | Set-Content -Encoding UTF8 -Path "logs\autowork_window.json"

$scriptPath = Resolve-Path (Join-Path $PSScriptRoot "run_autowork_cycle.ps1")
$action = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`""

schtasks /Create /TN "$TaskName" /TR "$action" /SC MINUTE /MO $IntervalMinutes /F | Out-Host
schtasks /Run /TN "$TaskName" | Out-Host

Write-Host "AutoWork 12h gestartet."
Write-Host "Start: $($state.start_time)"
Write-Host "Ende:  $($state.end_time)"
Write-Host "Intervall: alle $IntervalMinutes Minuten"
Write-Host "Nächste Schritte:"
Write-Host "1) Status: powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1"
Write-Host "2) Log: Get-Content .\logs\autowork_12h.log -Tail 50"
