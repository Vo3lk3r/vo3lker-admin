param(
  [int]$Limit = 1,
  [switch]$Daily,
  [switch]$Statepack,
  [switch]$BuildSupportpack,
  [string]$CaseId = '',
  [string]$Date = ''
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$ScheduledDir = Join-Path $RepoRoot "output\autopilot_scheduled"
New-Item -ItemType Directory -Force -Path $ScheduledDir | Out-Null

$ts = Get-Date -Format "yyyy-MM-dd_HHmmss"
$LogPath = Join-Path $ScheduledDir ("autopilot_{0}.log" -f $ts)

$Args = @("autopilot", "-Verify", "-Smoke", "-CI", "-Limit", "$Limit")
if ($Daily) { $Args += "-Daily" }
if ($Statepack) { $Args += "-Statepack" }
if ($BuildSupportpack) { $Args += "-BuildSupportpack" }
if ($CaseId) { $Args += @("-CaseId", $CaseId) }
if ($Date) { $Args += @("-Date", $Date) }

$PsArgs = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $RepoRoot "vo3lkr.ps1")) + $Args

& pwsh @PsArgs 2>&1 | Tee-Object -FilePath $LogPath | Out-Host
$exit = $LASTEXITCODE

# Promote latest summary to LAST_SUMMARY.* for dashboards
$summaryJson = Join-Path $RepoRoot "output\AUTOPILOT_SUMMARY.json"
$summaryMd   = Join-Path $RepoRoot "output\AUTOPILOT_SUMMARY.md"
if (Test-Path -LiteralPath $summaryJson) { Copy-Item -Force $summaryJson (Join-Path $ScheduledDir "LAST_SUMMARY.json") }
if (Test-Path -LiteralPath $summaryMd)   { Copy-Item -Force $summaryMd   (Join-Path $ScheduledDir "LAST_SUMMARY.md") }

# Fail flag
$failFlag = Join-Path $ScheduledDir "LAST_FAIL.flag"
if ($exit -ne 0) {
  Set-Content -Encoding utf8 -Path $failFlag -Value ("FAIL {0} exit={1}" -f $ts, $exit)
}
else {
  if (Test-Path -LiteralPath $failFlag) { Remove-Item -Force $failFlag }
}

exit $exit
