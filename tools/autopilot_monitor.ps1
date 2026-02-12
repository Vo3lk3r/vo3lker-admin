<#
.SYNOPSIS
Autopilot Status Monitor - Überwacht den Status und die Metriken von Autopilot-Läufen
.DESCRIPTION
Zeigt realtime Status, Logs und Metriken vom letzten und aktuellem Autopilot-Lauf
#>

[CmdletBinding()]
param(
  [switch]$Watch,
  [int]$RefreshInterval = 5,
  [switch]$ShowLogs,
  [switch]$ShowMetrics,
  [string]$RunId
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path

function Get-LatestAutopilotSummary {
  $summaryFile = Get-ChildItem "$RepoRoot\output" -Filter "AUTOPILOT_SUMMARY_*.json" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1

  if ($summaryFile) {
    try {
      return Get-Content $summaryFile.FullName | ConvertFrom-Json
    }
    catch {
      return $null
    }
  }
  return $null
}

function Get-QualityKpi {
  $path = Join-Path $RepoRoot "output\autopilot\quality_regression.json"
  if (-not (Test-Path $path)) { return $null }
  try { return Get-Content $path -Raw | ConvertFrom-Json } catch { return $null }
}

function Get-MasterRunsKpi {
  $path = Join-Path $RepoRoot "output\autopilot\master_runs.jsonl"
  if (-not (Test-Path $path)) { return $null }
  try {
    $lines = Get-Content $path | Where-Object { $_.Trim() -ne '' } | Select-Object -Last 20
    if (-not $lines) { return $null }
    $runs = $lines | ForEach-Object { $_ | ConvertFrom-Json }
    $ok = @($runs | Where-Object { $_.status -eq 'ok' }).Count
    $fail = @($runs | Where-Object { $_.status -ne 'ok' }).Count
    return [pscustomobject]@{
      total = $runs.Count
      pass_rate = [Math]::Round(($ok / [Math]::Max(1, $runs.Count)) * 100, 1)
      fail_count = $fail
      latest_mode = $runs[-1].mode
    }
  }
  catch { return $null }
}

function Get-AutopilotRunLog {
  param([string]$RunId)

  $logDir = Join-Path $RepoRoot "output\autopilot_runs"
  if (-not $RunId) {
    $latest = Get-ChildItem $logDir -Directory -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($latest) { $RunId = $latest.Name }
  }

  if ($RunId) {
    $logFile = Join-Path $logDir $RunId "autopilot.log"
    if (Test-Path $logFile) {
      return Get-Content $logFile -Raw
    }
  }
  return $null
}

function Show-AutopilotStatus {
  Clear-Host
  Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
  Write-Host "║       VO3LK3R AUTOPILOT STATUS MONITOR                     ║" -ForegroundColor Cyan
  Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
  Write-Host ""
  Write-Host "Last Updated: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
  Write-Host ""

  $summary = Get-LatestAutopilotSummary

  if (-not $summary) {
    Write-Host "❌ No autopilot runs found" -ForegroundColor Yellow
    return
  }

  # Status
  $statusColor = if ($summary.status -eq 'ok') { 'Green' } else { 'Red' }
  Write-Host "Status:        $($summary.status.ToUpperInvariant())" -ForegroundColor $statusColor
  Write-Host "Run ID:        $($summary.run_id)" -ForegroundColor Yellow
  Write-Host "Started:       $($summary.started_at)" -ForegroundColor Gray
  Write-Host "Finished:      $($summary.finished_at)" -ForegroundColor Gray

  if ($summary.duration_seconds) {
    Write-Host "Duration:      $($summary.duration_seconds)s" -ForegroundColor Gray
  }

  Write-Host ""
  Write-Host "COUNTS:" -ForegroundColor Cyan
  Write-Host "  Ingested:    $($summary.counts.ingested_count ?? 0)" -ForegroundColor Gray
  Write-Host "  Queued:      $($summary.counts.queued_count ?? 0)" -ForegroundColor Gray
  Write-Host "  Built:       $($summary.counts.built_count ?? 0)" -ForegroundColor Gray
  Write-Host "  Casepacks:   $($summary.counts.casepacks_count ?? 0)" -ForegroundColor Gray
  Write-Host "  Errors:      $($summary.counts.errors_count ?? 0)" -ForegroundColor Gray

  Write-Host ""
  Write-Host "STEPS:" -ForegroundColor Cyan

  if ($summary.steps) {
    $summary.steps | ForEach-Object {
      $stepColor = switch ($_.status) {
        'ok' { 'Green' }
        'skip' { 'Gray' }
        'fail' { 'Red' }
        default { 'Yellow' }
      }
      Write-Host "  [$($_.status.ToUpperInvariant())] $($_.name) ($($_.duration_s)s)" -ForegroundColor $stepColor
      if ($_.notes) {
        Write-Host "            $($_.notes)" -ForegroundColor Gray
      }
    }
  }

  Write-Host ""

  # Outputs
  if ($summary.outputs) {
    Write-Host "OUTPUTS:" -ForegroundColor Cyan
    $summary.outputs.PSObject.Properties | ForEach-Object {
      if ($_.Value) {
        Write-Host "  $($_.Name): $($_.Value)" -ForegroundColor Gray
      }
    }
    Write-Host ""
  }

  # Failure Details
  if ($summary.failure_step) {
    Write-Host "FAILURE:" -ForegroundColor Red
    Write-Host "  Step:    $($summary.failure_step)" -ForegroundColor Red
    Write-Host "  Message: $($summary.failure_message)" -ForegroundColor Red
    if ($summary.failure_command) {
      Write-Host "  Command: $($summary.failure_command)" -ForegroundColor Red
    }
    Write-Host ""
  }

  $kpi = Get-QualityKpi
  $master = Get-MasterRunsKpi
  if ($kpi -or $master) {
    Write-Host "KPIs:" -ForegroundColor Cyan
    if ($master) {
      Write-Host "  Master Pass Rate(20): $($master.pass_rate)%" -ForegroundColor Gray
      Write-Host "  Master Fail Count(20): $($master.fail_count)" -ForegroundColor Gray
      Write-Host "  Latest Master Mode: $($master.latest_mode)" -ForegroundColor Gray
    }
    if ($kpi) {
      Write-Host "  YouTube Pass Rate: $($kpi.pass_rate * 100)%" -ForegroundColor Gray
      Write-Host "  Avg Quality Score: $($kpi.avg_quality_score)" -ForegroundColor Gray
      if ($null -ne $kpi.degraded) { Write-Host "  Degraded: $($kpi.degraded)" -ForegroundColor Gray }
      Write-Host "  Top Fail Reasons: $($kpi.top_fail_reasons -join ', ')" -ForegroundColor Gray
    }
    Write-Host ""
  }
}

function Show-RecentRuns {
  Write-Host ""
  Write-Host "RECENT RUNS:" -ForegroundColor Cyan
  Write-Host ""

  $runs = Get-ChildItem "$RepoRoot\output" -Filter "AUTOPILOT_SUMMARY_*.json" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 10

  if ($runs) {
    $runs | ForEach-Object {
      try {
        $json = Get-Content $_.FullName | ConvertFrom-Json
        $status = if ($json.status -eq 'ok') { '✅' } else { '❌' }
        Write-Host "  $status $($json.started_at) - RunID: $($json.run_id)" -ForegroundColor Gray
      }
      catch {}
    }
  }
  else {
    Write-Host "  No runs found" -ForegroundColor Gray
  }
}

# Main
Write-Host ""

if ($ShowLogs) {
  Write-Host "AUTOPILOT LOGS:" -ForegroundColor Cyan
  Write-Host ""
  $log = Get-AutopilotRunLog -RunId $RunId
  if ($log) {
    $log | Out-Host
  }
  else {
    Write-Host "No logs found" -ForegroundColor Yellow
  }
  exit 0
}

if ($Watch) {
  while ($true) {
    Show-AutopilotStatus
    Show-RecentRuns

    Write-Host ""
    Write-Host "Refreshing in $RefreshInterval seconds... (Ctrl+C to exit)" -ForegroundColor Gray
    Start-Sleep -Seconds $RefreshInterval
  }
}
else {
  Show-AutopilotStatus
  Show-RecentRuns
}
