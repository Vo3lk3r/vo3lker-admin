$ErrorActionPreference = 'Stop'

# Simple KPI generator (no parameters to avoid parsing issues)
$repo = (git rev-parse --show-toplevel 2>$null)
if (-not $repo) { $repo = (Get-Location).Path }

$runsPath = Join-Path $repo '01_SYSTEM\registers\autopilot_runs.csv'
$outPath  = Join-Path $repo 'output\autopilot_scheduled\WEEKLY_KPI.html'

if (-not (Test-Path $runsPath)) { throw "Runs CSV not found: $runsPath" }
$rows = Import-Csv -LiteralPath $runsPath
if (-not $rows) { throw "Runs CSV empty: $runsPath" }

$byDay = @{}
foreach ($r in $rows) {
  $date = $r.ts
  try { $date = [DateTime]::Parse($r.ts).ToString('yyyy-MM-dd') } catch { }
  if (-not $byDay.ContainsKey($date)) {
    $byDay[$date] = [pscustomobject]@{ date=$date; runs=0; built=0; ingested=0; errors=0; fails=0 }
  }
  $row = $byDay[$date]
  $row.runs++
  $bc = 0; [int]::TryParse(($r.built_count    ? $r.built_count    : 0), [ref]$bc) | Out-Null
  $ic = 0; [int]::TryParse(($r.ingested_count ? $r.ingested_count : 0), [ref]$ic) | Out-Null
  $ec = 0; [int]::TryParse(($r.errors_count   ? $r.errors_count   : 0), [ref]$ec) | Out-Null
  $row.built    += $bc
  $row.ingested += $ic
  $row.errors   += $ec
  if ($r.reason_code -ne 'OK' -or ($r.work_done -eq '0')) { $row.fails++ }
}

$rowsTable = $rows | Sort-Object started_at -Descending | Select-Object -First 50
$dayTable  = $byDay.Values | Sort-Object date

function Html-Table($data) {
  $props = $data | Select-Object -First 1 | Get-Member -MemberType NoteProperty | Select-Object -ExpandProperty Name
  $thead = ($props | ForEach-Object { "<th>$_</th>" }) -join ''
  $rowsHtml = @()
  foreach ($r in $data) {
    $cells = @()
    foreach ($p in $props) { $cells += ("<td>{0}</td>" -f ($r.$p)) }
    $rowsHtml += "<tr>$($cells -join '')</tr>"
  }
  return "<table border='1' cellspacing='0' cellpadding='4'><thead><tr>$thead</tr></thead><tbody>$($rowsHtml -join '')</tbody></table>"
}

$html = @"
<html>
<head><meta charset='utf-8'><title>Weekly KPI (Autopilot)</title></head>
<body style='font-family:Segoe UI, Arial, sans-serif'>
<h2>Autopilot Runs (latest)</h2>
$(Html-Table $rowsTable)
<h2>Per Day</h2>
$(Html-Table $dayTable)
<p>Source: $runsPath</p>
</body>
</html>
"@

$outDir = Split-Path -Parent $outPath
if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir -Force | Out-Null }
Set-Content -LiteralPath $outPath -Value $html -Encoding utf8
Write-Host "WEEKLY KPI written: $outPath" -ForegroundColor Green
