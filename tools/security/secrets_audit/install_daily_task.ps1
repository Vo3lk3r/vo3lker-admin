param(
  [string]$TaskName = "Vo3lk3r-SecretsAudit-Daily",
  [string]$StartTime = "19:00",
  [string]$Root = "",
  [switch]$SkipLive
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$runner = Join-Path $PSScriptRoot "secrets_audit_daily.ps1"
if (!(Test-Path -LiteralPath $runner)) { throw "Runner not found: $runner" }
if ([string]::IsNullOrWhiteSpace($Root)) { $Root = $repoRoot }

$skipLiveArg = if ($SkipLive) { " -SkipLive" } else { "" }
$psCommand = "pwsh -NoProfile -ExecutionPolicy Bypass -File `"$runner`" -Roots `"$Root`"$skipLiveArg"

schtasks /Delete /TN $TaskName /F | Out-Null
$deleteExit = $LASTEXITCODE
if ($deleteExit -ne 0) {
  # Ignore not-found on delete; continue to create.
}

schtasks /Create /TN $TaskName /SC DAILY /ST $StartTime /TR $psCommand /RL LIMITED /F | Out-Null
$createExit = $LASTEXITCODE
if ($createExit -ne 0) {
  throw "Task creation failed (exit=$createExit). Run this script in an elevated shell if required."
}

Write-Host "Task installed."
Write-Host "TASK_NAME=$TaskName"
Write-Host "START_TIME=$StartTime"
Write-Host "ROOT=$Root"
Write-Host "COMMAND=$psCommand"
