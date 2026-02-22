param(
    [string]$StateFile = "logs\autowork_window.json",
    [string]$TaskName = "VO3LK3R ZeroFriction AutoWork 12h v1.2"
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot
. (Join-Path $PSScriptRoot "scheduler_guard.ps1")

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

function Write-AutoworkLog {
    param([string]$Message)
    $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
    Add-Content -Encoding UTF8 -Path "logs\autowork_12h.log" -Value $line
}

if (-not (Test-Path $StateFile)) {
    Write-AutoworkLog "Kein StateFile gefunden. Zyklus beendet."
    exit 0
}

if (-not (Assert-SchedulerAccessible -Operation "AutoWork-Zyklus")) {
    Write-AutoworkLog "Scheduler nicht verfuegbar. Zyklus abgebrochen."
    exit 1
}

$state = Get-Content -Raw $StateFile | ConvertFrom-Json
$now = Get-Date
$end = Get-Date $state.end_time

if ($now -ge $end) {
    Write-AutoworkLog "12h-Fenster beendet. Task wird entfernt."
    try {
        schtasks /Delete /TN "$TaskName" /F | Out-Null
    } catch {
        Write-AutoworkLog "Task konnte nicht automatisch entfernt werden."
    }
    exit 0
}

Write-AutoworkLog "Zyklus startet."

& (Join-Path $PSScriptRoot "check_all_tasks.ps1") -AsJson -JsonOutFile "logs\task_check_latest.json" -StatusOutFile "logs\overall_status.txt" | Out-Null
& (Join-Path $PSScriptRoot "run_ops_health_snapshot.ps1") | Out-Null
& (Join-Path $PSScriptRoot "run_alert_guard.ps1") | Out-Null
$badge = & (Join-Path $PSScriptRoot "print_status_badge.ps1")

$overall = if (Test-Path "logs\overall_status.txt") { (Get-Content -Raw "logs\overall_status.txt").Trim() } else { "UNKNOWN" }
$latest = @(
    "# AutoWork Zyklus",
    "",
    "Zeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')",
    "Fenster-Ende: $($state.end_time)",
    "Overall: $overall",
    "Badge: $badge"
) -join [Environment]::NewLine
$latest | Set-Content -Encoding UTF8 -Path "logs\autowork_latest.md"

Write-AutoworkLog "Zyklus fertig. Overall=$overall"
exit 0
