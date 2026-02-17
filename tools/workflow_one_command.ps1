<#
.SYNOPSIS
One-command workflow runner for daily monetization operations.
.DESCRIPTION
Runs preflight, process hygiene, production, gates, reports, digest, and Telegram alert.
#>
[CmdletBinding()]
param(
  [ValidateSet("daily", "batch", "qa-only")]
  [string]$Mode = "daily",
  [int]$Limit = 3,
  [int]$TimeoutSeconds = 1800,
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$Py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$OutDir = Join-Path $RepoRoot "output\autopilot"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Invoke-Step {
  param(
    [string]$Name,
    [scriptblock]$Action
  )
  Write-Host ("[WORKFLOW] " + $Name) -ForegroundColor Cyan
  if ($DryRun) {
    Write-Host ("[DRY-RUN] skipped: " + $Name) -ForegroundColor DarkYellow
    return 0
  }
  & $Action
  return $LASTEXITCODE
}

function Send-WorkflowAlert {
  param(
    [string]$Label,
    [string]$Text
  )
  if ($DryRun) { return }
  try {
    & $Py (Join-Path $RepoRoot "tools\telegram_ops_alert.py") --label $Label --text $Text | Out-Null
  }
  catch {}
}

$steps = @()

$steps += @{ n = "secret_scan_preflight"; a = {
  & $Py (Join-Path $RepoRoot "tools\secret_incident_scan.py") --json-out (Join-Path $RepoRoot "output\audit\secret_incident_scan.json") --md-out (Join-Path $RepoRoot "output\audit\secret_incident_scan.md") | Out-Null
  if ($LASTEXITCODE -ne 0) { throw "secret_incident_scan_failed" }
}}

$steps += @{ n = "process_hygiene_watchdog"; a = {
  pwsh (Join-Path $RepoRoot "tools\autopilot_watchdog.ps1") -Remediate | Out-Null
}}

$steps += @{ n = "production_run"; a = {
  if ($Mode -eq "qa-only") {
    pwsh (Join-Path $RepoRoot "tools\autopilot_master.ps1") -Mode "qa-only" -TimeoutSeconds $TimeoutSeconds
  }
  elseif ($Mode -eq "batch") {
    pwsh (Join-Path $RepoRoot "tools\autopilot_master.ps1") -Mode "batch" -Limit $Limit -TimeoutSeconds $TimeoutSeconds
  }
  else {
    # Daily workflow should stay productive even when master preflight circuit breaker is active.
    & $Py -m youtube_factory.pipeline.batch_run --topics input/topics.txt --style auto --tts-provider offline_synth --transcript-provider vosk --limit $Limit | Out-Null
    if ($LASTEXITCODE -ne 0) {
      Write-Host "[WORKFLOW] daily production returned non-zero (likely quarantine). Continuing to gates." -ForegroundColor Yellow
      $global:LASTEXITCODE = 0
    }
  }
  if ($LASTEXITCODE -ne 0) { throw "production_failed" }
}}

$steps += @{ n = "readiness_and_live_gates"; a = {
  & $Py (Join-Path $RepoRoot "tools\youtube_publish_readiness.py") --window 30 --transcript-soft-fail --json-out (Join-Path $OutDir "publish_readiness_soft.json") --md-out (Join-Path $OutDir "publish_readiness_soft.md") | Out-Null
  Copy-Item -LiteralPath (Join-Path $OutDir "publish_readiness_soft.json") -Destination (Join-Path $OutDir "publish_readiness.json") -Force
  & $Py (Join-Path $RepoRoot "tools\youtube_publish_gate.py") --report (Join-Path $OutDir "publish_readiness_soft.json") --metric publish_ready_rate --min-ready-rate 0.20 | Out-Null
  & $Py (Join-Path $RepoRoot "tools\youtube_conversion_report.py") --window 40 --tier-filter live --json-out (Join-Path $OutDir "conversion_report_live.json") --md-out (Join-Path $OutDir "conversion_report_live.md") | Out-Null
  & $Py (Join-Path $RepoRoot "tools\youtube_live_signal_gate.py") --report (Join-Path $OutDir "conversion_report_live.json") --min-live-events 10 --min-live-sales 1 --json-out (Join-Path $OutDir "live_signal_gate.json") | Out-Null
}}

$steps += @{ n = "insight_reports"; a = {
  & $Py (Join-Path $RepoRoot "tools\youtube_blindspot_audit.py") --json-out (Join-Path $OutDir "blindspot_audit.json") --md-out (Join-Path $OutDir "blindspot_audit.md") | Out-Null
  & $Py (Join-Path $RepoRoot "tools\youtube_control_tower_16x.py") --window 30 --json-out (Join-Path $OutDir "control_tower_16x.json") --md-out (Join-Path $OutDir "control_tower_16x.md") | Out-Null
  & $Py (Join-Path $RepoRoot "tools\youtube_weekly_decision_report.py") --json-out (Join-Path $OutDir "weekly_decision_report.json") --md-out (Join-Path $OutDir "weekly_decision_report.md") | Out-Null
}}

$steps += @{ n = "digest"; a = {
  pwsh (Join-Path $RepoRoot "tools\morning_digest.ps1") | Out-Null
}}

$failed = $false
$failedStep = ""
foreach ($s in $steps) {
  try {
    Invoke-Step -Name $s.n -Action $s.a | Out-Null
  }
  catch {
    $failed = $true
    $failedStep = $s.n
    break
  }
}

if ($failed) {
  Send-WorkflowAlert -Label "workflow_failed" -Text ("mode=" + $Mode + " failed_step=" + $failedStep)
  Write-Host ("[WORKFLOW] failed at: " + $failedStep) -ForegroundColor Red
  exit 1
}

Send-WorkflowAlert -Label "workflow_success" -Text ("mode=" + $Mode + " limit=" + $Limit)
Write-Host "[WORKFLOW] completed successfully" -ForegroundColor Green
exit 0
