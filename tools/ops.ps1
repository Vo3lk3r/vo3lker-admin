[CmdletBinding()]
param(
[ValidateSet('standard','lite')]
[string]$Mode = 'standard',
[switch]$Strict,
[string]$CaseId,
[switch]$SkipDaily,
[int]$TimeBudgetSeconds
)

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$ts = Get-Date -Format 'yyyy-MM-dd_HHmmss'
$opsDir = Join-Path $root 'output/ops'
if (-not (Test-Path -LiteralPath $opsDir)) { New-Item -ItemType Directory -Path $opsDir -Force | Out-Null }
$reportPath = Join-Path $opsDir ("ops_{0}.json" -f $ts)

$defaultBudget = if ($Mode -eq 'lite') { 10 } else { 120 }
if (-not $TimeBudgetSeconds -or $TimeBudgetSeconds -le 0) { $TimeBudgetSeconds = $defaultBudget }

$gitHead = ''
try { $gitHead = (& git -C $root rev-parse HEAD 2>$null).Trim() } catch {}
$gitStatus = ''
try { $gitStatus = (& git -C $root status --short 2>$null); $gitStatus = if ($gitStatus) { 'dirty' } else { 'clean' } } catch { $gitStatus = 'unknown' }

$result = @{
  ts                  = (Get-Date).ToString('o')
  repo_root           = $root
  git_head            = $gitHead
  git_status          = $gitStatus
  mode                = $Mode
  strict              = [bool]$Strict
  time_budget_seconds = $TimeBudgetSeconds
  steps               = @{
    preflight = @{}
    autopilot = @{}
    daily     = @{}
  }
  errors              = @()
}

$overallOk = $true
$started = Get-Date

try {

function Run-Step {
  param(
    [string]$Name,
    [scriptblock]$Block
  )
  try {
    & $Block
  }
  catch {
    throw $_
  }
}

# Preflight
$preflightExit = 0
$preflightReport = ''
$preflightOk = $false
try {
  $args = @()
  if ($Strict) { $args += '-Strict' }
  $pfOut = & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\preflight_validate.ps1') @args
  $preflightExit = $LASTEXITCODE
  $preflightReport = ($pfOut -split "`n" | Where-Object { $_ -match '^PREFLIGHT_REPORT_PATH=' } | Select-Object -First 1) -replace '^PREFLIGHT_REPORT_PATH=',''
  $pfOkLine = ($pfOut -split "`n" | Where-Object { $_ -match '^PREFLIGHT_OK=' } | Select-Object -First 1)
  $preflightOk = ($pfOkLine -replace '^PREFLIGHT_OK=','').Trim() -eq 'True'
}
catch {
  $preflightExit = 1
  $preflightOk = $false
}
$result.steps.preflight = @{
  exitcode   = $preflightExit
  ok         = $preflightOk
  report_path= $preflightReport
}
if (-not $preflightOk) { $overallOk = $false }

# Autopilot (only in standard)
if ($Mode -eq 'standard') {
  $autoExit = 0
  $statepackPath = ''
  $casepackPath = ''
  try {
    $autoArgs = @('autopilot','-Verify','-Statepack')
    if ($SkipDaily) { $autoArgs += '-SkipDaily' }
    if ($CaseId) { $autoArgs += @('-CaseId', $CaseId) }
    $autoOut = & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'vo3lkr.ps1') @autoArgs
    $autoExit = $LASTEXITCODE
    $spLine = ($autoOut -split "`n") | Where-Object { $_ -match '^STATEPACK_PATH=' } | Select-Object -First 1
    if ($spLine) { $statepackPath = ($spLine -replace '^STATEPACK_PATH=','').Trim() }
    $cpLine = ($autoOut -split "`n") | Where-Object { $_ -match '^CASEPACK_PATH=' } | Select-Object -First 1
    if ($cpLine) { $casepackPath = ($cpLine -replace '^CASEPACK_PATH=','').Trim() }
  }
  catch {
    $autoExit = 1
  }
  $result.steps.autopilot = @{
    exitcode      = $autoExit
    statepack_path= $statepackPath
    casepack_path = $casepackPath
  }
  if ($autoExit -ne 0) { $overallOk = $false }

  # Daily
  $dailyExit = $null
  $dailyPath = ''
  if (-not $SkipDaily) {
    try {
      $dailyOut = & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\daily_run.ps1')
      $dailyExit = $LASTEXITCODE
      $dLine = ($dailyOut -split "`n") | Where-Object { $_ -match '^DAILY_REPORT_PATH=' } | Select-Object -First 1
      if ($dLine) { $dailyPath = ($dLine -replace '^DAILY_REPORT_PATH=','').Trim() }
    }
    catch {
      $dailyExit = 1
    }
    $result.steps.daily = @{
      exitcode    = $dailyExit
      report_path = $dailyPath
    }
    if ($dailyExit -ne 0 -and $Strict) { $overallOk = $false }
  }
}
else {
  $result.steps.autopilot = @{ skipped = $true }
  $result.steps.daily = @{ skipped = $true }
}

}
catch {
  $overallOk = $false
  $result.errors += $_.Exception.Message
}
finally {
  $finished = Get-Date
  $result.overall_ok = $overallOk
  $result.duration_seconds = [Math]::Round(($finished - $started).TotalSeconds,2)

  $result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $reportPath -Encoding utf8

  Write-Host "OPS_OK=$overallOk" -ForegroundColor Cyan
  Write-Host "OPS_REPORT_PATH=$reportPath" -ForegroundColor Cyan

  if (-not $overallOk) { exit 1 }
}
