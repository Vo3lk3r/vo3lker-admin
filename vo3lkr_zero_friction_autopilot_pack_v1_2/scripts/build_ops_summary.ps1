param(
    [string]$OutFile = "logs\ops_summary_latest.json",
    [switch]$Quiet
)

$ErrorActionPreference = "Stop"

$packRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $packRoot

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Force -Path "logs" | Out-Null
}

function Read-JsonSafe {
    param([string]$Path)
    if (-not (Test-Path $Path)) { return $null }
    try {
        return Get-Content -Raw $Path | ConvertFrom-Json
    } catch {
        return $null
    }
}

function File-TimeOrNull {
    param([string]$Path)
    if (-not (Test-Path $Path)) { return $null }
    return (Get-Item $Path).LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
}

function Parse-DateSafe {
    param([string]$Value)
    if (-not $Value) { return $null }
    try {
        return [datetime]::ParseExact($Value, "yyyy-MM-dd HH:mm:ss", $null)
    } catch {
        return $null
    }
}

$taskCheck = Read-JsonSafe "logs\task_check_latest.json"
$verify = Read-JsonSafe "logs\verify_latest.json"

$overall = if (Test-Path "logs\overall_status.txt") {
    (Get-Content -Raw "logs\overall_status.txt").Trim()
} else {
    "UNKNOWN"
}

$verifyGenerated = if ($verify) { "$($verify.generated_at)" } else { $null }
$verifyLatestJsonTime = File-TimeOrNull "logs\verify_latest.json"
$dtVerifyGenerated = Parse-DateSafe $verifyGenerated
$dtVerifyFile = Parse-DateSafe $verifyLatestJsonTime

$verifyTimestampConsistent = $null
$verifyTimestampDeltaSeconds = $null
if ($dtVerifyGenerated -and $dtVerifyFile) {
    $verifyTimestampDeltaSeconds = [int][math]::Abs((New-TimeSpan -Start $dtVerifyGenerated -End $dtVerifyFile).TotalSeconds)
    $verifyTimestampConsistent = ($verifyTimestampDeltaSeconds -le 2)
}

$summary = [pscustomobject]@{
    generated_at = (Get-Date -Format "yyyy-MM-dd HH:mm:ss")
    overall = $overall
    task_check = [pscustomobject]@{
        generated_at = if ($taskCheck) { $taskCheck.generated_at } else { $null }
        overall_scope = if ($taskCheck) { $taskCheck.overall_scope } else { $null }
        overall_status = if ($taskCheck) { $taskCheck.overall_status } else { $null }
        scheduler_healthy = if ($taskCheck) { $taskCheck.scheduler_healthy } else { $null }
        scheduler_reason = if ($taskCheck) { $taskCheck.scheduler_reason } else { $null }
    }
    verify = [pscustomobject]@{
        generated_at = if ($verify) { $verify.generated_at } else { $null }
        overall_gate = if ($verify) { $verify.overall_gate } else { $null }
        failed_steps = if ($verify) { $verify.failed_steps } else { $null }
        unexpected_failed_steps = if ($verify) { $verify.unexpected_failed_steps } else { $null }
        timestamp_consistent = $verifyTimestampConsistent
        timestamp_delta_seconds = $verifyTimestampDeltaSeconds
    }
    artifacts = [pscustomobject]@{
        doctor_latest = File-TimeOrNull "logs\doctor_latest.md"
        scheduler_doctor_latest = File-TimeOrNull "logs\scheduler_doctor_latest.md"
        status_board_latest = File-TimeOrNull "logs\status_board_latest.md"
        release_state = File-TimeOrNull "RELEASE_STATE_DE.md"
        verify_latest_md = File-TimeOrNull "logs\verify_latest.md"
        verify_latest_json = File-TimeOrNull "logs\verify_latest.json"
        scheduler_matrix_latest = File-TimeOrNull "logs\scheduler_matrix_latest.md"
        schedule_vs_runtime_latest = File-TimeOrNull "logs\schedule_vs_runtime_latest.md"
    }
}

$summary | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 -Path $OutFile
if (-not $Quiet) {
    Write-Host "OPS-Summary geschrieben: $OutFile"
}
exit 0
