param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$ticketsFile = Join-Path $root "01_CORE\civilization\tickets\tickets.json"
$workflowsFile = Join-Path $root "01_CORE\civilization\workflows\workflows.json"
$policyFile = Join-Path $root "01_CORE\civilization\governance\policy_catalog.json"
$auditFile = Join-Path $root "01_CORE\civilization\audits\audit_log.jsonl"
$logFile = Join-Path $root "01_CORE\civilization\scripts\civilization_actions.log.jsonl"

$missing = @()
foreach ($path in @($ticketsFile, $workflowsFile, $policyFile)) {
  if (-not (Test-Path $path)) {
    $missing += $path
  }
}

if ($missing.Count -gt 0) {
  $entry = @{
    ts = (Get-Date).ToUniversalTime().ToString("o")
    component = "scripts"
    event = "healthcheck_failed"
    payload = @{ missing = $missing }
  } | ConvertTo-Json -Compress
  Add-Content -Path $logFile -Value $entry -Encoding utf8
  throw "Missing required files: $($missing -join ', ')"
}

if (-not (Test-Path $auditFile)) {
  New-Item -Path $auditFile -ItemType File -Force | Out-Null
}

try {
  Add-Content -Path $auditFile -Value "" -Encoding utf8
} catch {
  $entry = @{
    ts = (Get-Date).ToUniversalTime().ToString("o")
    component = "scripts"
    event = "healthcheck_failed"
    payload = @{ reason = "audit_log_not_writable"; file = $auditFile }
  } | ConvertTo-Json -Compress
  Add-Content -Path $logFile -Value $entry -Encoding utf8
  throw "audit_log.jsonl is not writable: $auditFile"
}

$okEntry = @{
  ts = (Get-Date).ToUniversalTime().ToString("o")
  component = "scripts"
  event = "healthcheck_ok"
  payload = @{
    tickets = $ticketsFile
    workflows = $workflowsFile
    policy = $policyFile
    audit_writable = $true
  }
} | ConvertTo-Json -Compress
Add-Content -Path $logFile -Value $okEntry -Encoding utf8

Write-Output "Civilization Engine Healthcheck: OK"
