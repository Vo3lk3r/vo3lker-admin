param(
    [switch]$IncludeOpsSnapshot,
    [int]$LockMaxMinutes = 30,
    [switch]$ForceUnlock
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

Write-Host "Verify-All startet..."

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

$lockFile = "logs\verify_all.lock"
if (Test-Path $lockFile) {
    $lockItem = Get-Item $lockFile
    $age = (Get-Date) - $lockItem.LastWriteTime
    if ($age.TotalMinutes -lt $LockMaxMinutes -and -not $ForceUnlock) {
        $lockInfo = (Get-Content -Raw $lockFile -ErrorAction SilentlyContinue).Trim()
        if (-not $lockInfo) { $lockInfo = "unbekannt" }
        Write-Host "Abbruch: verify_all bereits aktiv (Lock vorhanden)."
        Write-Host "Lock-Info: $lockInfo"
        Write-Host "Nächste Schritte:"
        Write-Host "1) Warten bis laufender Verify-Lauf beendet ist."
        Write-Host "2) Optional: verify_all mit -ForceUnlock starten."
        exit 2
    }
    if ($ForceUnlock) {
        Write-Host "Hinweis: vorhandenes Lock wird per -ForceUnlock uebersteuert."
    }
    Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
}
$lockPayload = "pid=$PID; start=$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Set-Content -Encoding UTF8 -Path $lockFile -Value $lockPayload

$finalExitCode = 1
try {
function Invoke-Step {
    param(
        [string]$Name,
        [scriptblock]$Action
    )
    $global:LASTEXITCODE = 0
    $ok = $true
    try {
        & $Action
        $ok = $?
    } catch {
        $ok = $false
    }

    $code = 0
    if (-not $ok) {
        if ($LASTEXITCODE -ne 0) {
            $code = [int]$LASTEXITCODE
        } else {
            $code = 1
        }
    }

    return [pscustomobject]@{
        Step = $Name
        ExitCode = $code
        Ok = ($code -eq 0)
    }
}

function Assert-LastExitZero {
    param([string]$StepName)
    if ($LASTEXITCODE -ne 0) {
        throw "Step failed (${StepName}) with exit code $LASTEXITCODE"
    }
}

$stepResults = @()
$stepResults += Invoke-Step -Name "check_all_tasks" -Action {
    & (Join-Path $PSScriptRoot "check_all_tasks.ps1") -AsJson -JsonOutFile "logs\task_check_latest.json" -StatusOutFile "logs\overall_status.txt" | Out-Null
    Assert-LastExitZero -StepName "check_all_tasks"
}
$stepResults += Invoke-Step -Name "doctor_scheduler" -Action {
    & (Join-Path $PSScriptRoot "doctor_scheduler.ps1") -Quiet | Out-Null
    Assert-LastExitZero -StepName "doctor_scheduler"
}
$stepResults += Invoke-Step -Name "doctor_all" -Action {
    & (Join-Path $PSScriptRoot "doctor_all.ps1") -Quiet -SkipRefreshTaskCheck | Out-Null
    Assert-LastExitZero -StepName "doctor_all"
}
$stepResults += Invoke-Step -Name "release_state" -Action {
    & (Join-Path $PSScriptRoot "run_release_state_snapshot.ps1") -Quiet -SkipRefreshTaskCheck | Out-Null
    Assert-LastExitZero -StepName "release_state"
}
$stepResults += Invoke-Step -Name "status_board" -Action {
    & (Join-Path $PSScriptRoot "write_status_board.ps1") -Quiet -SkipRefreshTaskCheck | Out-Null
    Assert-LastExitZero -StepName "status_board"
}
$stepResults += Invoke-Step -Name "scheduler_matrix" -Action {
    & (Join-Path $PSScriptRoot "export_scheduler_matrix.ps1") -Quiet | Out-Null
    Assert-LastExitZero -StepName "scheduler_matrix"
}
$stepResults += Invoke-Step -Name "schedule_vs_runtime" -Action {
    & (Join-Path $PSScriptRoot "export_schedule_vs_runtime.ps1") -Quiet | Out-Null
    Assert-LastExitZero -StepName "schedule_vs_runtime"
}
if ($IncludeOpsSnapshot) {
    $stepResults += Invoke-Step -Name "ops_health_snapshot" -Action {
        & (Join-Path $PSScriptRoot "run_ops_health_snapshot.ps1") -Quiet | Out-Null
        Assert-LastExitZero -StepName "ops_health_snapshot"
    }
}
$stepResults += Invoke-Step -Name "ops_summary" -Action {
    & (Join-Path $PSScriptRoot "build_ops_summary.ps1") -Quiet | Out-Null
    Assert-LastExitZero -StepName "ops_summary"
}

$overall = if (Test-Path "logs\overall_status.txt") {
    (Get-Content -Raw "logs\overall_status.txt").Trim()
} else {
    "UNKNOWN"
}

$now = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
$failedSteps = @($stepResults | Where-Object { -not $_.Ok })
$overallGateOk = ($overall -eq "GRUEN")
$overallGate = if ($overallGateOk) { "PASS" } else { "FAIL" }

$schedulerDown = $false
$schedulerReason = ""
if (Test-Path "logs\task_check_latest.json") {
    try {
        $taskCheck = Get-Content -Raw "logs\task_check_latest.json" | ConvertFrom-Json
        if ($null -ne $taskCheck.scheduler_healthy -and -not $taskCheck.scheduler_healthy) {
            $schedulerDown = $true
            $schedulerReason = "$($taskCheck.scheduler_reason)"
        }
    } catch {
        $schedulerDown = $false
        $schedulerReason = ""
    }
}

$expectedFailedStepNames = @()
if ($schedulerDown) {
    $expectedFailedStepNames = @("doctor_scheduler", "doctor_all", "scheduler_matrix", "schedule_vs_runtime")
}
$unexpectedFailedSteps = @($failedSteps | Where-Object { $expectedFailedStepNames -notcontains $_.Step })

$verifyPayload = [pscustomobject]@{
    generated_at = $now
    overall = $overall
    overall_gate = $overallGate
    overall_gate_ok = $overallGateOk
    planned_exit_code = if ($overall -eq "GRUEN") { 0 } else { 1 }
    include_ops_snapshot = [bool]$IncludeOpsSnapshot
    lock_file = $lockFile
    lock_max_minutes = $LockMaxMinutes
    force_unlock = [bool]$ForceUnlock
    lock_payload = $lockPayload
    scheduler_down = $schedulerDown
    scheduler_reason = $schedulerReason
    failed_steps = $failedSteps.Count
    unexpected_failed_steps = $unexpectedFailedSteps.Count
    expected_failed_steps = $expectedFailedStepNames
    steps = $stepResults
}
$verifyPayload | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 -Path "logs\verify_latest.json"

$lines = @()
$lines += "# Verify-All Report (v1.2)"
$lines += ""
$lines += "Zeit: $now"
$lines += "Overall: $overall"
$lines += "Overall-Gate: $overallGate"
$lines += "Fehlerhafte Schritte: $($failedSteps.Count)"
$lines += "Unerwartete Fehler: $($unexpectedFailedSteps.Count)"
if ($schedulerDown) {
    $lines += "Scheduler-Blocker: JA ($schedulerReason)"
}
$lines += ""
$lines += "## Schritte"
foreach ($r in $stepResults) {
    $state = if ($r.Ok) { "OK" } else { "FEHLER" }
    $suffix = ""
    if ((-not $r.Ok) -and ($expectedFailedStepNames -contains $r.Step)) {
        $suffix = " [erwartet bei Scheduler-Ausfall]"
    }
    $lines += "- $($r.Step): $state (ExitCode=$($r.ExitCode))$suffix"
}
$lines += ""
$lines += "## Nächste Schritte"
if ($overall -eq "GRUEN") {
    $lines += "1. Kein Eingriff erforderlich."
} else {
    if ($schedulerDown) {
        $lines += "1. doctor_scheduler.ps1 ausfuehren."
        $lines += "2. Scheduler-Zugriff reparieren."
        $lines += "3. Danach verify_all.ps1 erneut ausfuehren."
    } else {
        $lines += "1. check_all_tasks.ps1 ausfuehren."
        $lines += "2. doctor_scheduler.ps1 ausfuehren."
        $lines += "3. Bei verfuegbarem Scheduler: run_all_tasks_once.ps1."
    }
}
$lines -join [Environment]::NewLine | Set-Content -Encoding UTF8 -Path "logs\verify_latest.md"

# Summary nach finalem Verify-Write erneut aktualisieren.
& (Join-Path $PSScriptRoot "build_ops_summary.ps1") -Quiet | Out-Null
Assert-LastExitZero -StepName "ops_summary_final"

# Release-State nach Verify-Write erneut aktualisieren (konsistenter verify_generated_at).
& (Join-Path $PSScriptRoot "run_release_state_snapshot.ps1") -Quiet -SkipRefreshTaskCheck | Out-Null
Assert-LastExitZero -StepName "release_state_final"

# Board nach Verify-Report erneut schreiben, damit verify-Stempel konsistent ist.
& (Join-Path $PSScriptRoot "write_status_board.ps1") -SkipRefreshTaskCheck -Quiet | Out-Null
Assert-LastExitZero -StepName "status_board_final"

Write-Host "Verify-All abgeschlossen. Overall=$overall"

if ($overall -eq "GRUEN") {
    $finalExitCode = 0
} else {
    $finalExitCode = 1
}
}
finally {
    Remove-Item $lockFile -Force -ErrorAction SilentlyContinue
}

exit $finalExitCode
