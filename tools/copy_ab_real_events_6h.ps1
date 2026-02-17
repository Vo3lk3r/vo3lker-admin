param(
  [string]$AbReport = "output/autopilot/copy_ab_report.json",
  [string]$CsvPath = "input/conversion_events_live.csv",
  [string]$EventsOut = "output/autopilot/conversion_events.jsonl"
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path -LiteralPath ".").Path
$py = Join-Path $repo ".venv\Scripts\python.exe"
$checkpoint = Join-Path $repo "tools\copy_ab_48h_checkpoint.ps1"

if (-not (Test-Path -LiteralPath $AbReport)) {
  throw "missing_ab_report: $AbReport"
}

$ab = Get-Content -LiteralPath $AbReport -Raw | ConvertFrom-Json
$rows = @($ab.rows)
if ($rows.Count -eq 0) {
  throw "ab_rows_empty"
}

$csvFull = Join-Path $repo $CsvPath
$csvDir = Split-Path -Parent $csvFull
if (-not (Test-Path -LiteralPath $csvDir)) {
  New-Item -ItemType Directory -Path $csvDir -Force | Out-Null
}

if (-not (Test-Path -LiteralPath $csvFull)) {
  $lines = @("run_id,event,value,source,data_quality_tier,note")
  foreach ($r in $rows) {
    $rid = [string]$r.run_id
    $lines += ("{0},,,description,live,fill_event_click_lead_or_sale" -f $rid)
  }
  Set-Content -LiteralPath $csvFull -Value $lines -Encoding utf8
}

$imported = 0
if (Test-Path -LiteralPath $csvFull) {
  $rawLines = @(Get-Content -LiteralPath $csvFull)
  if ($rawLines.Count -gt 1) {
    $importJson = & $py "tools/youtube_event_import_csv.py" "--csv" $CsvPath "--out" $EventsOut
    try {
      $parsed = $importJson | ConvertFrom-Json
      $imported = [int]($parsed.added)
    } catch {}
  }
}

# Always refresh metrics in real-events mode (no synthetic injection).
& "C:\Program Files\PowerShell\7\pwsh.exe" "-NoProfile" "-ExecutionPolicy" "Bypass" "-File" $checkpoint | Out-Null

$snapshot = [ordered]@{
  timestamp_local = (Get-Date).ToString("o")
  csv_path = $CsvPath
  events_out = $EventsOut
  imported_rows = $imported
  checkpoint_mode = "real_events"
}

$snapPath = Join-Path $repo "output\autopilot\copy_ab_real_events_last.json"
$snapshot | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $snapPath -Encoding utf8

Write-Output "real_events_checkpoint=ok"
Write-Output ("imported_rows=" + $imported)
Write-Output ("snapshot=" + $snapPath)
