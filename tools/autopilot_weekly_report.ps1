<#
    tools\autopilot_weekly_report.ps1
    Generate a weekly report (MD + HTML) for scheduled autopilot runs.
    - Inputs: autopilot_*.log (last N days), LAST_SUMMARY.json, LAST_DASHBOARD.html, event log (VO3LK3R_AUTOPILOT)
    - Outputs: WEEKLY_REPORT.md, WEEKLY_REPORT.html in output/autopilot_scheduled
    - No network, robust parsing, deterministic ordering
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory)]
  [string]$RepoRoot,
  [int]$Days = 7,
  [int]$MaxLogs = 200,
  [string]$OutDir = "output/autopilot_scheduled"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Root = (Resolve-Path $RepoRoot).Path
$OutPath = Join-Path $Root $OutDir
if (!(Test-Path $OutPath)) { New-Item -ItemType Directory -Path $OutPath | Out-Null }

$Now = Get-Date
$DateTo = $Now.Date
$DateFrom = $DateTo.AddDays(-$Days + 1)

# 1. Gather log files
$LogPattern = "autopilot_*.log"
$LogFiles = Get-ChildItem -Path $OutPath -Filter $LogPattern | Where-Object { $_.LastWriteTime -ge $DateFrom -and $_.LastWriteTime -le $DateTo } | Sort-Object LastWriteTime -Descending | Select-Object -First $MaxLogs

$TotalRuns = $LogFiles.Count
$FailRegex = 'FAIL|ERROR|Exception|Traceback|throw'
$Fails = @()
$Passes = 0
$FailCount = 0
$FailDetails = @()

foreach ($Log in $LogFiles) {
  $Content = Get-Content $Log.FullName -Raw -ErrorAction SilentlyContinue
  if ($Content -match $FailRegex) {
    $Fails += $Log
    $FailCount++
    # Extract up to 3 error blocks (context: 3 lines before/after)
    $ErrBlocks = Select-String -Path $Log.FullName -Pattern $FailRegex -Context 3, 3 | Select-Object -First 3
    $FailDetails += @{ Log = $Log.Name; Blocks = $ErrBlocks }
  }
  else {
    $Passes++
  }
}
$PassRate = if ($TotalRuns -gt 0) { [math]::Round(100 * $Passes / $TotalRuns, 1) } else { 0 }

# 2. Find latest run metadata
$LatestSummary = Join-Path $OutPath 'LAST_SUMMARY.json'
$LatestDashboard = Join-Path $OutPath 'LAST_DASHBOARD.html'
$LatestLog = $LogFiles | Select-Object -First 1

# 3. Artifacts summary
$AutopilotDir = Join-Path $Root 'output/autopilot'
$Artifacts = @()
if (Test-Path $AutopilotDir) {
  $NewestRunDir = Get-ChildItem -Path $AutopilotDir -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($NewestRunDir) {
    $Artifacts = Get-ChildItem -Path $NewestRunDir.FullName -File | Where-Object { $_.Extension -in '.zip', '.pdf', '.json' } | Sort-Object LastWriteTime -Descending | Select-Object -First 20 | ForEach-Object {
      [PSCustomObject]@{
        Name      = $_.Name
        SizeMB    = [math]::Round($_.Length / 1MB, 2)
        Timestamp = $_.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')
      }
    }
  }
}
# Exports summary
$ExportsDir = Join-Path $Root 'exports'
$ExportZips = @()
if (Test-Path $ExportsDir) {
  $ExportZips = Get-ChildItem -Path $ExportsDir -Filter '*.zip' | Sort-Object LastWriteTime -Descending | Select-Object -First 10 | ForEach-Object {
    [PSCustomObject]@{
      Name      = $_.Name
      SizeMB    = [math]::Round($_.Length / 1MB, 2)
      Timestamp = $_.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss')
    }
  }
}

# 4. Event log (last 20 fails)
$EventLogFails = @()
if ($FailCount -gt 0) {
  try {
    $EventLogFails = Get-WinEvent -LogName Application -ProviderName 'VO3LK3R_AUTOPILOT' -MaxEvents 100 | Where-Object { $_.LevelDisplayName -eq 'Error' -or $_.LevelDisplayName -eq 'Critical' } | Select-Object -First 20
  }
  catch {}
}

# 5. Write WEEKLY_REPORT.md
$MdPath = Join-Path $OutPath 'WEEKLY_REPORT.md'
$Md = @()
$Md += "# Vo3lk3r Autopilot Weekly Report"
$Md += ""
$Md += "**Period:** $($DateFrom.ToString('yyyy-MM-dd')) to $($DateTo.ToString('yyyy-MM-dd'))"
$Md += ""
$Md += "**Total Runs:** $TotalRuns  "
$Md += "**Fails:** $FailCount  "
$Md += "**Pass Rate:** $PassRate%  "
$Md += ""
$Md += "## Latest Run"
if (Test-Path $LatestSummary) { $Md += "- [LAST_SUMMARY.json](LAST_SUMMARY.json)" }
if (Test-Path $LatestDashboard) { $Md += "- [LAST_DASHBOARD.html](LAST_DASHBOARD.html)" }
if ($LatestLog) { $Md += "- [Newest Log]($($LatestLog.Name))" }
$Md += ""
$Md += "## Recent Artifacts (Autopilot)"
if ($Artifacts.Count -gt 0) {
  $Md += "| Name | Size (MB) | Timestamp |"
  $Md += "|------|----------|-----------|"
  foreach ($a in $Artifacts) {
    $Md += "| $($a.Name) | $($a.SizeMB) | $($a.Timestamp) |"
  }
}
else {
  $Md += "_No recent artifacts found._"
}
$Md += ""
$Md += "## Recent Export Bundles"
if ($ExportZips.Count -gt 0) {
  $Md += "| Name | Size (MB) | Timestamp |"
  $Md += "|------|----------|-----------|"
  foreach ($e in $ExportZips) {
    $Md += "| $($e.Name) | $($e.SizeMB) | $($e.Timestamp) |"
  }
}
else {
  $Md += "_No recent export bundles found._"
}
$Md += ""
$Md += "## Fail Highlights"
if ($FailDetails.Count -gt 0) {
  foreach ($fd in $FailDetails) {
    $Md += "### $($fd.Log)"
    foreach ($b in $fd.Blocks) {
      $Md += "```"
            $Md += $b.Context.PreContext
            $Md += $b.Line
            $Md += $b.Context.PostContext
            $Md += "```"
    }
  }
}
else {
  $Md += "_No fails detected in this period._"
}
$Md += ""
if ($EventLogFails.Count -gt 0) {
  $Md += "## Event Log: Last 20 Failures"
  foreach ($ev in $EventLogFails) {
    $Md += "- $($ev.TimeCreated): $($ev.Message)"
  }
}
$Md | Set-Content -Path $MdPath -Encoding UTF8

# 6. Write WEEKLY_REPORT.html
$HtmlPath = Join-Path $OutPath 'WEEKLY_REPORT.html'
$Badge = if ($FailCount -eq 0) { '<span style="color:white;background:green;padding:2px 8px;border-radius:6px;">OK</span>' } else { '<span style="color:white;background:#c00;padding:2px 8px;border-radius:6px;">FAIL</span>' }
$Html = @"
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Vo3lk3r Autopilot Weekly Report</title>
<style>
body { font-family: Segoe UI, Arial, sans-serif; margin: 2em; background: #f8f8fa; color: #222; }
h1 { color: #2a3; }
table { border-collapse: collapse; width: 100%; margin-bottom: 1em; }
th, td { border: 1px solid #ccc; padding: 6px 10px; }
th { background: #eee; }
pre { background: #222; color: #fff; padding: 8px; border-radius: 6px; overflow-x: auto; }
.badge { font-weight: bold; }
</style>
</head>
<body>
<h1>Vo3lk3r Autopilot Weekly Report $Badge</h1>
<p><b>Period:</b> $($DateFrom.ToString('yyyy-MM-dd')) to $($DateTo.ToString('yyyy-MM-dd'))</p>
<p><b>Total Runs:</b> $TotalRuns<br><b>Fails:</b> $FailCount<br><b>Pass Rate:</b> $PassRate%</p>
<h2>Latest Run</h2>
<ul>
"@
if (Test-Path $LatestSummary) { $Html += "<li><a href='LAST_SUMMARY.json'>LAST_SUMMARY.json</a></li>" }
if (Test-Path $LatestDashboard) { $Html += "<li><a href='LAST_DASHBOARD.html'>LAST_DASHBOARD.html</a></li>" }
if ($LatestLog) { $Html += "<li><a href='$($LatestLog.Name)'>Newest Log</a></li>" }
$Html += "</ul>"
$Html += "<h2>Recent Artifacts (Autopilot)</h2>"
if ($Artifacts.Count -gt 0) {
  $Html += "<table><tr><th>Name</th><th>Size (MB)</th><th>Timestamp</th></tr>"
  foreach ($a in $Artifacts) {
    $Html += "<tr><td>$($a.Name)</td><td>$($a.SizeMB)</td><td>$($a.Timestamp)</td></tr>"
  }
  $Html += "</table>"
}
else {
  $Html += "<p><i>No recent artifacts found.</i></p>"
}
$Html += "<h2>Recent Export Bundles</h2>"
if ($ExportZips.Count -gt 0) {
  $Html += "<table><tr><th>Name</th><th>Size (MB)</th><th>Timestamp</th></tr>"
  foreach ($e in $ExportZips) {
    $Html += "<tr><td>$($e.Name)</td><td>$($e.SizeMB)</td><td>$($e.Timestamp)</td></tr>"
  }
  $Html += "</table>"
}
else {
  $Html += "<p><i>No recent export bundles found.</i></p>"
}
$Html += "<h2>Fail Highlights</h2>"
if ($FailDetails.Count -gt 0) {
  foreach ($fd in $FailDetails) {
    $Html += "<h3>$($fd.Log)</h3>"
    foreach ($b in $fd.Blocks) {
      $Html += "<pre>"
      $Html += ($b.Context.PreContext -join "`n")
      $Html += "`n" + $b.Line + "`n"
      $Html += ($b.Context.PostContext -join "`n")
      $Html += "</pre>"
    }
  }
}
else {
  $Html += "<p><i>No fails detected in this period.</i></p>"
}
if ($EventLogFails.Count -gt 0) {
  $Html += "<h2>Event Log: Last 20 Failures</h2><ul>"
  foreach ($ev in $EventLogFails) {
    $Html += "<li>$($ev.TimeCreated): $($ev.Message)</li>"
  }
  $Html += "</ul>"
}
$Html += "</body></html>"
$Html | Set-Content -Path $HtmlPath -Encoding UTF8

Write-Host "WEEKLY_REPORT.md and WEEKLY_REPORT.html generated in $OutPath" -ForegroundColor Green

