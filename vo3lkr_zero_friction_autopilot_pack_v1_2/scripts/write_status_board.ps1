param(
    [string]$OutFile = "logs\status_board_latest.md",
    [switch]$SkipRefreshTaskCheck,
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

if (-not $SkipRefreshTaskCheck) {
    $checkScript = Join-Path $PSScriptRoot "check_all_tasks.ps1"
    if (Test-Path $checkScript) {
        & $checkScript -AsJson -JsonOutFile "logs\task_check_latest.json" -StatusOutFile "logs\overall_status.txt" | Out-Null
    }
}

$overall = if (Test-Path "logs\overall_status.txt") {
    (Get-Content -Raw "logs\overall_status.txt").Trim()
} else {
    "UNKNOWN"
}

$badge = if (Test-Path "logs\status_badge_latest.txt") {
    (Get-Content -Raw "logs\status_badge_latest.txt").Trim()
} else {
    "[STATUS] UNKNOWN"
}

$jsonSummary = "keine Daten"
$schedulerSummary = "unbekannt"
if (Test-Path "logs\task_check_latest.json") {
    try {
        $json = Get-Content -Raw "logs\task_check_latest.json" | ConvertFrom-Json
        $jsonSummary = "generated_at=$($json.generated_at), scope=$($json.overall_scope), overall=$($json.overall_status)"
        if ($null -ne $json.scheduler_healthy) {
            if ($json.scheduler_healthy) {
                $schedulerSummary = "OK"
            } else {
                $schedulerSummary = "NICHT VERFUEGBAR ($($json.scheduler_reason))"
            }
        }
    } catch {
        $jsonSummary = "task_check_latest.json unlesbar"
        $schedulerSummary = "unlesbar"
    }
}

$verifySummary = "unbekannt"
$verifyLockSummary = "unbekannt"
if (Test-Path "logs\verify_latest.json") {
    try {
        $verify = Get-Content -Raw "logs\verify_latest.json" | ConvertFrom-Json
        $verifySummary = "gate=$($verify.overall_gate), failed_steps=$($verify.failed_steps), unexpected_failed_steps=$($verify.unexpected_failed_steps), generated_at=$($verify.generated_at)"
        $verifyLockSummary = "planned_exit_code=$($verify.planned_exit_code), include_ops_snapshot=$($verify.include_ops_snapshot), lock_max_minutes=$($verify.lock_max_minutes), force_unlock=$($verify.force_unlock)"
    } catch {
        $verifySummary = "verify_latest.json unlesbar"
        $verifyLockSummary = "verify_latest.json unlesbar"
    }
}

$releaseStamp = if (Test-Path "RELEASE_STATE_DE.md") {
    (Get-Item "RELEASE_STATE_DE.md").LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
} else {
    "-"
}

$doctorStamp = if (Test-Path "logs\doctor_latest.md") {
    (Get-Item "logs\doctor_latest.md").LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
} else {
    "-"
}

$verifyStamp = if (Test-Path "logs\verify_latest.md") {
    (Get-Item "logs\verify_latest.md").LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
} else {
    "-"
}

$lines = @()
$lines += "# STATUS BOARD (v1.2)"
$lines += ""
$lines += "Zeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
$lines += "Overall: $overall"
$lines += "Badge: $badge"
$lines += "TaskCheck: $jsonSummary"
$lines += "Scheduler: $schedulerSummary"
$lines += "Verify: $verifySummary"
$lines += "Verify-Lock: $verifyLockSummary"
$lines += ""
$lines += "## Artefakt-Stempel"
$lines += "- RELEASE_STATE_DE.md: $releaseStamp"
$lines += "- logs/doctor_latest.md: $doctorStamp"
$lines += "- logs/verify_latest.md: $verifyStamp"
$lines += ""
$lines += "## Schnellbefehle"
$lines += '- Check: `powershell -ExecutionPolicy Bypass -File .\scripts\check_all_tasks.ps1`'
$lines += '- Verify: `powershell -ExecutionPolicy Bypass -File .\scripts\verify_all.ps1`'
$lines += '- One-shot: `powershell -ExecutionPolicy Bypass -File .\scripts\run_all_tasks_once.ps1`'

$lines -join [Environment]::NewLine | Set-Content -Encoding UTF8 -Path $OutFile
if (-not $Quiet) {
    Write-Host "Status-Board geschrieben: $OutFile"
}
