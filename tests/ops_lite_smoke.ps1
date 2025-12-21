[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  $start = Get-Date
  $out = & pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\ops.ps1 -Mode lite
  $elapsed = (Get-Date) - $start
  $lines = @($out -split "`n")
  $okLine = $lines | Where-Object { $_ -match '^OPS_OK=' } | Select-Object -First 1
  $opsLine = $lines | Where-Object { $_ -match '^OPS_REPORT_PATH=' } | Select-Object -First 1
  if (-not $okLine) { throw "OPS_OK not emitted" }
  if (-not $opsLine) { throw "OPS_REPORT_PATH not emitted" }
  if ($lines | Where-Object { $_ -match 'STATEPACK' -or $_ -match 'AUTOPILOT' }) {
    throw "Lite mode should not emit STATEPACK/AUTOPILOT lines"
  }
  $path = ($opsLine -replace '^OPS_REPORT_PATH=','').Trim()
  if (-not (Test-Path -LiteralPath $path)) { throw "OPS report missing: $path" }

  $json = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
  if (-not $json) { throw "OPS report unreadable" }
  if (-not $json.steps.autopilot.skipped) { throw "Autopilot should be skipped in lite mode" }
  if ($elapsed.TotalSeconds -gt 12) { throw "ops lite exceeded 12s (took $([math]::Round($elapsed.TotalSeconds,2))s)" }
  Write-Host "[SMOKE] ops lite ok: $path (${([math]::Round($elapsed.TotalSeconds,2))}s)" -ForegroundColor Green
}
finally {
  Pop-Location
}
