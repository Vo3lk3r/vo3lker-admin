<#
autopilot_quick_start.ps1
Simple autopilot launcher for quick testing.
#>

[CmdletBinding()]
param(
  [ValidateSet('Full', 'Minimal', 'ContentOnly', 'Quick')]
  [string]$Mode = 'Minimal',
  [switch]$Verify,
  [int]$ContentLimit = 10,
  [switch]$DryRun,
  [switch]$Statepack,
  [string]$RepoRoot = (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
)

$ErrorActionPreference = 'Continue'

# Resolve RepoRoot - should be the directory containing vo3lkr.ps1
if (-not (Test-Path (Join-Path $RepoRoot "vo3lkr.ps1"))) {
  $RepoRoot = (Split-Path -Parent $PSScriptRoot)
}
if (-not (Test-Path (Join-Path $RepoRoot "vo3lkr.ps1"))) {
  $RepoRoot = $PSScriptRoot
}

Write-Host ""
Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║          VO3LK3R AUTOPILOT QUICK START                    ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""
Write-Host "Mode:          $Mode" -ForegroundColor Gray
Write-Host "Repo Root:     $RepoRoot" -ForegroundColor Gray
Write-Host "Timestamp:     $(Get-Date -Format 'yyyyMMdd_HHmmss')" -ForegroundColor Gray
Write-Host ""

# Build argument list based on Mode
$cmdArgs = @('autopilot')

switch ($Mode) {
  'Full' {
    Write-Host "Running FULL autopilot" -ForegroundColor Green
    $cmdArgs += '-Verify'
  }

  'Minimal' {
    Write-Host "Running MINIMAL autopilot (Verify only)" -ForegroundColor Green
    $cmdArgs += '-Verify'
  }

  'ContentOnly' {
    Write-Host "Running CONTENT_ONLY" -ForegroundColor Green
    # For content-only, don't add Verify, just run autopilot with no args
  }

  'Quick' {
    Write-Host "Running QUICK autopilot" -ForegroundColor Green
    # Quick mode: just run autopilot with no specific args
  }
}

if ($DryRun) {
  Write-Host "Mode: DRY RUN (no files written)" -ForegroundColor Yellow
  $cmdArgs += '-DryRun'
}

if ($Statepack) {
  $cmdArgs += '-Statepack'
}

Write-Host ""
Write-Host "Command: ./vo3lkr.ps1 $($cmdArgs -join ' ')" -ForegroundColor Cyan
Write-Host ""

# Execute
try {
  $startTime = Get-Date
  Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Starting autopilot..." -ForegroundColor Yellow

  $voScript = Join-Path $RepoRoot "vo3lkr.ps1"
  if (-not (Test-Path $voScript)) {
    throw "vo3lkr.ps1 not found at $voScript"
  }

  & $voScript @cmdArgs

  $exitCode = $LASTEXITCODE
  $duration = (Get-Date) - $startTime

  Write-Host ""
  if ($exitCode -eq 0) {
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Green
    Write-Host "║                 ✅ AUTOPILOT COMPLETED                     ║" -ForegroundColor Green
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Green
    Write-Host "Duration: $([Math]::Round($duration.TotalSeconds, 2))s" -ForegroundColor Green
    Write-Host ""

    # Show latest summary
    $latest = Get-ChildItem "$RepoRoot\output" -Filter "AUTOPILOT_SUMMARY_*.json" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1

    if ($latest) {
      Write-Host "Summary: $($latest.Name)" -ForegroundColor Cyan
      $summary = Get-Content $latest.FullName | ConvertFrom-Json
      Write-Host "  Status:    $($summary.status)" -ForegroundColor Gray
      Write-Host "  Run ID:    $($summary.run_id)" -ForegroundColor Gray
      Write-Host "  Ingested:  $($summary.counts.ingested_count)" -ForegroundColor Gray
      Write-Host "  Built:     $($summary.counts.built_count)" -ForegroundColor Gray
      Write-Host "  Casepacks: $($summary.counts.casepacks_count)" -ForegroundColor Gray
      Write-Host "  Errors:    $($summary.counts.errors_count)" -ForegroundColor Gray
    }
  }
  else {
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Red
    Write-Host "║                 ❌ AUTOPILOT FAILED                        ║" -ForegroundColor Red
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Red
    Write-Host "Exit Code: $exitCode" -ForegroundColor Red
    Write-Host "Duration: $([Math]::Round($duration.TotalSeconds, 2))s" -ForegroundColor Red
  }

  Write-Host ""
  exit $exitCode
}
catch {
  Write-Host ""
  Write-Host "❌ Error: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
