param(
    [string]$TaskName = "VO3LK3R_SkillDashboard_Daily",
    [string]$RunAt = "07:30"
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$runner = Join-Path $PSScriptRoot "run_skill_dashboard_daily.ps1"

if (-not (Test-Path $runner)) {
    throw "Runner script missing: $runner"
}

$tr = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$runner`""

# Replace existing task if present
schtasks /Delete /TN $TaskName /F | Out-Null

schtasks /Create /SC DAILY /TN $TaskName /TR $tr /ST $RunAt /F | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "schtasks create failed with exit code $LASTEXITCODE"
}

$q = schtasks /Query /TN $TaskName /V /FO LIST
if ($LASTEXITCODE -ne 0) {
    throw "schtasks query failed with exit code $LASTEXITCODE"
}

$q
