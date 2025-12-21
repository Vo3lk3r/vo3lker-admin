[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  $out = & pwsh -NoProfile -ExecutionPolicy Bypass -File .\vo3lkr.ps1 autopilot -Verify -SkipDaily -SkipStatepack
  $lines = @($out -split "`n")

  $required = @(
    'AUTOPILOT_OK=',
    'AUTOPILOT_SUMMARY_PATH=',
    'STATEPACK_PATH=',
    'CASEPACK_PATH=',
    'DAILY_REPORT_PATH='
  )
  foreach ($pref in $required) {
    if (-not ($lines | Where-Object { $_ -like "$pref*" })) {
      throw "Missing machine line: $pref"
    }
  }

  $summaryLine = ($lines | Where-Object { $_ -like 'AUTOPILOT_SUMMARY_PATH=*' } | Select-Object -First 1)
  $summaryPath = ($summaryLine -replace '^AUTOPILOT_SUMMARY_PATH=','').Trim()
  if (-not $summaryPath) { throw "Summary path empty" }
  if (-not (Test-Path -LiteralPath $summaryPath)) {
    throw "Summary path does not exist: $summaryPath"
  }
}
finally {
  Pop-Location
}
