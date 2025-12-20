param(
  [Parameter(Mandatory = $true)][string]$RepoRoot
)

$ErrorActionPreference = 'Stop'

$repo = (Resolve-Path -LiteralPath $RepoRoot).Path
$outDir = Join-Path $repo 'output\autopilot_scheduled'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$summaryPath = Join-Path $outDir 'LAST_SUMMARY.json'
$dashPath = Join-Path $outDir 'LAST_DASHBOARD.html'

if (-not (Test-Path -LiteralPath $summaryPath)) {
  $html = @"
<!doctype html><html><head><meta charset="utf-8"><title>Vo3lk3r Autopilot Dashboard</title></head>
<body style="font-family:Segoe UI,Arial,sans-serif;padding:16px">
<h2>Vo3lk3r Autopilot Dashboard</h2>
<p>No summary yet; run scheduled runner.</p>
</body></html>
"@
  $html | Set-Content -LiteralPath $dashPath -Encoding UTF8
  Write-Host "[INFO] Placeholder dashboard written (no summary yet)." -ForegroundColor Yellow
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
<p>LAST_SUMMARY.json is invalid. Please re-run the scheduled runner.</p>
</body></html>
"@
  $html | Set-Content -LiteralPath $dashPath -Encoding UTF8
  Write-Host "[WARN] Summary invalid; placeholder dashboard written." -ForegroundColor Yellow
  exit 0
}

$status = $sum.status
$created = $sum.created_at
$logLink = $sum.log_path
$runDir = $sum.run_dir

$rows = ""
if ($sum.artifacts) {
  foreach ($a in $sum.artifacts) {
    $mb = if ($a.bytes) { [math]::Round([double]$a.bytes / 1MB, 1) } else { '' }
    $rows += "<tr><td style='padding:6px;border-bottom:1px solid #eee'>$mb</td><td style='padding:6px;border-bottom:1px solid #eee'>$($a.last_write)</td><td style='padding:6px;border-bottom:1px solid #eee'>$($a.path)</td></tr>`n"
  }
}
else {
  $rows = "<tr><td colspan='3' style='padding:6px'>No artifacts listed.</td></tr>"
}

$html = @"
<!doctype html><html><head><meta charset="utf-8"><title>Vo3lk3r Autopilot Dashboard</title></head>
<body style="font-family:Segoe UI,Arial,sans-serif;padding:16px;background:#fafafa">
  <div style="max-width:900px;margin:0 auto;background:white;border:1px solid #eee;border-radius:10px;padding:16px">
    <h2 style="margin-top:0">Vo3lk3r Autopilot Dashboard</h2>
    <p>Status: <strong>$status</strong></p>
    <p>Created: $created</p>
    <p>Run dir: $runDir</p>
    <p>Log: $logLink</p>
    <h3>Artifacts</h3>
    <table style="border-collapse:collapse;width:100%;font-size:12px">
      <tr><th style="text-align:left;padding:6px;border-bottom:2px solid #ddd">MB</th><th style="text-align:left;padding:6px;border-bottom:2px solid #ddd">Last Write</th><th style="text-align:left;padding:6px;border-bottom:2px solid #ddd">Path</th></tr>
      $rows
    </table>
  </div>
</body></html>
"@

$html | Set-Content -LiteralPath $dashPath -Encoding UTF8

Write-Host "Dashboard written: $dashPath"
