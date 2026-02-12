<#
.SYNOPSIS
Sleep-safe autopilot wrapper: preflight QA -> canary daily run -> morning digest.
#>
[CmdletBinding()]
param(
  [int]$Limit = 1,
  [int]$TimeoutSeconds = 900,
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

Write-Host "[SLEEP-SAFE] Step 1/3: QA-only gate" -ForegroundColor Cyan
pwsh (Join-Path $RepoRoot "tools/autopilot_master.ps1") -Mode qa-only -TimeoutSeconds $TimeoutSeconds
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[SLEEP-SAFE] Step 2/3: Daily canary batch run" -ForegroundColor Cyan
pwsh (Join-Path $RepoRoot "tools/autopilot_master.ps1") -Mode daily -Limit $Limit -TimeoutSeconds $TimeoutSeconds
$dailyExit = $LASTEXITCODE

Write-Host "[SLEEP-SAFE] Step 3/3: Morning digest" -ForegroundColor Cyan
pwsh (Join-Path $RepoRoot "tools/morning_digest.ps1")

if ($dailyExit -ne 0) {
  Write-Host "[SLEEP-SAFE] Daily run failed with exit code $dailyExit" -ForegroundColor Red
  exit $dailyExit
}

Write-Host "[SLEEP-SAFE] Ready. Review output/autopilot/morning_digest.md" -ForegroundColor Green
exit 0
