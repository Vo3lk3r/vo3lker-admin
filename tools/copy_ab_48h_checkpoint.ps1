param(
  [string]$AbReport = "output/autopilot/copy_ab_report.json",
  [string]$Events = "output/autopilot/conversion_events.jsonl",
  [switch]$InjectSynthetic
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path -LiteralPath ".").Path
$py = Join-Path $repo ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $AbReport)) {
  throw "missing_ab_report: $AbReport"
}

$ab = Get-Content -LiteralPath $AbReport -Raw | ConvertFrom-Json
$rows = @($ab.rows)
if ($rows.Count -eq 0) {
  throw "ab_rows_empty"
}

if ($InjectSynthetic) {
  foreach ($r in $rows) {
    $runId = [string]$r.run_id
    if ([string]::IsNullOrWhiteSpace($runId)) { continue }
    & $py "tools/youtube_live_event_capture.py" "--run-id" $runId "--event" "click" "--source" "description" | Out-Null
    & $py "tools/youtube_live_event_capture.py" "--run-id" $runId "--event" "lead" "--source" "description" | Out-Null
  }
}

& $py "tools/youtube_conversion_report.py" "--window" "40" "--json-out" "output/autopilot/conversion_report.json" "--md-out" "output/autopilot/conversion_report.md" | Out-Null
& $py "tools/youtube_conversion_report.py" "--window" "40" "--tier-filter" "live" "--json-out" "output/autopilot/conversion_report_live.json" "--md-out" "output/autopilot/conversion_report_live.md" | Out-Null

$eventsRows = @()
if (Test-Path -LiteralPath $Events) {
  foreach ($line in (Get-Content -LiteralPath $Events)) {
    if (-not [string]::IsNullOrWhiteSpace($line)) {
      try { $eventsRows += ($line | ConvertFrom-Json) } catch {}
    }
  }
}

$runIds = @($rows | ForEach-Object { [string]$_.run_id })
$variantByRun = @{}
foreach ($r in $rows) { $variantByRun[[string]$r.run_id] = [string]$r.variant }

$stats = @{
  "A" = [ordered]@{ clicks = 0; leads = 0; sales = 0; revenue = 0.0 }
  "B" = [ordered]@{ clicks = 0; leads = 0; sales = 0; revenue = 0.0 }
}

foreach ($e in $eventsRows) {
  $rid = [string]$e.run_id
  if ($runIds -notcontains $rid) { continue }
  $variant = [string]$variantByRun[$rid]
  if (-not $stats.ContainsKey($variant)) { continue }
  $ev = [string]$e.event
  if ($ev -eq "click") { $stats[$variant].clicks++ }
  elseif ($ev -eq "lead") { $stats[$variant].leads++ }
  elseif ($ev -eq "sale") {
    $stats[$variant].sales++
    $stats[$variant].revenue += [double]($e.value)
  }
}

$summary = @()
foreach ($k in @("A", "B")) {
  $c = [double]$stats[$k].clicks
  $l = [double]$stats[$k].leads
  $s = [double]$stats[$k].sales
  $summary += [ordered]@{
    variant = $k
    clicks = [int]$c
    leads = [int]$l
    sales = [int]$s
    revenue = [math]::Round([double]$stats[$k].revenue, 2)
    click_to_lead_rate = if ($c -gt 0) { [math]::Round($l / $c, 3) } else { 0.0 }
    lead_to_sale_rate = if ($l -gt 0) { [math]::Round($s / $l, 3) } else { 0.0 }
  }
}

$winner = "tie"
if ($summary[0].click_to_lead_rate -gt $summary[1].click_to_lead_rate) { $winner = "A" }
elseif ($summary[1].click_to_lead_rate -gt $summary[0].click_to_lead_rate) { $winner = "B" }

$progress = [ordered]@{
  generated_at = (Get-Date).ToString("o")
  scope = "copy_ab_10_runs"
  run_count = $runIds.Count
  synthetic_injection = [bool]$InjectSynthetic
  summary = $summary
  provisional_winner = $winner
  note = if ($InjectSynthetic) { "Synthetic events enabled for dry checks only." } else { "Real-events mode; no synthetic event injection." }
}

$progressJson = "output/autopilot/copy_ab_48h_progress.json"
$progressMd = "output/autopilot/copy_ab_48h_progress.md"
$progress | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $progressJson -Encoding utf8

$md = @(
  "# Copy A/B 48h Progress",
  "",
  ("- generated_at: " + (Get-Date).ToString("yyyy-MM-dd HH:mm")),
  ("- run_count: " + $runIds.Count),
  ""
)
foreach ($s in $summary) {
  $md += ("- variant={0} clicks={1} leads={2} sales={3} c2l={4} l2s={5} revenue={6}" -f $s.variant, $s.clicks, $s.leads, $s.sales, $s.click_to_lead_rate, $s.lead_to_sale_rate, $s.revenue)
}
$md += ""
$md += ("- provisional_winner: " + $winner)
Set-Content -LiteralPath $progressMd -Value $md -Encoding utf8

Write-Output "checkpoint=ok"
Write-Output ("progress_json=" + $progressJson)
Write-Output ("progress_md=" + $progressMd)
