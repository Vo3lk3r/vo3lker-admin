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
  [ValidateSet('Full', 'Minimal', 'ContentOnly', 'ComplianceOnly', 'Quick')]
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
$RepoRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path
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

# Mode-spezifische Argumente
$autopilotArgs = @(
  'autopilot'
  if ($DryRun) { '-DryRun' }
  if ($Verify) { '-Verify' }
  if ($SkipDaily) { '-SkipDaily' }
  if ($Statepack) { '-Statepack' }
)

switch ($Mode) {
  'Full' {
    Write-Host "[AUTOPILOT] Mode: FULL (Verify + Ingest + Content + CasePack + Compliance)" -ForegroundColor Green
    $autopilotArgs += @(
      '-Verify'
      '-Ingest'
      '-Content'
      "-ContentLimit", $ContentLimit.ToString()
      '-Statepack'
    )
    if ($DateFrom) { $autopilotArgs += @('-DateFrom', $DateFrom) }
    if ($DateTo) { $autopilotArgs += @('-DateTo', $DateTo) }
  }

  'Minimal' {
    Write-Host "[AUTOPILOT] Mode: MINIMAL (Verify only)" -ForegroundColor Green
    $autopilotArgs += @('-Verify')
  }

  'ContentOnly' {
    Write-Host "[AUTOPILOT] Mode: CONTENT_ONLY (Content Build)" -ForegroundColor Green
    $autopilotArgs += @(
      '-Content'
      '-ContentLimit', $ContentLimit.ToString()
    )
  }

  'ComplianceOnly' {
    Write-Host "[AUTOPILOT] Mode: COMPLIANCE_ONLY" -ForegroundColor Green
    $autopilotArgs += @(
      '-ComplianceSnapshot'
      '-SkipDaily'
    )
    if ($DateFrom) { $autopilotArgs += @('-DateFrom', $DateFrom) }
    if ($DateTo) { $autopilotArgs += @('-DateTo', $DateTo) }
  }

  'Quick' {
    Write-Host "[AUTOPILOT] Mode: QUICK (Content Build only)" -ForegroundColor Green
    $autopilotArgs += @(
      '-Content'
      '-ContentLimit', '5'
    )
  }
}

Write-Host ""
Write-Host "Starting Autopilot with arguments:" -ForegroundColor Cyan
Write-Host ($autopilotArgs -join ' ') -ForegroundColor Gray
Write-Host ""

# Autopilot ausführen
try {
  $startTime = Get-Date
  Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Launching autopilot..." -ForegroundColor Cyan

  # Call vo3lkr.ps1 with 'autopilot' as first argument followed by our flags
  Set-Location $RepoRoot
  & ".\vo3lkr.ps1" "autopilot" @autopilotArgs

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
    Write-Host "Duration: $($duration.TotalSeconds)s" -ForegroundColor Red
  }

  # Summary Datei anzeigen wenn vorhanden
  $summaryFile = Get-ChildItem "$RepoRoot\output" -Filter "AUTOPILOT_SUMMARY_*.json" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1

  if ($summaryFile) {
    Write-Host ""
    Write-Host "Summary file: $($summaryFile.FullName)" -ForegroundColor Cyan
    Write-Host ""
    Get-Content $summaryFile.FullName | ConvertFrom-Json | Format-List | Out-Host
  }

  exit $exitCode
}
catch {
  Write-Host ""
  Write-Host "❌ Error launching autopilot: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
