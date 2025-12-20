[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  $out = & pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\ops.ps1 -Mode lite -SkipDaily
  $lines = @($out -split "`n")
  $opsLine = $lines | Where-Object { $_ -match '^OPS_REPORT_PATH=' } | Select-Object -First 1
  if (-not $opsLine) { throw "OPS_REPORT_PATH not emitted" }
  $path = ($opsLine -replace '^OPS_REPORT_PATH=','').Trim()
  if (-not (Test-Path -LiteralPath $path)) { throw "OPS report missing: $path" }
  Write-Host "[SMOKE] ops report: $path" -ForegroundColor Green
}
finally {
  Pop-Location
}
