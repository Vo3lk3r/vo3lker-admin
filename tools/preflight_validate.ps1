[CmdletBinding()]
param(
  [switch]$Strict
)

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$ts = Get-Date -Format 'yyyy-MM-dd_HHmmss'
$outDir = Join-Path $root 'output/preflight'
if (-not (Test-Path -LiteralPath $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
$reportPath = Join-Path $outDir ("preflight_{0}.json" -f $ts)

$issues = @()

function Require-Path([string]$Path, [string]$Label) {
  if (-not (Test-Path -LiteralPath $Path)) {
    $issues += "$Label missing: $Path"
  }
}

Require-Path (Join-Path $root 'vo3lkr.ps1') 'vo3lkr.ps1'
Require-Path (Join-Path $root '01_SYSTEM/registers/legal_cases.csv') 'legal_cases.csv'
Require-Path (Join-Path $root '01_SYSTEM/registers/deadlines.csv') 'deadlines.csv'

$gitStatus = ''
try {
  $short = (& git -C $root status --short 2>$null)
  $gitStatus = if ($short) { 'dirty' } else { 'clean' }
} catch { $gitStatus = 'unknown' }

if ($Strict -and $gitStatus -eq 'dirty') {
  $issues += 'Working tree dirty (strict mode)'
}

$ok = $issues.Count -eq 0

$report = @{
  ts         = (Get-Date).ToString('o')
  repo_root  = $root
  git_status = $gitStatus
  strict     = [bool]$Strict
  ok         = $ok
  issues     = $issues
}
$report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $reportPath -Encoding utf8

Write-Host "PREFLIGHT_REPORT_PATH=$reportPath" -ForegroundColor Cyan
Write-Host "PREFLIGHT_OK=$ok" -ForegroundColor Cyan

if (-not $ok -and $Strict) { exit 1 }
