[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$cfgPath = Join-Path $root '01_SYSTEM/config/autopilot.json'
$backup = Get-Content -LiteralPath $cfgPath -Raw

function Restore-Config {
  param([string]$Content)
  Set-Content -LiteralPath $cfgPath -Value $Content -Encoding utf8
}

try {
  $tempConfig = @{
    verify               = $false
    ingest               = $false
    connectors           = @()
    content              = $false
    content_limit        = 1
    content_next         = $false
    case_pack            = $true
    case_id              = 'TEST-001'
    compliance_snapshot  = $false
    snapshot_mode        = 'daily'
    date_from            = $null
    date_to              = $null
    snapshot_out         = 'exports'
    build_statepack      = $false
    build_supportpack    = $false
  } | ConvertTo-Json -Depth 5

  Set-Content -LiteralPath $cfgPath -Value $tempConfig -Encoding utf8

  $out = & pwsh -NoProfile -ExecutionPolicy Bypass -File .\vo3lkr.ps1 autopilot -CaseId 'TEST-001'
  if ($LASTEXITCODE -ne 0) { throw "autopilot failed with exit $LASTEXITCODE" }
  $lines = @($out -split "`n")
  $cpLine = $lines | Where-Object { $_ -match '^CASEPACK_PATH=' } | Select-Object -First 1
  if (-not $cpLine) { throw "CASEPACK_PATH not emitted (config overlay bug?)" }
  Write-Host "[SMOKE] config overlay ok: $($cpLine.Trim())" -ForegroundColor Green
}
finally {
  Restore-Config -Content $backup
}
