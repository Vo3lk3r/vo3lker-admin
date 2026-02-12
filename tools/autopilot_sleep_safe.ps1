<#
.SYNOPSIS
Sleep-safe autopilot wrapper: QA gate -> soft smoke verify -> productive batch -> morning digest.
#>
[CmdletBinding()]
param(
  [int]$Limit = 1,
  [int]$TimeoutSeconds = 900,
  [switch]$SkipSoftVerify,
  [string]$EnvScript = "output/autopilot/youtube_env.ps1"
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$envPath = Join-Path $RepoRoot $EnvScript
if (Test-Path -LiteralPath $envPath) {
  . $envPath
  Write-Host "[SLEEP-SAFE] Loaded env script: $EnvScript" -ForegroundColor DarkCyan
}
else {
  Write-Host "[SLEEP-SAFE] Env script not found: $EnvScript (continuing without it)" -ForegroundColor Yellow
}

Write-Host "[SLEEP-SAFE] Step 1/4: QA-only gate" -ForegroundColor Cyan
pwsh (Join-Path $RepoRoot "tools/autopilot_master.ps1") -Mode qa-only -TimeoutSeconds $TimeoutSeconds
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (-not $SkipSoftVerify) {
  Write-Host "[SLEEP-SAFE] Step 2/4: Soft smoke verify (non-blocking)" -ForegroundColor Cyan
  try {
    pwsh (Join-Path $RepoRoot "vo3lkr.ps1") verify -Smoke
    $softVerifyExit = $LASTEXITCODE
    if ($softVerifyExit -ne 0) {
      Write-Host "[SLEEP-SAFE] Soft smoke verify failed (exit=$softVerifyExit). Continuing with productive batch mode." -ForegroundColor Yellow
    }
  }
  catch {
    Write-Host "[SLEEP-SAFE] Soft smoke verify exception. Continuing with productive batch mode." -ForegroundColor Yellow
  }
}
else {
  Write-Host "[SLEEP-SAFE] Step 2/4: Soft smoke verify skipped by flag." -ForegroundColor DarkYellow
}

Write-Host "[SLEEP-SAFE] Step 3/4: Productive batch run (optimization-aware)" -ForegroundColor Cyan
pwsh (Join-Path $RepoRoot "tools/autopilot_master.ps1") -Mode batch -Limit $Limit -TimeoutSeconds $TimeoutSeconds
$batchExit = $LASTEXITCODE

Write-Host "[SLEEP-SAFE] Step 4/4: Morning digest" -ForegroundColor Cyan
pwsh (Join-Path $RepoRoot "tools/morning_digest.ps1")

if ($batchExit -ne 0) {
  Write-Host "[SLEEP-SAFE] Batch run failed with exit code $batchExit" -ForegroundColor Red
  exit $batchExit
}

Write-Host "[SLEEP-SAFE] Ready. Review output/autopilot/morning_digest.md" -ForegroundColor Green
exit 0
