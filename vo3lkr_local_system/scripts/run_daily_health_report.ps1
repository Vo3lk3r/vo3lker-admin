param()

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $repo
$logsRoot = Join-Path $repo "vo3lkr_local_system\logs"
$auditDir = Join-Path $logsRoot "audit"
New-Item -ItemType Directory -Force -Path $auditDir | Out-Null

$rhPath = Join-Path $auditDir "repo_health_last.json"
$obsPath = Join-Path $logsRoot "metrics\observability_snapshot.json"
$errPath = Join-Path $logsRoot "errors\error_summary.json"
$outPath = Join-Path $auditDir ("DAILY_HEALTH_REPORT__" + (Get-Date -Format "yyyy-MM-dd") + ".md")

function Read-JsonOrNull {
  param([string]$Path)
  if (-not (Test-Path $Path)) { return $null }
  try { return Get-Content $Path -Raw | ConvertFrom-Json } catch { return $null }
}

$rh = Read-JsonOrNull -Path $rhPath
$obs = Read-JsonOrNull -Path $obsPath
$err = Read-JsonOrNull -Path $errPath
$ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

$report = @"
# DAILY HEALTH REPORT

Datum: $ts

## Repo Health
- ok: $($rh.ok)
- blockers: $($rh.blockers)
- secret_findings: $($rh.secret_findings)
- requires_manual_gate: $($rh.requires_manual_gate)

## Observability
- heartbeat.cycle: $($obs.heartbeat.cycle)
- enabled_jobs: $($obs.heartbeat.enabled_jobs -join ', ')
- repo_health.ok: $($obs.repo_health.ok)
- repo_health.blockers: $($obs.repo_health.blockers)

## Error Summary
- severity: $($err.severity)
- error_log_count: $($err.error_log_count)

## Nächste Schritte
1. Bei requires_manual_gate=true: 'vo3lkr_local_system/out/_MANUAL_REVIEW/' prüfen.
2. Bei severity MEDIUM/HIGH: Incident-Template ausfüllen.
3. Bei blockers > 0: repo_health + guardian plan/scan erneut ausführen.
"@

$report | Set-Content -Encoding UTF8 $outPath
Write-Host "Daily Health Report geschrieben: $outPath"
exit 0
