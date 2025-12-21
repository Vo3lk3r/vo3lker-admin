[CmdletBinding()]
param(
  [string]$Date = (Get-Date -Format 'yyyy-MM-dd'),
  [ValidateSet('standard','lite')]
  [string]$Mode = 'standard',
  [string]$OutDir = 'output/daily'
)

$ErrorActionPreference = 'Stop'

function New-Dir {
  param([Parameter(Mandatory = $true)][string]$Path)
  if (-not (Test-Path -LiteralPath $Path)) {
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
  }
}

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  $outAbs = Join-Path $root $OutDir
  New-Dir -Path $outAbs

  $reportPath = Join-Path $outAbs ("DAILY_{0}.md" -f $Date)

  $branch = ''
  $head = ''
  try { $branch = (& git -C $root rev-parse --abbrev-ref HEAD 2>$null).Trim() } catch {}
  try { $head = (& git -C $root rev-parse HEAD 2>$null).Trim() } catch {}

  $gitStatus = 'unknown'
  try {
    $short = (& git -C $root status --short 2>$null)
    $gitStatus = if ($short) { 'dirty' } else { 'clean' }
  }
  catch { $gitStatus = 'n/a' }

  function Try-ReadJson([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    try { return Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json } catch { return $null }
  }

  $lastAutopilot = Try-ReadJson (Join-Path $root 'output/AUTOPILOT_SUMMARY.json')
  $statepackLast = Try-ReadJson (Join-Path $root 'output/statepack_last.json')
  $casepackLast = Try-ReadJson (Join-Path $root 'output/casepacks/casepack_last.json')

  $regs = Join-Path $root '01_SYSTEM/registers'
  function Reg-Stats([string]$File, [string]$Kind) {
    $p = Join-Path $regs $File
    $defaults = @{ total = 0; open = 0; closed = 0; due7 = 0; overdue = 0 }
    if (-not (Test-Path -LiteralPath $p)) { return $defaults + @{ warn = "$Kind missing" } }

    $rows = @(Import-Csv -LiteralPath $p | Where-Object { $_ })
    if (-not $rows -or $rows.Count -eq 0) { return $defaults + @{ warn = "$Kind empty" } }

    switch ($Kind) {
      'legal_cases' {
        $total = $rows.Count
        $open = ($rows | Where-Object {
          $status = $_.status
          -not $status -or $status -notmatch 'closed'
        }).Count
        $closed = [Math]::Max(0, $total - $open)
        return @{ total = $total; open = $open; closed = $closed }
      }
      'deadlines' {
        $today = [datetime]::Today
        $due7 = ($rows | Where-Object {
          [datetime]$dt = [datetime]::MinValue
          if (-not [datetime]::TryParse($_.due_date, [ref]$dt)) { return $false }
          ($dt -le $today.AddDays(7)) -and ($dt -ge $today)
        }).Count
        $over = ($rows | Where-Object {
          [datetime]$dt = [datetime]::MinValue
          if (-not [datetime]::TryParse($_.due_date, [ref]$dt)) { return $false }
          $dt -lt $today
        }).Count
        return @{ due7 = $due7; overdue = $over }
      }
      'tasks' {
        $open = ($rows | Where-Object {
          $status = $_.status
          -not $status -or $status -notmatch 'done|closed'
        }).Count
        $today = [datetime]::Today
        $due7 = ($rows | Where-Object {
          [datetime]$dt = [datetime]::MinValue
          if (-not [datetime]::TryParse($_.due_date, [ref]$dt)) { return $false }
          ($dt -le $today.AddDays(7)) -and ($dt -ge $today)
        }).Count
        return @{ open = $open; due7 = $due7 }
      }
      default { return $defaults }
    }
  }

  $legalStats = Reg-Stats 'legal_cases.csv' 'legal_cases'
  $deadlineStats = Reg-Stats 'deadlines.csv' 'deadlines'
  $taskStats = Reg-Stats 'tasks.csv' 'tasks'

  $northStar = "(no BASE_SYSTEM.md found)"
  $basePath = Join-Path $root '01_SYSTEM/base/BASE_SYSTEM.md'
  if (Test-Path -LiteralPath $basePath) {
    $line = (Get-Content $basePath | Where-Object { $_.Trim() } | Select-Object -First 1)
    if ($line) { $northStar = $line.Trim() }
  }

  $nextActions = @()
  if ($deadlineStats.overdue -gt 0) { $nextActions += "P0: $($deadlineStats.overdue) overdue deadlines - check immediately" }
  if ($deadlineStats.due7 -gt 0) { $nextActions += "Deadlines in 7 days: $($deadlineStats.due7) prep now" }
  if ($legalStats.open -gt 0) { $nextActions += "Open cases: $($legalStats.open) review" }
  if ($taskStats.open -gt 0) { $nextActions += "Open tasks: $($taskStats.open) (due in 7 days: $($taskStats.due7))" }
  if (-not $nextActions) {
    $fallbacks = @()
    $baseCases = Get-ChildItem -Path (Join-Path $root '01_SYSTEM/registers') -Filter 'legal_cases.csv' -ErrorAction SilentlyContinue
    if ($baseCases) { $fallbacks += "Review legal_cases register for updates" }
    $baseDeadlines = Get-ChildItem -Path (Join-Path $root '01_SYSTEM/registers') -Filter 'deadlines.csv' -ErrorAction SilentlyContinue
    if ($baseDeadlines) { $fallbacks += "Confirm deadlines.csv is current" }
    if (-not $fallbacks) { $fallbacks = @("Review BASE_SYSTEM.md and set today's top priority") }
    $nextActions = $fallbacks
  }
  $nextActions = $nextActions | Select-Object -First 5

  $report = @()
  $report += "# Daily Report ($Date)"
  $report += ""
  $report += "- Repo: $root"
  $report += "- Branch: $branch"
  $report += "- HEAD: $head"
  $report += ""
  $report += "## System Status"
  $report += "- git status: $gitStatus"
  $report += "- last autopilot: $($lastAutopilot?.timestamp ?? 'n/a')"
  $report += "- statepack: $($statepackLast?.path ?? 'n/a')"
  $report += "- casepack: $($casepackLast?.path ?? 'n/a')"
  $report += ""
  $report += "## Registers Snapshot"
  $report += "- legal_cases: total=$($legalStats.total ?? 'n/a') open=$($legalStats.open ?? 'n/a') closed=$($legalStats.closed ?? 'n/a')"
  $report += "- deadlines: due_7d=$($deadlineStats.due7 ?? 'n/a') overdue=$($deadlineStats.overdue ?? 'n/a')"
  $report += "- tasks: open=$($taskStats.open ?? 'n/a') due_7d=$($taskStats.due7 ?? 'n/a')"
  $report += ""
  $report += "## Today's North Star"
  $report += "- $northStar"
  $report += ""
  $report += "## Next Actions (Top 5)"
  foreach ($a in $nextActions) { $report += "- $a" }
  $report += ""

  $tgSummary = @()
  $configPath = Join-Path $root '01_SYSTEM/base/CONNECTOR_CONFIG.json'
  $tgEnabled = $false
  if (Test-Path -LiteralPath $configPath) {
    try {
      $cfg = Get-Content $configPath -Raw | ConvertFrom-Json
      if ($cfg.telegram.enabled -eq $true) { $tgEnabled = $true }
    }
    catch {}
  }
  if ($tgEnabled) {
    $tgSummary += "Daily $Date"
    $tgSummary += "git: $gitStatus ($branch)"
    $tgSummary += "autopilot: $($lastAutopilot?.timestamp ?? 'n/a')"
    $tgSummary += "statepack: $($statepackLast?.path ?? 'n/a')"
    $tgSummary += "casepack: $($casepackLast?.path ?? 'n/a')"
    $tgSummary += "cases open=$($legalStats.open ?? 'n/a'), deadlines due7=$($deadlineStats.due7 ?? 'n/a')"
    $tgSummary += "north star: $northStar"
  }

  $report | Set-Content -LiteralPath $reportPath -Encoding UTF8

  $lastJson = @{
    path     = $reportPath
    ts       = (Get-Date).ToString('o')
    git_head = $head
    branch   = $branch
  }
  Set-Content -LiteralPath (Join-Path $outAbs 'daily_last.json') -Value ($lastJson | ConvertTo-Json -Depth 5) -Encoding UTF8

  if ($tgEnabled) {
    $tgPath = Join-Path $outAbs ("DAILY_{0}_telegram.txt" -f $Date)
    $tgSummary | Set-Content -LiteralPath $tgPath -Encoding UTF8
  }

  Write-Host "DAILY_REPORT_PATH=$reportPath" -ForegroundColor Cyan
}
finally {
  Pop-Location
}
