<#
.SYNOPSIS
Autopilot Launcher - Orchestriert alle automatisierten Workflows
.DESCRIPTION
Startet das komplette Autopilot-System mit Verify, Ingest, Content Build, CasePack und Compliance Snapshot
.EXAMPLE
.\autopilot_launcher.ps1 -Mode Full
.\autopilot_launcher.ps1 -Mode Minimal -DryRun
.\autopilot_launcher.ps1 -Mode ContentOnly
#>

[CmdletBinding()]
param(
  [ValidateSet('Full', 'Minimal', 'ContentOnly', 'ComplianceOnly', 'Quick', 'MasterDaily', 'MasterBatch', 'MasterRecovery', 'MasterQaOnly')]
  [string]$Mode = 'Full',

  [switch]$DryRun,
  [switch]$Verify,
  [switch]$SkipDaily,
  [string]$DateFrom,
  [string]$DateTo,
  [int]$ContentLimit = 10,
  [switch]$Statepack
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"

Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║          VO3LK3R AUTOPILOT LAUNCHER                        ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""
Write-Host "Mode:           $Mode" -ForegroundColor Yellow
Write-Host "Timestamp:      $Timestamp" -ForegroundColor Yellow
Write-Host "DryRun:         $DryRun" -ForegroundColor Yellow
Write-Host "Verify:         $Verify" -ForegroundColor Yellow
Write-Host "ContentLimit:   $ContentLimit" -ForegroundColor Yellow
Write-Host "Statepack:      $Statepack" -ForegroundColor Yellow
Write-Host ""

# Fast path: master autopilot modes.
if ($Mode -like 'Master*') {
  $masterScript = Join-Path $RepoRoot "tools\autopilot_master.ps1"
  $masterMode = switch ($Mode) {
    'MasterDaily' { 'daily' }
    'MasterBatch' { 'batch' }
    'MasterRecovery' { 'recovery' }
    'MasterQaOnly' { 'qa-only' }
    default { 'daily' }
  }
  Write-Host "[AUTOPILOT] Master Mode: $masterMode" -ForegroundColor Green
  & $masterScript -Mode $masterMode
  exit $LASTEXITCODE
}

# Splatting Hashtable vorbereiten
$splat = @{ Command = 'autopilot' }
if ($DryRun) { $splat.DryRun = $true }
if ($Verify) { $splat.Verify = $true }
if ($SkipDaily) { $splat.SkipDaily = $true }
if ($Statepack) { $splat.Statepack = $true }

switch ($Mode) {
  'Full' {
    Write-Host "[AUTOPILOT] Mode: FULL (Verify + Ingest + Content + CasePack + Compliance)" -ForegroundColor Green
    $splat.Verify = $true
    $splat.Ingest = $true
    $splat.Content = $true
    $splat.ContentLimit = $ContentLimit
    $splat.Statepack = $true
    if ($DateFrom) { $splat.DateFrom = $DateFrom }
    if ($DateTo) { $splat.DateTo = $DateTo }
  }

  'Minimal' {
    Write-Host "[AUTOPILOT] Mode: MINIMAL (Verify only)" -ForegroundColor Green
    $splat.Verify = $true
  }

  'ContentOnly' {
    Write-Host "[AUTOPILOT] Mode: CONTENT_ONLY (Content Build)" -ForegroundColor Green
    $splat.Content = $true
    $splat.ContentLimit = $ContentLimit
  }

  'ComplianceOnly' {
    Write-Host "[AUTOPILOT] Mode: COMPLIANCE_ONLY" -ForegroundColor Green
    $splat.ComplianceSnapshot = $true
    $splat.SkipDaily = $true
    if ($DateFrom) { $splat.DateFrom = $DateFrom }
    if ($DateTo) { $splat.DateTo = $DateTo }
  }

  'Quick' {
    Write-Host "[AUTOPILOT] Mode: QUICK (Content Build only)" -ForegroundColor Green
    $splat.Content = $true
    $splat.ContentLimit = 5
  }
}

Write-Host ""
Write-Host "Starting Autopilot with splatted arguments:" -ForegroundColor Cyan
$splat.Keys | ForEach-Object { Write-Host "  -$_ : $($splat[$_])" -ForegroundColor Gray }
Write-Host ""

# Autopilot ausführen
try {
  $startTime = Get-Date
  Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Launching autopilot..." -ForegroundColor Cyan

  # Call vo3lkr.ps1 with splatting
  Set-Location $RepoRoot

  & ".\vo3lkr.ps1" @splat

  $exitCode = $LASTEXITCODE
  $duration = (Get-Date) - $startTime

  if ($exitCode -eq 0) {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Green
    Write-Host "║                  ✅ AUTOPILOT SUCCESS                      ║" -ForegroundColor Green
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Green
    Write-Host "Duration: $($duration.TotalSeconds)s" -ForegroundColor Green
  }
  else {
    Write-Host ""
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Red
    Write-Host "║                   ❌ AUTOPILOT FAILED                      ║" -ForegroundColor Red
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Red
    Write-Host "Exit Code: $exitCode" -ForegroundColor Red
  }
}
catch {
  Write-Host ""
  Write-Host "❌ Error launching autopilot: $($_.Exception.Message)" -ForegroundColor Red
  $exitCode = 1
}

exit $exitCode
