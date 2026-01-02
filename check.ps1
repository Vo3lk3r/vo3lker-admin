[CmdletBinding()]
param(
  [string]$OutDir = "output/audit"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

try {
  $root = (Resolve-Path (Join-Path $PSScriptRoot ".")).Path
  $outAbs = Join-Path $root $OutDir
  New-Item -ItemType Directory -Force -Path $outAbs | Out-Null

  $report = @(
    "AUDIT_SHIM=1"
    "NOTE=check.ps1 shim - no audit checks executed"
    ("ROOT={0}" -f $root)
    ("UTC={0:o}" -f ([DateTime]::UtcNow))
  )

  $reportPath = Join-Path $outAbs "AUDIT_SHIM.txt"
  $report | Set-Content -LiteralPath $reportPath -Encoding UTF8

  Write-Host "AUDIT_REPORT_PATH=$reportPath"
  exit 0
}
catch {
  Write-Error $_
  exit 1
}
