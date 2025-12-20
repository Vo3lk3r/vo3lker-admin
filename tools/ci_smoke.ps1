[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

Push-Location (Split-Path -Parent $PSCommandPath)
try {
  Push-Location (Resolve-Path "..").Path

  Write-Host "[CI] statepack_smoke" -ForegroundColor Cyan
  pwsh -NoProfile -ExecutionPolicy Bypass -File .\tests\statepack_smoke.ps1

  Write-Host "[CI] casepack_smoke" -ForegroundColor Cyan
  pwsh -NoProfile -ExecutionPolicy Bypass -File .\tests\casepack_smoke.ps1

  Write-Host "CI_SMOKE_OK=true" -ForegroundColor Green
}
finally {
  Pop-Location
}
