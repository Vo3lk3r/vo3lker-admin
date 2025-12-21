[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  $summaryPath = Join-Path $root 'output\AUTOPILOT_SUMMARY.json'
  if (Test-Path -LiteralPath $summaryPath) { Remove-Item -LiteralPath $summaryPath -Force }

  $out = & pwsh -NoProfile -ExecutionPolicy Bypass -File .\vo3lkr.ps1 autopilot -SkipDaily -SkipStatepack -SkipVerify
  $lines = @($out -split "`n")
  $summaryLine = $lines | Where-Object { $_ -like 'AUTOPILOT_SUMMARY_PATH=*' } | Select-Object -First 1
  if (-not $summaryLine) { throw "AUTOPILOT_SUMMARY_PATH not emitted" }

  if (-not (Test-Path -LiteralPath $summaryPath)) {
    throw "Summary file missing: $summaryPath"
  }

  $summary = Get-Content -LiteralPath $summaryPath -Raw | ConvertFrom-Json
  if (-not $summary) { throw "Summary unreadable" }

  $paths = $summary.paths
  if (-not $paths.repo_root) { throw "paths.repo_root empty" }
  if (-not $paths.config) { throw "paths.config empty" }
  if (-not $paths.output) { throw "paths.output empty" }
  if (-not $paths.exports) { throw "paths.exports empty" }
  if (-not $paths.daily_dir) { throw "paths.daily_dir empty" }

  if (-not $summary.paths_exists.output) { throw "paths_exists.output false" }
  if (-not $summary.paths_exists.exports) { throw "paths_exists.exports false" }
}
finally {
  Pop-Location
}
