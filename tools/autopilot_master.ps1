<#
.SYNOPSIS
Hardened Master Autopilot for VO3LK3R + YouTube Factory.
.DESCRIPTION
Unified modes (daily/batch/recovery/qa-only) with:
- stale lock handling
- preflight guards
- canary + fallback chain
- retries/timeouts
- retention cleanup
- atomic summaries and latest pointers
#>

[CmdletBinding()]
param(
  [ValidateSet('daily', 'batch', 'recovery', 'qa-only')]
  [string]$Mode = 'daily',
  [string]$Topics = 'input/topics.txt',
  [int]$Limit = 2,
  [string]$Style = 'tech_authority',
  [switch]$NoMusic,
  [switch]$DryRun,
  [int]$TimeoutSeconds = 900,
  [int]$Retries = 1,
  [int]$LockMaxAgeMinutes = 240,
  [int]$RetentionDays = 14,
  [string]$ProfilesPath = 'tools/autopilot_profiles.json'
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$RunId = Get-Date -Format 'yyyyMMdd_HHmmss'
$StartedAt = Get-Date
$RunDir = Join-Path $RepoRoot "output\autopilot\master\$RunId"
$RegPath = Join-Path $RepoRoot "output\autopilot\master_runs.jsonl"
$LatestPath = Join-Path $RepoRoot "output\autopilot\master\latest.json"
$LockPath = Join-Path $RepoRoot "output\autopilot\master.lock"
$OvernightJson = Join-Path $RepoRoot "output\autopilot\overnight_report.json"
$OvernightMd = Join-Path $RepoRoot "output\autopilot\overnight_report.md"
New-Item -ItemType Directory -Path $RunDir -Force | Out-Null
New-Item -ItemType Directory -Path (Split-Path -Parent $RegPath) -Force | Out-Null

function Write-AtomicJson {
  param([string]$Path, [object]$Payload)
  $tmp = "$Path.tmp"
  $json = $Payload | ConvertTo-Json -Depth 30 -Compress
  Set-Content -LiteralPath $tmp -Value $json -Encoding utf8
  Move-Item -LiteralPath $tmp -Destination $Path -Force
}

function Test-Preflight {
  param([string]$RepoRoot, [string]$Topics)
  $issues = @()
  $py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
  if (-not (Test-Path -LiteralPath $py)) { $issues += "missing_venv_python" }
  if (-not (Test-Path -LiteralPath (Join-Path $RepoRoot $Topics))) { $issues += "missing_topics_file" }
  try {
    $drive = Get-PSDrive -Name ((Get-Item $RepoRoot).PSDrive.Name)
    $freeGb = [Math]::Round($drive.Free / 1GB, 2)
    if ($freeGb -lt 2) { $issues += "low_disk_${freeGb}GB" }
  }
  catch { $issues += "disk_check_failed" }
  return $issues
}

function Resolve-FfmpegPath {
  param([string]$RepoRoot)
  $result = [ordered]@{
    found = $false
    source = "none"
    path = $null
  }

  try {
    $sys = Get-Command ffmpeg -ErrorAction Stop
    if ($sys -and $sys.Source -and (Test-Path -LiteralPath $sys.Source)) {
      $result.found = $true
      $result.source = "system"
      $result.path = $sys.Source
      return [pscustomobject]$result
    }
  }
  catch {}

  $py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
  if (-not (Test-Path -LiteralPath $py)) {
    return [pscustomobject]$result
  }

  try {
    $ff = & $py -c "from imageio_ffmpeg import get_ffmpeg_exe; print(get_ffmpeg_exe())" 2>$null
    if ($LASTEXITCODE -eq 0) {
      $candidate = ($ff | Select-Object -First 1).ToString().Trim()
      if ($candidate -and (Test-Path -LiteralPath $candidate)) {
        $result.found = $true
        $result.source = "imageio_ffmpeg"
        $result.path = $candidate
      }
    }
  }
  catch {}

  return [pscustomobject]$result
}

function Remove-StaleLockOrFail {
  param([string]$LockPath, [int]$MaxAgeMinutes)
  if (-not (Test-Path -LiteralPath $LockPath)) { return }
  $age = (Get-Date) - (Get-Item -LiteralPath $LockPath).LastWriteTime
  if ($age.TotalMinutes -gt $MaxAgeMinutes) {
    Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
    return
  }
  throw "active_lock_present"
}

function Classify-Failure {
  param([int]$ExitCode, [string]$StdErr, [string]$StdOut)
  $text = (($StdErr + " " + $StdOut) ?? "").ToLowerInvariant()
  if ($ExitCode -eq 124 -or $text.Contains("timeout")) { return "TIMEOUT" }
  if ($text.Contains("winerror 32") -or $text.Contains("cannot access the file")) { return "IO_LOCK" }
  if ($text.Contains("module not found") -or $text.Contains("no such file")) { return "ENV" }
  if ($text.Contains("qa=fail") -or $text.Contains("quality score")) { return "QA_FAIL" }
  return "CODE_FAIL"
}

function Invoke-ExternalStep {
  param(
    [string]$Name,
    [string]$FilePath,
    [string[]]$Arguments,
    [int]$TimeoutSeconds = 900,
    [int]$Retries = 0
  )
  $attempt = 0
  $logsDir = Join-Path $RunDir "logs"
  New-Item -ItemType Directory -Path $logsDir -Force | Out-Null
  while ($true) {
    $attempt++
    $start = Get-Date
    $stdoutPath = Join-Path $logsDir "$($Name)_attempt$attempt.stdout.log"
    $stderrPath = Join-Path $logsDir "$($Name)_attempt$attempt.stderr.log"
    $proc = Start-Process -FilePath $FilePath -ArgumentList $Arguments -WorkingDirectory $RepoRoot -PassThru -NoNewWindow -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
    $timedOut = $false
    try {
      Wait-Process -Id $proc.Id -Timeout $TimeoutSeconds -ErrorAction Stop
    }
    catch {
      $timedOut = $true
      try { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue } catch {}
    }
    $stdout = $(if (Test-Path $stdoutPath) { Get-Content $stdoutPath -Raw } else { "" })
    $stderr = $(if (Test-Path $stderrPath) { Get-Content $stderrPath -Raw } else { "" })
    if ($timedOut) {
      $stderr = "$stderr timeout"
      $exit = 124
    }
    else {
      $exit = $proc.ExitCode
    }
    $dur = [Math]::Round(((Get-Date) - $start).TotalSeconds, 2)
    $class = $(if ($exit -eq 0) { "OK" } else { Classify-Failure -ExitCode $exit -StdErr $stderr -StdOut $stdout })
    $logObj = [ordered]@{
      step = $Name
      attempt = $attempt
      exit_code = $exit
      duration_s = $dur
      classification = $class
      stdout = $stdout
      stderr = $stderr
      timestamp = (Get-Date).ToString('o')
    }
    Write-AtomicJson -Path (Join-Path $logsDir "$($Name)_attempt$attempt.json") -Payload $logObj
    if ($exit -eq 0) {
      return [pscustomobject]@{
        name = $Name
        status = "ok"
        exit_code = $exit
        duration_s = $dur
        attempts = $attempt
        classification = "OK"
      }
    }
    $isTransient = $class -in @("TIMEOUT", "IO_LOCK")
    if ($attempt -le $Retries -and $isTransient) {
      Start-Sleep -Seconds ([Math]::Min(30, 3 * $attempt))
      continue
    }
    return [pscustomobject]@{
      name = $Name
      status = "fail"
      exit_code = $exit
      duration_s = $dur
      attempts = $attempt
      classification = $class
    }
  }
}

function Test-DoDArtifacts {
  param([string]$DistRoot, [string]$RunId)
  $d = Join-Path $DistRoot $RunId
  $required = @(
    "video_16x9.mp4", "video_9x16.mp4", "voice.wav", "script.txt", "captions.srt",
    "thumbnail.png", "metadata.json", "QA_REPORT.md", "run_manifest.json"
  )
  $missing = @($required | Where-Object { -not (Test-Path -LiteralPath (Join-Path $d $_)) })
  return [pscustomobject]@{
    run_id = $RunId
    ok = ($missing.Count -eq 0)
    missing = $missing
  }
}

function Resolve-RunIdFromBatchItem {
  param([object]$Item)
  if ($Item -and $Item.PSObject.Properties['run_id'] -and $Item.run_id) {
    return [string]$Item.run_id
  }
  $stdout = ""
  if ($Item -and $Item.PSObject.Properties['stdout']) {
    $stdout = [string]$Item.stdout
  }
  if (-not $stdout) { return $null }
  $m = [regex]::Match($stdout, "(?m)^run_id=(.+)$")
  if ($m.Success) { return $m.Groups[1].Value.Trim() }
  return $null
}

function Invoke-Retention {
  param([string]$RepoRoot, [int]$Days)
  $cut = (Get-Date).AddDays(-$Days)
  $targets = @(
    (Join-Path $RepoRoot "output\autopilot\master")
    (Join-Path $RepoRoot "dist")
  )
  foreach ($t in $targets) {
    if (-not (Test-Path -LiteralPath $t)) { continue }
    Get-ChildItem -LiteralPath $t -Directory -ErrorAction SilentlyContinue |
      Where-Object { $_.LastWriteTime -lt $cut } |
      ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue }
  }
}

function Load-ModeProfile {
  param([string]$RepoRoot, [string]$ProfilesPath, [string]$Mode)
  $path = Join-Path $RepoRoot $ProfilesPath
  if (-not (Test-Path -LiteralPath $path)) { return $null }
  $json = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
  return $json.$Mode
}

trap {
  Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
  break
}

Remove-StaleLockOrFail -LockPath $LockPath -MaxAgeMinutes $LockMaxAgeMinutes
Set-Content -LiteralPath $LockPath -Value $RunId -Encoding utf8

try {
  $ffmpeg = Resolve-FfmpegPath -RepoRoot $RepoRoot
  if ($ffmpeg.found) {
    # Ensure child Python processes consistently use the same ffmpeg binary.
    $env:IMAGEIO_FFMPEG_EXE = $ffmpeg.path
    $env:FFMPEG_BINARY = $ffmpeg.path
  }

  $pre = Test-Preflight -RepoRoot $RepoRoot -Topics $Topics
  if (-not $ffmpeg.found) { $pre += "missing_ffmpeg_runtime" }
  if ($pre.Count -gt 0) {
    $summary = [ordered]@{
      run_id = $RunId
      mode = $Mode
      started_at = $StartedAt.ToString('o')
      finished_at = (Get-Date).ToString('o')
      status = "fail"
      reason = "preflight_failed"
      preflight_issues = $pre
      ffmpeg_source = $ffmpeg.source
      ffmpeg_path = $ffmpeg.path
      steps = @()
      recommendation = "fix_environment"
    }
    Write-AtomicJson -Path (Join-Path $RunDir "summary.json") -Payload $summary
    Add-Content -LiteralPath $RegPath -Value ($summary | ConvertTo-Json -Compress -Depth 20) -Encoding utf8
    throw "preflight_failed"
  }

  $profile = Load-ModeProfile -RepoRoot $RepoRoot -ProfilesPath $ProfilesPath -Mode $Mode
  if ($profile) {
    if ($profile.timeout_seconds -and -not $PSBoundParameters.ContainsKey("TimeoutSeconds")) { $TimeoutSeconds = [int]$profile.timeout_seconds }
    if ($profile.retries -ne $null -and -not $PSBoundParameters.ContainsKey("Retries")) { $Retries = [int]$profile.retries }
    if ($profile.batch_limit -and -not $PSBoundParameters.ContainsKey("Limit")) { $Limit = [int]$profile.batch_limit }
  }

  Copy-Item -LiteralPath (Join-Path $RepoRoot $Topics) -Destination (Join-Path $RunDir "topics.snapshot.txt") -Force -ErrorAction SilentlyContinue
  Copy-Item -LiteralPath (Join-Path $RepoRoot $ProfilesPath) -Destination (Join-Path $RunDir "profiles.snapshot.json") -Force -ErrorAction SilentlyContinue

  $steps = @()
  $distRoot = Join-Path $RepoRoot "dist"
  $py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
  $pwsh = "pwsh"

  if ($Mode -eq "daily" -or $Mode -eq "batch") {
    if ($Mode -eq "daily") {
      $steps += Invoke-ExternalStep -Name "verify_smoke" -FilePath $pwsh -Arguments @("./vo3lkr.ps1","verify","-Smoke") -TimeoutSeconds $TimeoutSeconds -Retries $Retries
    }
    if ($profile -and $profile.canary_first) {
      $steps += Invoke-ExternalStep -Name "canary_one_topic" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.batch_run","--topics",$Topics,"--style",$Style,"--limit","1") -TimeoutSeconds $TimeoutSeconds -Retries $Retries
    }
    $steps += Invoke-ExternalStep -Name "youtube_batch" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.batch_run","--topics",$Topics,"--style",$Style,"--limit","$Limit") -TimeoutSeconds $TimeoutSeconds -Retries $Retries

    if ($steps[-1].status -ne "ok") {
      $steps += Invoke-ExternalStep -Name "fallback_safe_single" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.run","--topic","input/topic.md","--style","tech_authority","--tts-provider","offline_synth","--no-music") -TimeoutSeconds $TimeoutSeconds -Retries 0
    }

    $batchPath = Join-Path $RepoRoot "youtube_factory\runs\batch_last.json"
    if (Test-Path -LiteralPath $batchPath) {
      $batch = Get-Content -LiteralPath $batchPath -Raw | ConvertFrom-Json
      $artifactChecks = @()
      foreach ($item in $batch) {
        $resolvedRunId = Resolve-RunIdFromBatchItem -Item $item
        if ($resolvedRunId) {
          $artifactChecks += Test-DoDArtifacts -DistRoot $distRoot -RunId $resolvedRunId
        }
      }
      Write-AtomicJson -Path (Join-Path $RunDir "artifact_integrity.json") -Payload $artifactChecks
    }

    if (($Mode -eq "daily") -or ($profile -and $profile.run_quality_regression)) {
      $steps += Invoke-ExternalStep -Name "quality_regression" -FilePath $py -Arguments @("tools/youtube_quality_regression.py","--window","20","--out","output/autopilot/quality_regression.json") -TimeoutSeconds 300 -Retries 0
    }
  }
  elseif ($Mode -eq "qa-only") {
    $steps += Invoke-ExternalStep -Name "youtube_tests" -FilePath $py -Arguments @("-m","pytest","tests/youtube_factory","-q") -TimeoutSeconds $TimeoutSeconds -Retries 0
    $steps += Invoke-ExternalStep -Name "quality_regression" -FilePath $py -Arguments @("tools/youtube_quality_regression.py","--window","20","--out","output/autopilot/quality_regression.json") -TimeoutSeconds 300 -Retries 0
  }
  elseif ($Mode -eq "recovery") {
    $args = @("-m","youtube_factory.pipeline.run","--topic","input/topic.md","--style",$Style,"--tts-provider","auto")
    if ($NoMusic) { $args += "--no-music" }
    $steps += Invoke-ExternalStep -Name "recovery_primary" -FilePath $py -Arguments $args -TimeoutSeconds $TimeoutSeconds -Retries 0
    if ($steps[-1].status -ne "ok") {
      $steps += Invoke-ExternalStep -Name "recovery_nomusic" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.run","--topic","input/topic.md","--style",$Style,"--tts-provider","auto","--no-music") -TimeoutSeconds $TimeoutSeconds -Retries 0
    }
    if ($steps[-1].status -ne "ok") {
      $steps += Invoke-ExternalStep -Name "recovery_offline" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.run","--topic","input/topic.md","--style","tech_authority","--tts-provider","offline_synth","--no-music") -TimeoutSeconds $TimeoutSeconds -Retries 0
    }
  }

  Invoke-Retention -RepoRoot $RepoRoot -Days $RetentionDays

  $okCount = @($steps | Where-Object { $_.status -eq 'ok' }).Count
  $failCount = @($steps | Where-Object { $_.status -ne 'ok' }).Count
  $hardStepNames = switch ($Mode) {
    "daily" { @("canary_one_topic", "youtube_batch") }
    "batch" { @("youtube_batch") }
    "qa-only" { @("youtube_tests") }
    "recovery" { @("recovery_primary", "recovery_nomusic", "recovery_offline") }
    default { @() }
  }
  $hardFailCount = @($steps | Where-Object { $_.status -ne 'ok' -and ($hardStepNames -contains $_.name) }).Count
  $status = if ($hardFailCount -eq 0) { "ok" } else { "fail" }
  $summary = [ordered]@{
    run_id = $RunId
    mode = $Mode
    started_at = $StartedAt.ToString('o')
    finished_at = (Get-Date).ToString('o')
    status = $status
    ok_steps = $okCount
    failed_steps = $failCount
    hard_failed_steps = $hardFailCount
    timeouts = @($steps | Where-Object { $_.classification -eq "TIMEOUT" }).Count
    retries_used = (@($steps | Measure-Object attempts -Sum).Sum) - $steps.Count
    ffmpeg_source = $ffmpeg.source
    ffmpeg_path = $ffmpeg.path
    steps = $steps
    recommendation = $(if ($status -eq 'ok') { 'continue_daily' } else { 'run_recovery_mode' })
  }

  Write-AtomicJson -Path (Join-Path $RunDir "summary.json") -Payload $summary
  Write-AtomicJson -Path $LatestPath -Payload $summary
  Add-Content -LiteralPath $RegPath -Value ($summary | ConvertTo-Json -Compress -Depth 20) -Encoding utf8

  # Overnight report
  $overnight = [ordered]@{
    generated_at = (Get-Date).ToString('o')
    latest_run_id = $RunId
    latest_status = $status
    mode = $Mode
    ok_steps = $okCount
    failed_steps = $failCount
    recommendation = $summary.recommendation
  }
  Write-AtomicJson -Path $OvernightJson -Payload $overnight
  Set-Content -LiteralPath $OvernightMd -Encoding utf8 -Value @"
# Overnight Report
- generated_at: $($overnight.generated_at)
- run_id: $RunId
- mode: $Mode
- status: $status
- ok_steps: $okCount
- failed_steps: $failCount
- recommendation: $($summary.recommendation)
"@

  Write-Host "[MASTER] mode=$Mode run_id=$RunId status=$status ok=$okCount fail=$failCount" -ForegroundColor Cyan
  if ($status -ne 'ok') { exit 1 }
  exit 0
}
finally {
  Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
}
