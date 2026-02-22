param(
    [string]$OutFile = "RELEASE_STATE_DE.md",
    [switch]$Quiet,
    [switch]$SkipRefreshTaskCheck
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$checkScript = Join-Path $PSScriptRoot "check_all_tasks.ps1"
if (-not (Test-Path $checkScript)) {
    throw "check_all_tasks.ps1 nicht gefunden."
}

if (-not $SkipRefreshTaskCheck) {
    & $checkScript -AsJson -JsonOutFile "logs\task_check_latest.json" -StatusOutFile "logs\overall_status.txt" | Out-Null
}

$json = Get-Content -Raw "logs\task_check_latest.json" | ConvertFrom-Json
$overall = (Get-Content -Raw "logs\overall_status.txt").Trim()
$now = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$verify = $null
if (Test-Path "logs\verify_latest.json") {
    try {
        $verify = Get-Content -Raw "logs\verify_latest.json" | ConvertFrom-Json
    } catch {
        $verify = $null
    }
}

$lines = @()
$lines += "# RELEASE STATE (v1.2)"
$lines += ""
$lines += "Stand: $now"
$lines += "overall_scope: $($json.overall_scope)"
$lines += "overall_status: $overall"
$lines += "generated_at: $($json.generated_at)"
$lines += "scheduler_healthy: $($json.scheduler_healthy)"
if ($json.scheduler_reason) {
    $lines += "scheduler_reason: $($json.scheduler_reason)"
}
if ($verify) {
    $lines += "verify_generated_at: $($verify.generated_at)"
    $lines += "verify_overall_gate: $($verify.overall_gate)"
    $lines += "verify_failed_steps: $($verify.failed_steps)"
    $lines += "verify_unexpected_failed_steps: $($verify.unexpected_failed_steps)"
    $lines += "verify_planned_exit_code: $($verify.planned_exit_code)"
    $lines += "verify_include_ops_snapshot: $($verify.include_ops_snapshot)"
    $lines += "verify_lock_max_minutes: $($verify.lock_max_minutes)"
    $lines += "verify_force_unlock: $($verify.force_unlock)"
}
$lines += ""
$lines += "## Aktive Task-Landschaft"
foreach ($t in $json.tasks) {
    $lines += "- $($t.TaskName) | Critical=$($t.Critical) | Found=$($t.Found) | LastResult=$($t.LastResult) | NextRun=$($t.NextRun)"
}
$lines += ""
$lines += "## Betriebsbefehle"
$lines += '1. Tagescheck: `powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1`'
$lines += '2. One-shot Lauf: `powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tasks_once.ps1`'
$lines += '3. Recovery: `powershell -ExecutionPolicy Bypass -File .\scripts\install_all_tasks.ps1`'
$lines += '4. Badge: `powershell -ExecutionPolicy Bypass -File .\scripts\print_status_badge.ps1`'
$lines += ""
$lines += "## Wichtige Artefakte"
$lines += '- `START_HERE_DE.md`'
$lines += '- `docs/OPERATIONS_QUICKSTART_DE.md`'
$lines += '- `CHANGELOG_DE.md`'
$lines += '- `logs/task_check_latest.json`'
$lines += '- `logs/overall_status.txt`'
$lines += '- `logs/verify_latest.md`'
$lines += '- `logs/verify_latest.json`'
$lines += '- `logs/ops_summary_latest.json`'
$lines += '- `logs/scheduler_doctor_latest.md`'
$lines += '- `logs/ops_health_snapshot_latest.md`'
$lines += '- `logs/alerts_latest.md`'
$lines += '- `logs/status_badge_latest.txt`'
$lines += '- `logs/status_board_latest.md`'
$lines += '- `logs/scheduler_matrix_latest.md`'
$lines += '- `logs/schedule_vs_runtime_latest.md`'
$lines += ""
$lines += "## Hinweis"
$lines += '- Kernbewertung ist `critical_tasks_only`.'
$lines += '- `Alert Guard` und `Status Badge` sind Folge-Tasks und beeinflussen `overall_status` nicht.'
if ($null -ne $json.scheduler_healthy -and -not $json.scheduler_healthy) {
    $lines += '- Scheduler ist aktuell nicht verfuegbar: erst Scheduler-Diagnose ausfuehren.'
    $lines += '- Diagnose: `powershell -ExecutionPolicy Bypass -File .\scripts\doctor_scheduler.ps1`'
}

$lines -join [Environment]::NewLine | Set-Content -Encoding UTF8 -Path $OutFile
if (-not $Quiet) {
    Write-Host "Release-State Snapshot geschrieben: $OutFile"
}
