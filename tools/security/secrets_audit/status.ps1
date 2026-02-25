param()

$ErrorActionPreference = "Stop"
$reportsDir = Join-Path $PSScriptRoot "reports"

if (!(Test-Path -LiteralPath $reportsDir)) {
  Write-Host "reports dir missing: $reportsDir"
  exit 2
}

function Latest([string]$pattern) {
  $f = Get-ChildItem -LiteralPath $reportsDir -File -Filter $pattern -ErrorAction SilentlyContinue |
    Sort-Object Name -Descending |
    Select-Object -First 1
  if ($f) { return $f.FullName }
  return ""
}

$latestStatus = Latest "*__secrets_status.json"
$latestDaily = Latest "*__secrets_daily_status.json"
$pointerFile = Join-Path $reportsDir "LATEST_SECRETS_STATUS_PATH.txt"
$pointer = if (Test-Path -LiteralPath $pointerFile) { (Get-Content -LiteralPath $pointerFile -Raw).Trim() } else { "" }
$latestFindings = ""
$latestIndex = ""

if ($latestStatus) {
  try {
    $s = Get-Content -LiteralPath $latestStatus -Raw | ConvertFrom-Json
    if ($s.findings_report) { $latestFindings = [string]$s.findings_report }
    if ($s.index_report) { $latestIndex = [string]$s.index_report }
  } catch {}
}
if (-not $latestFindings) { $latestFindings = Latest "*__secrets_findings.json" }
if (-not $latestIndex) { $latestIndex = Latest "*__secrets_index.json" }

Write-Host "=== Secrets Audit Status ==="
Write-Host "ReportsDir: $reportsDir"
Write-Host "Latest Findings: $latestFindings"
Write-Host "Latest Index:    $latestIndex"
Write-Host "Latest Status:   $latestStatus"
Write-Host "Latest Daily:    $latestDaily"
Write-Host "Pointer File:    $pointerFile"
Write-Host "Pointer Value:   $pointer"

if ($latestDaily) {
  try {
    $d = Get-Content -LiteralPath $latestDaily -Raw | ConvertFrom-Json
    Write-Host ("Daily Scan Pass: {0}" -f $d.scan.pass)
    Write-Host ("Daily Scan Exit: {0}" -f $d.scan.exit_code)
    Write-Host ("Daily Live Pass: {0}" -f $d.live.pass)
  } catch {}
}

exit 0
