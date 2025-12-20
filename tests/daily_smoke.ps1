[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  $out = & pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\daily_run.ps1
  $lines = @($out -split "`n")
  $line = $lines | Where-Object { $_ -match '^DAILY_REPORT_PATH=' } | Select-Object -First 1
  if (-not $line) { throw "DAILY_REPORT_PATH not emitted" }
  $path = ($line -replace '^DAILY_REPORT_PATH=', '').Trim()
  if (-not (Test-Path -LiteralPath $path)) { throw "Report not found: $path" }
  $len = (Get-Item -LiteralPath $path).Length
  if ($len -lt 200) { throw "Report too small: $len bytes" }
  Write-Host "[SMOKE] daily report ok: $path bytes=$len" -ForegroundColor Green
}
finally {
  Pop-Location
}
