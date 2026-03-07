[CmdletBinding()]
param(
  [string]$Date = (Get-Date -Format 'yyyy-MM-dd'),
  [string]$OutDir = 'output/daily'
)

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$outAbs = Join-Path $root $OutDir
New-Item -ItemType Directory -Force -Path $outAbs | Out-Null

$reportPath = Join-Path $outAbs ("DAILY_{0}.md" -f $Date)
$lines = @(
  "# Daily Report ($Date)",
  "",
  "## Next Actions",
  "- Review open items and update priorities"
)
$lines | Set-Content -LiteralPath $reportPath -Encoding UTF8

Write-Host "DAILY_REPORT_PATH=$reportPath"
