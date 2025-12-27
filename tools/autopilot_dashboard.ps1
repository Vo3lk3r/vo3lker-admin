param(
  [Parameter(Mandatory = $true)][string]$RepoRoot
)

$ErrorActionPreference = "Stop"

# Ensure RepoRoot exists
if (-not (Test-Path -LiteralPath $RepoRoot)) {
  $html = @"
<!doctype html><html><head><meta charset="utf-8"><title>Vo3lk3r Autopilot Dashboard</title></head>
<body style="font-family:Segoe UI,Arial,sans-serif;padding:16px">
<h2>Vo3lk3r Autopilot Dashboard</h2>
<p style='color:red'>Error: RepoRoot path '$RepoRoot' does not exist.</p>
</body></html>
"@
  $outDir = "output/autopilot_scheduled"
  New-Item -ItemType Directory -Force $outDir | Out-Null
  $dashPath = Join-Path $outDir "LAST_DASHBOARD.html"
  $html | Set-Content -Encoding UTF8 $dashPath
  exit 0
}

$RepoRoot = (Resolve-Path -LiteralPath $RepoRoot).Path
Set-Location -LiteralPath $RepoRoot

$outDir = Join-Path $RepoRoot "output\autopilot_scheduled"
New-Item -ItemType Directory -Force $outDir | Out-Null

$summaryPath = Join-Path $outDir "LAST_SUMMARY.json"
$dashPath = Join-Path $outDir "LAST_DASHBOARD.html"
$mdPath = Join-Path $outDir "LAST_SUMMARY.md"

# Validate LAST_SUMMARY.json
if (-not (Test-Path -LiteralPath $summaryPath)) {
  $html = @"
<!doctype html><html><head><meta charset="utf-8"><title>Vo3lk3r Autopilot Dashboard</title></head>
<body style="font-family:Segoe UI,Arial,sans-serif;padding:16px">
<h2>Vo3lk3r Autopilot Dashboard</h2>
<p>No summary yet; run scheduled runner.</p>
</body></html>
"@
  $html | Set-Content -LiteralPath $dashPath -Encoding UTF8
  exit 0
}

try {
  $sum = Get-Content -LiteralPath $summaryPath -Raw | ConvertFrom-Json
}
catch {
  $html = @"
<!doctype html><html><head><meta charset="utf-8"><title>Vo3lk3r Autopilot Dashboard</title></head>
<body style="font-family:Segoe UI,Arial,sans-serif;padding:16px">
<h2>Vo3lk3r Autopilot Dashboard</h2>
<p>LAST_SUMMARY.json is invalid. Please check the file for errors.</p>
</body></html>
"@
  $html | Set-Content -LiteralPath $dashPath -Encoding UTF8
  exit 0
}

# Status
$status = if ($sum.status) { $sum.status.ToString().ToLowerInvariant() } else { "" }
$ok = ($status -eq "ok") -and ($sum.fail_signals -ne $true)
if ($sum.verify_ok -eq $false) { $ok = $false }
$badgeBg = if ($ok) { "#0b6" } else { "#c00" }
$badgeTx = if ($ok) { "OK" } else { "FAIL" }

# helpers
function HtmlEscape([string]$s) {
  if ($null -eq $s) { return "" }
  return ($s -replace '&', '&amp;' -replace '<', '&lt;' -replace '>', '&gt;' -replace '"', '&quot;' -replace "'", "&#39;")
}
function ToAbs([string]$p) {
  if (-not $p) { return "" }
  if ([System.IO.Path]::IsPathRooted($p)) { return $p }
  return (Join-Path $RepoRoot $p)
}
function FileLink([string]$p) {
  if (-not $p) { return "" }
  $abs = ToAbs $p
  $u = "file:///" + ($abs -replace '\\', '/')
  return "<a href='$u'>" + (HtmlEscape $abs) + "</a>"
}
function MB([double]$b) { [math]::Round(($b / 1MB), 1) }

$createdRaw = if ($sum.created_at) { $sum.created_at } elseif ($sum.timestamp) { $sum.timestamp } else { "" }
$created = HtmlEscape $createdRaw
$logLink = FileLink $sum.log_path
$runLink = FileLink $sum.run_dir
$sumLink = FileLink $summaryPath
$mdLink = if (Test-Path -LiteralPath $mdPath) { FileLink $mdPath } else { "" }

# Artifacts table
$rows = ""
if ($sum.artifacts) {
  foreach ($a in $sum.artifacts) {
    $p = ToAbs $a.path
    $mb = MB ([double]$a.bytes)
    $lw = HtmlEscape $a.last_write
    $rows += "<tr><td style='padding:6px;border-bottom:1px solid #eee'>$mb</td><td style='padding:6px;border-bottom:1px solid #eee'>$lw</td><td style='padding:6px;border-bottom:1px solid #eee'>" + (FileLink $p) + "</td></tr>`n"
  }
}
else {
  $rows = "<tr><td colspan='3' style='padding:6px'>No artifacts listed.</td></tr>"
}

# Event log on fail (last 10)
$eventHtml = ""
if (-not $ok -and $IsWindows) {
  try {
    $events = Get-WinEvent -FilterHashtable @{ LogName = 'Application'; ProviderName = 'VO3LK3R_AUTOPILOT' } -MaxEvents 10 -ErrorAction Stop
    if ($events) {
      $evRows = ""
      foreach ($e in $events) {
        $t = HtmlEscape ($e.TimeCreated.ToString("o"))
        $lvl = HtmlEscape $e.LevelDisplayName
        $msg = HtmlEscape $e.Message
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
  catch {
    Write-Warning "Failed to retrieve Event Log entries. Proceeding without Event Log details."
  }
}

# Ensure HTML is always written
if (-not (Test-Path -LiteralPath $summaryPath)) {
  $html = @"
<!doctype html><html><head><meta charset="utf-8"><title>Vo3lk3r Autopilot Dashboard</title></head>
<body style="font-family:Segoe UI,Arial,sans-serif;padding:16px">
<h2>Vo3lk3r Autopilot Dashboard</h2>
<p>No summary yet; run scheduled runner.</p>
</body></html>
"@
  $html | Set-Content -LiteralPath $dashPath -Encoding UTF8
  Write-Host "Warning: LAST_SUMMARY.json is missing. Placeholder dashboard created."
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
      <li>LAST_SUMMARY.md: $mdLink</li>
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

$html | Set-Content -LiteralPath $dashPath -Encoding UTF8

# Console diagnostics summary
Write-Host "=== VO3LK3R AUTOPILOT DIAGNOSTICS ==="
Write-Host ("Status: {0}" -f $badgeTx)
Write-Host ("Last summary: {0}" -f $created)
Write-Host ("LAST_SUMMARY.json: {0}" -f $summaryPath)
Write-Host ("LAST_SUMMARY.md: {0}" -f $mdPath)
Write-Host ("Latest log: {0}" -f (ToAbs $sum.log_path))
Write-Host ("Latest run dir: {0}" -f (ToAbs $sum.run_dir))
Write-Host "Artifacts (latest first):"
if ($sum.artifacts) {
  foreach ($a in $sum.artifacts) {
    $mb = MB ([double]$a.bytes)
    Write-Host (" - {0} MB | {1} | {2}" -f $mb, $a.last_write, (ToAbs $a.path))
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
