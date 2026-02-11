<#
.SYNOPSIS
Master Autopilot for VO3LK3R + YouTube Factory.
.DESCRIPTION
Provides unified modes: daily, batch, recovery, qa-only.
Includes lock handling, run logging, and safe fallback chain.
#>

[CmdletBinding()]
param(
  [ValidateSet('daily', 'batch', 'recovery', 'qa-only')]
  [string]$Mode = 'daily',
  [string]$Topics = 'input/topics.txt',
  [int]$Limit = 2,
  [string]$Style = 'tech_authority',
  [switch]$NoMusic
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$RunId = Get-Date -Format 'yyyyMMdd_HHmmss'
$StartedAt = Get-Date
$RunDir = Join-Path $RepoRoot "output\autopilot\master\$RunId"
$RegPath = Join-Path $RepoRoot "output\autopilot\master_runs.jsonl"
$LockPath = Join-Path $RepoRoot "output\autopilot\master.lock"
New-Item -ItemType Directory -Path $RunDir -Force | Out-Null
New-Item -ItemType Directory -Path (Split-Path -Parent $RegPath) -Force | Out-Null

if (Test-Path -LiteralPath $LockPath) {
  Write-Host "[LOCK] Another master autopilot run seems active: $LockPath" -ForegroundColor Yellow
  exit 2
}
Set-Content -LiteralPath $LockPath -Value $RunId -Encoding utf8

function Invoke-Step {
  param(
    [string]$Name,
    [scriptblock]$Action
  )
  $start = Get-Date
  try {
    $null = & $Action
    $exitCode = $LASTEXITCODE
    if ($null -eq $exitCode) { $exitCode = 0 }
    $status = if ($exitCode -eq 0) { 'ok' } else { 'fail' }
  }
  catch {
    $status = 'fail'
    $exitCode = 1
  }
  $dur = [Math]::Round(((Get-Date) - $start).TotalSeconds, 2)
  return [pscustomobject]@{
    name = $Name
    status = $status
    exit_code = $exitCode
    duration_s = $dur
  }
}

$steps = @()

try {
  Push-Location $RepoRoot
  if ($Mode -eq 'daily') {
    $steps += Invoke-Step -Name 'verify_smoke' -Action { & ".\vo3lkr.ps1" verify -Smoke }
    $steps += Invoke-Step -Name 'youtube_batch' -Action {
      $args = @('-m', 'youtube_factory.pipeline.batch_run', '--topics', $Topics, '--style', $Style, '--limit', "$Limit")
      & ".\.venv\Scripts\python.exe" @args
    }
    $steps += Invoke-Step -Name 'quality_regression' -Action {
      & ".\.venv\Scripts\python.exe" ".\tools\youtube_quality_regression.py" --window 10 --out "output/autopilot/quality_regression.json"
    }
  }
  elseif ($Mode -eq 'batch') {
    $steps += Invoke-Step -Name 'youtube_batch' -Action {
      & ".\.venv\Scripts\python.exe" -m youtube_factory.pipeline.batch_run --topics $Topics --style $Style --limit $Limit
    }
  }
  elseif ($Mode -eq 'qa-only') {
    $steps += Invoke-Step -Name 'youtube_tests' -Action { & ".\.venv\Scripts\python.exe" -m pytest tests/youtube_factory -q }
    $steps += Invoke-Step -Name 'quality_regression' -Action {
      & ".\.venv\Scripts\python.exe" ".\tools\youtube_quality_regression.py" --window 20 --out "output/autopilot/quality_regression.json"
    }
  }
  elseif ($Mode -eq 'recovery') {
    $steps += Invoke-Step -Name 'recovery_primary' -Action {
      $args = @('-m', 'youtube_factory.pipeline.run', '--topic', 'input/topic.md', '--style', $Style, '--tts-provider', 'auto')
      if ($NoMusic) { $args += '--no-music' }
      & ".\.venv\Scripts\python.exe" @args
    }
    if ($steps[-1].status -ne 'ok') {
      $steps += Invoke-Step -Name 'recovery_fallback' -Action {
        & ".\.venv\Scripts\python.exe" -m youtube_factory.pipeline.run --topic input/topic.md --style tech_authority --tts-provider offline_synth --no-music
      }
    }
  }

  $okCount = @($steps | Where-Object { $_.status -eq 'ok' }).Count
  $failCount = @($steps | Where-Object { $_.status -ne 'ok' }).Count
  $status = if ($failCount -eq 0) { 'ok' } else { 'fail' }
  $summary = [ordered]@{
    run_id = $RunId
    mode = $Mode
    started_at = $StartedAt.ToString('o')
    finished_at = (Get-Date).ToString('o')
    status = $status
    ok_steps = $okCount
    failed_steps = $failCount
    steps = $steps
    recommendation = $(if ($status -eq 'ok') { 'continue_daily' } else { 'run_recovery_mode' })
  }

  $json = $summary | ConvertTo-Json -Depth 20 -Compress
  Set-Content -LiteralPath (Join-Path $RunDir 'summary.json') -Value $json -Encoding utf8
  Add-Content -LiteralPath $RegPath -Value $json -Encoding utf8
  Write-Host "[MASTER] mode=$Mode run_id=$RunId status=$status ok=$okCount fail=$failCount" -ForegroundColor Cyan
  if ($status -ne 'ok') { exit 1 }
  exit 0
}
finally {
  Pop-Location
  Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
}
