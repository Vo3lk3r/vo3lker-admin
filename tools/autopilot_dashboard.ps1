param(
  [Parameter(Mandatory = $true)][string]$RepoRoot
)

$ErrorActionPreference = "Stop"
Set-Location $RepoRoot

$outDir = Join-Path $RepoRoot "output\autopilot_scheduled"
New-Item -ItemType Directory -Force $outDir | Out-Null

$summaryPath = Join-Path $outDir "LAST_SUMMARY.json"
$dashPath = Join-Path $outDir "LAST_DASHBOARD.html"
$txtPath = Join-Path $outDir "LAST_SUMMARY.txt"

if (-not (Test-Path $summaryPath)) {
  $html = @"
<!doctype html><html><head><meta charset="utf-8"><title>Vo3lk3r Autopilot Dashboard</title></head>
<body style="font-family:Segoe UI,Arial,sans-serif;padding:16px">
<h2>Vo3lk3r Autopilot Dashboard</h2>
<p>No LAST_SUMMARY.json found yet.</p>
</body></html>
"@
  $html | Set-Content -Encoding UTF8 $dashPath
  Write-Host "No LAST_SUMMARY.json found yet."
  exit 0
}

$sum = Get-Content -Raw $summaryPath | ConvertFrom-Json

# Status
$ok = ($sum.verify_ok -eq $true) -and ($sum.fail_signals -ne $true)
$badgeBg = if ($ok) { "#0b6" } else { "#c00" }
$badgeTx = if ($ok) { "OK" } else { "FAIL" }

# helpers
function H([string]$s) {
  if ($null -eq $s) { return "" }
  return ($s -replace '&', '&amp;' -replace '<', '&lt;' -replace '>', '&gt;' -replace '"', '&quot;' -replace "'", "&#39;")
}
function FileLink([string]$p) {
  if (-not $p) { return "" }
  $u = "file:///" + ($p -replace '\\', '/')
  return "<a href='$u'>" + (H $p) + "</a>"
}
function MB([double]$b) { [math]::Round(($b / 1MB), 1) }

$created = H $sum.created_at
$logLink = FileLink $sum.log_path
$runLink = FileLink $sum.run_dir
$sumLink = FileLink $summaryPath
$txtLink = if (Test-Path $txtPath) { FileLink $txtPath } else { "" }

# Artifacts table
$rows = ""
if ($sum.artifacts) {
  foreach ($a in $sum.artifacts) {
    $p = $a.path
    $mb = MB ([double]$a.bytes)
    $lw = H $a.last_write
    $rows += "<tr><td style='padding:6px;border-bottom:1px solid #eee'>$mb</td><td style='padding:6px;border-bottom:1px solid #eee'>$lw</td><td style='padding:6px;border-bottom:1px solid #eee'>" + (FileLink $p) + "</td></tr>`n"
  }
}
else {
  $rows = "<tr><td colspan='3' style='padding:6px'>No artifacts listed.</td></tr>"
}

# Event log on fail (last 10)
$eventHtml = ""
if (-not $ok) {
  try {
    $events = Get-WinEvent -FilterHashtable @{ LogName = 'Application'; ProviderName = 'VO3LK3R_AUTOPILOT' } -MaxEvents 10 -ErrorAction Stop
    if ($events) {
      $evRows = ""
      foreach ($e in $events) {
        $t = H ($e.TimeCreated.ToString("o"))
        $lvl = H $e.LevelDisplayName
        $msg = H $e.Message
        $evRows += "<tr><td style='padding:6px;border-bottom:1px solid #eee'>$t</td><td style='padding:6px;border-bottom:1px solid #eee'>$lvl</td><td style='padding:6px;border-bottom:1px solid #eee;white-space:pre-wrap'>$msg</td></tr>`n"
      }
      $eventHtml = @"
<h3 style="margin-top:22px">Event Log (VO3LK3R_AUTOPILOT) — last 10</h3>
<table style="border-collapse:collapse;width:100%;font-size:12px">
<tr><th style="text-align:left;padding:6px;border-bottom:2px solid #ddd">Time</th><th style="text-align:left;padding:6px;border-bottom:2px solid #ddd">Level</th><th style="text-align:left;padding:6px;border-bottom:2px solid #ddd">Message</th></tr>
$evRows
</table>
"@
    }
  }
  catch {}
}

$html = @"
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vo3lk3r Autopilot Dashboard</title>
</head>
<body style="font-family:Segoe UI,Arial,sans-serif;padding:16px;background:#fafafa">
  <div style="max-width:1100px;margin:0 auto;background:white;border:1px solid #eee;border-radius:10px;padding:16px">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap">
      <div>
        <h2 style="margin:0">Vo3lk3r Autopilot Dashboard</h2>
        <div style="margin-top:6px;color:#555;font-size:13px">Last summary: $created</div>
      </div>
      <div style="padding:8px 14px;border-radius:999px;background:$badgeBg;color:white;font-weight:700">$badgeTx</div>
    </div>

    <h3 style="margin-top:18px">Quick Links</h3>
    <ul style="line-height:1.8;margin:0;padding-left:18px">
      <li>LAST_SUMMARY.json: $sumLink</li>
      <li>LAST_SUMMARY.txt: $txtLink</li>
      <li>Latest log: $logLink</li>
      <li>Latest run dir: $runLink</li>
    </ul>

    <h3 style="margin-top:18px">Artifacts (latest first)</h3>
    <table style="border-collapse:collapse;width:100%;font-size:12px">
      <tr>
        <th style="text-align:left;padding:6px;border-bottom:2px solid #ddd">MB</th>
        <th style="text-align:left;padding:6px;border-bottom:2px solid #ddd">Last Write</th>
        <th style="text-align:left;padding:6px;border-bottom:2px solid #ddd">Path</th>
      </tr>
      $rows
    </table>

    $eventHtml
  </div>
</body>
</html>
"@

$html | Set-Content -Encoding UTF8 $dashPath

# Console diagnostics summary
Write-Host "=== VO3LK3R AUTOPILOT DIAGNOSTICS ==="
Write-Host ("Status: {0}" -f $badgeTx)
Write-Host ("Last summary: {0}" -f $created)
Write-Host ("LAST_SUMMARY.json: {0}" -f $summaryPath)
Write-Host ("LAST_SUMMARY.txt: {0}" -f $txtPath)
Write-Host ("Latest log: {0}" -f $sum.log_path)
Write-Host ("Latest run dir: {0}" -f $sum.run_dir)
Write-Host "Artifacts (latest first):"
if ($sum.artifacts) {
  foreach ($a in $sum.artifacts) {
    $mb = MB ([double]$a.bytes)
    Write-Host (" - {0} MB | {1} | {2}" -f $mb, $a.last_write, $a.path)
  }
}
else {
  Write-Host " (none)"
}
if (-not $ok -and $eventHtml) {
  Write-Host "\nRecent Event Log Entries:"
  try {
    $events = Get-WinEvent -FilterHashtable @{ LogName = 'Application'; ProviderName = 'VO3LK3R_AUTOPILOT' } -MaxEvents 10 -ErrorAction Stop
    foreach ($e in $events) {
      Write-Host ("[{0}] {1}: {2}" -f $e.TimeCreated, $e.LevelDisplayName, $e.Message)
    }
  }
  catch {}
}
Write-Host ("\nHTML dashboard written to: {0}" -f $dashPath)
exit 0
