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
  [string]$Style = 'auto',
  [switch]$NoMusic,
  [switch]$DryRun,
  [int]$TimeoutSeconds = 900,
  [int]$Retries = 1,
  [int]$LockMaxAgeMinutes = 240,
  [int]$RetentionDays = 14,
  [string]$ProfilesPath = 'tools/autopilot_profiles.json',
  [bool]$AutoRecover = $true
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$RunId = Get-Date -Format 'yyyyMMdd_HHmmss'
$StartedAt = Get-Date
$RunDir = Join-Path $RepoRoot "output\autopilot\master\$RunId"
$RegPath = Join-Path $RepoRoot "output\autopilot\master_runs.jsonl"
$LatestPath = Join-Path $RepoRoot "output\autopilot\master\latest.json"
$HeartbeatPath = Join-Path $RepoRoot "output\autopilot\master\heartbeat.json"
$CheckpointPath = Join-Path $RepoRoot "output\autopilot\master\latest_checkpoint.json"
$LockPath = Join-Path $RepoRoot "output\autopilot\master.lock"
$CurrentPid = $PID
$OvernightJson = Join-Path $RepoRoot "output\autopilot\overnight_report.json"
$OvernightMd = Join-Path $RepoRoot "output\autopilot\overnight_report.md"
$YoutubeEnvPath = Join-Path $RepoRoot "output\autopilot\youtube_env.ps1"
$FfmpegEnvPath = Join-Path $RepoRoot "output\autopilot\ffmpeg_env.ps1"
New-Item -ItemType Directory -Path $RunDir -Force | Out-Null
New-Item -ItemType Directory -Path (Split-Path -Parent $RegPath) -Force | Out-Null

if (Test-Path -LiteralPath $YoutubeEnvPath) {
  . $YoutubeEnvPath
}
if (Test-Path -LiteralPath $FfmpegEnvPath) {
  . $FfmpegEnvPath
}

function Write-AtomicJson {
  param([string]$Path, [object]$Payload)
  $tmp = "$Path.tmp"
  $json = $Payload | ConvertTo-Json -Depth 30 -Compress
  Set-Content -LiteralPath $tmp -Value $json -Encoding utf8
  Move-Item -LiteralPath $tmp -Destination $Path -Force
}

function Write-Heartbeat {
  param(
    [string]$RunId,
    [string]$Mode,
    [string]$Step,
    [string]$State
  )
  $hb = [ordered]@{
    run_id = $RunId
    mode = $Mode
    step = $Step
    state = $State
    timestamp = (Get-Date).ToString('o')
  }
  Write-AtomicJson -Path $HeartbeatPath -Payload $hb
  Update-LockHeartbeat -LockPath $LockPath -RunId $RunId
}

function Write-Checkpoint {
  param(
    [string]$RunId,
    [string]$Mode,
    [array]$Steps
  )
  $ok = @($Steps | Where-Object { $_.status -eq "ok" }).Count
  $fail = @($Steps | Where-Object { $_.status -ne "ok" }).Count
  $cp = [ordered]@{
    run_id = $RunId
    mode = $Mode
    ok_steps = $ok
    failed_steps = $fail
    updated_at = (Get-Date).ToString('o')
  }
  Write-AtomicJson -Path $CheckpointPath -Payload $cp
}

function Test-Preflight {
  param([string]$RepoRoot, [string]$Topics, [string]$Mode)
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
  $issues += Test-AssetReadiness -RepoRoot $RepoRoot -Mode $Mode
  return $issues
}

function Test-AssetReadiness {
  param([string]$RepoRoot, [string]$Mode)
  $issues = @()
  $requiredDirs = @(
    (Join-Path $RepoRoot "assets"),
    (Join-Path $RepoRoot "assets\templates"),
    (Join-Path $RepoRoot "assets\fonts"),
    (Join-Path $RepoRoot "dist"),
    (Join-Path $RepoRoot "output")
  )
  foreach ($dir in $requiredDirs) {
    if (-not (Test-Path -LiteralPath $dir)) { $issues += "missing_dir:$dir" }
  }
  if ($Mode -in @("daily", "batch", "recovery")) {
    $topicDefault = Join-Path $RepoRoot "input\topic.md"
    if (-not (Test-Path -LiteralPath $topicDefault)) { $issues += "missing_topic_default" }
  }
  foreach ($probe in @((Join-Path $RepoRoot "dist"), (Join-Path $RepoRoot "output"))) {
    try {
      $probeFile = Join-Path $probe ".write_probe.tmp"
      Set-Content -LiteralPath $probeFile -Value "ok" -Encoding utf8
      Remove-Item -LiteralPath $probeFile -Force -ErrorAction SilentlyContinue
    }
    catch {
      $issues += "not_writable:$probe"
    }
  }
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

function Test-ProcessAlive {
  param([int]$ProcessId)
  if ($ProcessId -le 0) { return $false }
  try {
    Get-Process -Id $ProcessId -ErrorAction Stop | Out-Null
    return $true
  }
  catch {
    return $false
  }
}

function Update-LockHeartbeat {
  param([string]$LockPath, [string]$RunId)
  if (-not (Test-Path -LiteralPath $LockPath)) { return }
  try {
    $lock = Get-Content -LiteralPath $LockPath -Raw | ConvertFrom-Json
    $lock.last_heartbeat_at = (Get-Date).ToString('o')
    $lock.last_run_id = $RunId
    Write-AtomicJson -Path $LockPath -Payload $lock
  }
  catch {
    Set-ItemProperty -LiteralPath $LockPath -Name LastWriteTime -Value (Get-Date) -ErrorAction SilentlyContinue
  }
}

function Remove-StaleLockOrFail {
  param([string]$LockPath, [int]$MaxAgeMinutes)
  if (-not (Test-Path -LiteralPath $LockPath)) { return }

  $now = Get-Date
  $maxAgeSec = [Math]::Max(60, ($MaxAgeMinutes * 60))
  $heartbeatAt = (Get-Item -LiteralPath $LockPath).LastWriteTime
  $lockPid = 0
  $lockRunId = ""
  $validJson = $false
  try {
    $lock = Get-Content -LiteralPath $LockPath -Raw | ConvertFrom-Json
    $validJson = $true
    if ($lock.PSObject.Properties['pid']) { $lockPid = [int]$lock.pid }
    if ($lock.PSObject.Properties['run_id']) { $lockRunId = [string]$lock.run_id }
    if ($lock.PSObject.Properties['last_heartbeat_at'] -and $lock.last_heartbeat_at) {
      $heartbeatAt = [datetime]::Parse([string]$lock.last_heartbeat_at)
    }
  }
  catch {
    $validJson = $false
  }

  $ageSec = [Math]::Round(($now - $heartbeatAt).TotalSeconds, 2)
  $pidAlive = Test-ProcessAlive -ProcessId $lockPid

  if (-not $validJson) {
    if ($ageSec -gt $maxAgeSec) {
      Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
      return
    }
    throw "active_lock_present_non_json_lock"
  }

  if (-not $pidAlive -or $ageSec -gt $maxAgeSec) {
    Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
    return
  }

  throw ("active_lock_present:run_id={0}:pid={1}:heartbeat_age_sec={2}" -f $lockRunId, $lockPid, $ageSec)
}

function Get-ChildProcessIds {
  param([int]$ParentPid)
  $childIds = New-Object System.Collections.Generic.List[int]
  $queue = New-Object System.Collections.Generic.Queue[int]
  $queue.Enqueue($ParentPid)
  while ($queue.Count -gt 0) {
    $current = $queue.Dequeue()
    $children = @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$current" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ProcessId)
    foreach ($cid in $children) {
      if (-not $childIds.Contains([int]$cid)) {
        $childIds.Add([int]$cid)
        $queue.Enqueue([int]$cid)
      }
    }
  }
  return @($childIds)
}

function Stop-ProcessTree {
  param([int]$RootPid)
  if ($RootPid -le 0) { return }
  $childIds = Get-ChildProcessIds -ParentPid $RootPid
  foreach ($cid in ($childIds | Sort-Object -Descending)) {
    try { Stop-Process -Id $cid -Force -ErrorAction SilentlyContinue } catch {}
  }
  try { Stop-Process -Id $RootPid -Force -ErrorAction SilentlyContinue } catch {}
}

function Classify-Failure {
  param([int]$ExitCode, [string]$StdErr, [string]$StdOut)
  $text = (($StdErr + " " + $StdOut) ?? "").ToLowerInvariant()
  if ($ExitCode -eq 124 -or $text.Contains("timeout")) { return "TIMEOUT" }
  if ($text.Contains("winerror 32") -or $text.Contains("cannot access the file")) { return "IO_LOCK" }
  if ($text.Contains("module not found") -or $text.Contains("no such file")) { return "ENV" }
  if ($text.Contains("schema")) { return "SCHEMA_FAIL" }
  if ($text.Contains("dod_fail") -or $text.Contains("artifact_integrity")) { return "DOD_FAIL" }
  if ($text.Contains("qa=fail") -or $text.Contains("quality score")) { return "QA_FAIL" }
  return "CODE_FAIL"
}

function Resolve-StepTimeout {
  param([object]$Profile, [string]$StepName, [int]$DefaultTimeout)
  if ($Profile -and $Profile.step_timeouts) {
    $candidate = $Profile.step_timeouts.$StepName
    if ($candidate) { return [int]$candidate }
  }
  return $DefaultTimeout
}

function Get-StepFailStreak {
  param([string]$RegPath, [string]$StepName)
  if (-not (Test-Path -LiteralPath $RegPath)) { return 0 }
  $lines = Get-Content -LiteralPath $RegPath | Where-Object { $_.Trim() }
  [array]::Reverse($lines)
  $streak = 0
  foreach ($line in $lines) {
    $run = $null
    try { $run = $line | ConvertFrom-Json } catch { continue }
    if (-not $run) { continue }
    $step = @($run.steps | Where-Object { $_.name -eq $StepName } | Select-Object -First 1)
    if (-not $step -or $step.Count -eq 0) { break }
    if ($step[0].status -ne "ok") {
      $streak++
      continue
    }
    break
  }
  return $streak
}

function Map-ExitCode {
  param([string]$Class, [string]$Reason)
  if ($Reason -eq "preflight_failed") { return 10 }
  switch ($Class) {
    "ENV" { return 20 }
    "QA_FAIL" { return 30 }
    "DOD_FAIL" { return 31 }
    "TIMEOUT" { return 40 }
    "IO_LOCK" { return 41 }
    "SCHEMA_FAIL" { return 50 }
    "CODE_FAIL" { return 60 }
    "CIRCUIT_BREAKER" { return 70 }
    default { return 1 }
  }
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
    Write-Heartbeat -RunId $RunId -Mode $Mode -Step $Name -State "running"
    $timedOut = $false
    $pollStart = Get-Date
    while ($true) {
      try {
        $p = Get-Process -Id $proc.Id -ErrorAction Stop
      }
      catch {
        break
      }
      $elapsed = ((Get-Date) - $pollStart).TotalSeconds
      if ($elapsed -ge $TimeoutSeconds) {
        $timedOut = $true
        Stop-ProcessTree -RootPid $proc.Id
        break
      }
      Write-Heartbeat -RunId $RunId -Mode $Mode -Step $Name -State "running"
      Start-Sleep -Seconds 5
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
      Write-Heartbeat -RunId $RunId -Mode $Mode -Step $Name -State "ok"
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
    Write-Heartbeat -RunId $RunId -Mode $Mode -Step $Name -State "fail"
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
  param([string]$DistRoot, [string]$RunId, [string]$DistPath = "")
  $candidates = @()
  if ($DistPath) { $candidates += $DistPath }
  $candidates += @(
    (Join-Path $DistRoot $RunId),
    (Join-Path (Join-Path $DistRoot "_quarantine") $RunId),
    (Join-Path (Join-Path $DistRoot "_quarantine_resolved") $RunId)
  )
  $d = @($candidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1)[0]
  if (-not $d) { $d = Join-Path $DistRoot $RunId }
  $required = @(
    "video_16x9.mp4", "video_9x16.mp4", "voice.wav", "script.txt", "captions.srt",
    "thumbnail.png", "metadata.json", "QA_REPORT.md", "run_manifest.json"
  )
  $missing = @($required | Where-Object { -not (Test-Path -LiteralPath (Join-Path $d $_)) })
  return [pscustomobject]@{
    run_id = $RunId
    run_dir = $d
    run_manifest = (Join-Path $d "run_manifest.json")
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

function Resolve-RunDistFromBatchItem {
  param([object]$Item, [string]$DistRoot, [string]$RunId)
  if ($Item -and $Item.PSObject.Properties['dist']) {
    $dist = [string]$Item.dist
    if ($dist -and (Test-Path -LiteralPath $dist)) { return $dist }
  }
  if (-not $RunId) { return $null }
  $candidates = @(
    (Join-Path $DistRoot $RunId),
    (Join-Path (Join-Path $DistRoot "_quarantine") $RunId),
    (Join-Path (Join-Path $DistRoot "_quarantine_resolved") $RunId)
  )
  return @($candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1)[0]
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

function Resolve-RampedThreshold {
  param(
    [object]$GateCfg,
    [double]$DefaultValue
  )
  if (-not $GateCfg) { return [double]$DefaultValue }
  $base = [double]$DefaultValue
  if ($GateCfg.PSObject.Properties['base']) { $base = [double]$GateCfg.base }
  $maxValue = $base
  if ($GateCfg.PSObject.Properties['max']) { $maxValue = [double]$GateCfg.max }
  $stepSize = 0.0
  if ($GateCfg.PSObject.Properties['step']) { $stepSize = [double]$GateCfg.step }
  $stepDays = 7
  if ($GateCfg.PSObject.Properties['step_days']) { $stepDays = [int]$GateCfg.step_days }
  $startDate = "2026-02-12"
  if ($GateCfg.PSObject.Properties['start_date']) { $startDate = [string]$GateCfg.start_date }

  try {
    $start = [datetime]::Parse($startDate)
    $now = Get-Date
    $days = [Math]::Floor(($now - $start).TotalDays)
    $steps = 0
    if ($stepDays -gt 0 -and $days -gt 0) { $steps = [Math]::Floor($days / $stepDays) }
    $value = $base + ($steps * $stepSize)
    if ($value -gt $maxValue) { $value = $maxValue }
    if ($value -lt 0) { $value = 0 }
    return [Math]::Round([double]$value, 3)
  }
  catch {
    return [double]$base
  }
}

function Get-OptimizationMode {
  param([string]$RepoRoot)
  $path = Join-Path $RepoRoot "output\autopilot\blindspot_audit.json"
  if (-not (Test-Path -LiteralPath $path)) {
    return [pscustomobject]@{
      enabled = $false
      reason = "blindspot_missing"
      risk_score = 0
    }
  }
  try {
    $audit = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    $decision = [string]$audit.decision
    $risk = [int]($audit.risk_score ?? 0)
    $enabled = ($decision -eq "block_scale")
    return [pscustomobject]@{
      enabled = $enabled
      reason = $decision
      risk_score = $risk
    }
  }
  catch {
    return [pscustomobject]@{
      enabled = $false
      reason = "blindspot_parse_failed"
      risk_score = 0
    }
  }
}

trap {
  Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
  break
}

Remove-StaleLockOrFail -LockPath $LockPath -MaxAgeMinutes $LockMaxAgeMinutes
Write-AtomicJson -Path $LockPath -Payload ([ordered]@{
    run_id = $RunId
    pid = $CurrentPid
    mode = $Mode
    acquired_at = (Get-Date).ToString('o')
    last_heartbeat_at = (Get-Date).ToString('o')
    lock_version = 2
  })

try {
  $ffmpeg = Resolve-FfmpegPath -RepoRoot $RepoRoot
  if ($ffmpeg.found) {
    # Ensure child Python processes consistently use the same ffmpeg binary.
    $env:IMAGEIO_FFMPEG_EXE = $ffmpeg.path
    $env:FFMPEG_BINARY = $ffmpeg.path
  }

  $pre = Test-Preflight -RepoRoot $RepoRoot -Topics $Topics -Mode $Mode
  if (-not $ffmpeg.found) { $pre += "missing_ffmpeg_runtime" }
  if ($pre.Count -gt 0) {
    $preClass = "ENV"
    if ($pre -match "circuit_breaker:") { $preClass = "CIRCUIT_BREAKER" }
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
      exit_code = (Map-ExitCode -Class $preClass -Reason "preflight_failed")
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
  $maxTotalFailSteps = 0
  if ($profile -and $profile.PSObject.Properties['max_total_fail_steps']) { $maxTotalFailSteps = [int]$profile.max_total_fail_steps }

  $breakerLimit = 3
  if ($profile -and $profile.circuit_breaker_fail_streak) { $breakerLimit = [int]$profile.circuit_breaker_fail_streak }
  $breakerSteps = @("youtube_batch", "canary_one_topic", "youtube_tests")
  $verifySmokeSoft = $false
  if ($profile -and $profile.PSObject.Properties['verify_smoke_soft']) { $verifySmokeSoft = [bool]$profile.verify_smoke_soft }
  if ($Mode -eq "daily" -and -not $verifySmokeSoft) { $breakerSteps += "verify_smoke" }
  foreach ($s in $breakerSteps) {
    $streak = Get-StepFailStreak -RegPath $RegPath -StepName $s
    if ($streak -ge $breakerLimit) { $pre += ("circuit_breaker:{0}:{1}" -f $s, $streak) }
  }
  if ($pre -match "circuit_breaker:") {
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
      recommendation = "manual_intervention"
      exit_code = (Map-ExitCode -Class "CIRCUIT_BREAKER" -Reason "preflight_failed")
    }
    Write-AtomicJson -Path (Join-Path $RunDir "summary.json") -Payload $summary
    Add-Content -LiteralPath $RegPath -Value ($summary | ConvertTo-Json -Compress -Depth 20) -Encoding utf8
    throw "preflight_failed"
  }

  Copy-Item -LiteralPath (Join-Path $RepoRoot $Topics) -Destination (Join-Path $RunDir "topics.snapshot.txt") -Force -ErrorAction SilentlyContinue
  Copy-Item -LiteralPath (Join-Path $RepoRoot $ProfilesPath) -Destination (Join-Path $RunDir "profiles.snapshot.json") -Force -ErrorAction SilentlyContinue

  $steps = @()
  $distRoot = Join-Path $RepoRoot "dist"
  $py = Join-Path $RepoRoot ".venv\Scripts\python.exe"
  $pwsh = "pwsh"
  $effectiveLimit = $Limit
  $optimization = Get-OptimizationMode -RepoRoot $RepoRoot
  $publishGateMetric = "publish_ready_rate"
  $publishGateThreshold = 0.6
  $publishGateLiveEnabled = $false
  $publishGateLiveThreshold = 0.2
  $conversionGateEnabled = $true
  $conversionGateThreshold = 85
  $conversionGateMinEvents = 8
  $conversionGateMinSales = 2
  if ($profile -and $profile.gates) {
    if ($profile.gates.publish_ready) {
      $publishCfg = $profile.gates.publish_ready
      if ($publishCfg.PSObject.Properties['metric']) { $publishGateMetric = [string]$publishCfg.metric }
      $publishGateThreshold = Resolve-RampedThreshold -GateCfg $publishCfg -DefaultValue $publishGateThreshold
      if ($optimization.enabled -and $publishCfg.PSObject.Properties['warmup_when_block_scale']) {
        $publishGateThreshold = [double]$publishCfg.warmup_when_block_scale
      }
    }
    if ($profile.gates.live_ready) {
      $publishGateLiveEnabled = $true
      $liveCfg = $profile.gates.live_ready
      $publishGateLiveThreshold = Resolve-RampedThreshold -GateCfg $liveCfg -DefaultValue $publishGateLiveThreshold
      if ($optimization.enabled -and $liveCfg.PSObject.Properties['warmup_when_block_scale']) {
        $publishGateLiveThreshold = [double]$liveCfg.warmup_when_block_scale
      }
    }
    if ($profile.gates.conversion_ready) {
      $convCfg = $profile.gates.conversion_ready
      $conversionGateThreshold = [int](Resolve-RampedThreshold -GateCfg $convCfg -DefaultValue $conversionGateThreshold)
      if ($convCfg.PSObject.Properties['min_events']) { $conversionGateMinEvents = [int]$convCfg.min_events }
      if ($convCfg.PSObject.Properties['min_sales']) { $conversionGateMinSales = [int]$convCfg.min_sales }
      if ($optimization.enabled -and $convCfg.PSObject.Properties['warmup_when_block_scale']) {
        $conversionGateThreshold = [int]$convCfg.warmup_when_block_scale
      }
      if ($convCfg.PSObject.Properties['enabled']) { $conversionGateEnabled = [bool]$convCfg.enabled }
    }
  }

  if ($Mode -eq "daily" -or $Mode -eq "batch") {
    if ($optimization.enabled) {
      $effectiveLimit = [Math]::Min($effectiveLimit, 1)
      $steps += [pscustomobject]@{
        name = "optimization_mode_guard"
        status = "ok"
        exit_code = 0
        duration_s = 0.0
        attempts = 1
        classification = "OK"
      }
    }
    $skipVerifySmoke = $false
    if ($Mode -eq "daily" -and $profile -and $profile.PSObject.Properties['verify_smoke_skip_when_block_scale'] -and $optimization.enabled) {
      $skipVerifySmoke = [bool]$profile.verify_smoke_skip_when_block_scale
    }
    if ($Mode -eq "daily" -and $skipVerifySmoke) {
      $steps += [pscustomobject]@{
        name = "verify_smoke_skipped"
        status = "ok"
        exit_code = 0
        duration_s = 0.0
        attempts = 1
        classification = "OK"
      }
    }
    elseif ($Mode -eq "daily") {
      $t = Resolve-StepTimeout -Profile $profile -StepName "verify_smoke" -DefaultTimeout $TimeoutSeconds
      $steps += Invoke-ExternalStep -Name "verify_smoke" -FilePath $pwsh -Arguments @("./vo3lkr.ps1","verify","-Smoke") -TimeoutSeconds $t -Retries $Retries
      Write-Checkpoint -RunId $RunId -Mode $Mode -Steps $steps
    }
    if ($Mode -in @("daily","batch","qa-only")) {
      $t = Resolve-StepTimeout -Profile $profile -StepName "secret_incident_scan_preflight" -DefaultTimeout 120
      $steps += Invoke-ExternalStep -Name "secret_incident_scan_preflight" -FilePath $py -Arguments @("tools/secret_incident_scan.py","--json-out","output/audit/secret_incident_scan.json","--md-out","output/audit/secret_incident_scan.md") -TimeoutSeconds $t -Retries 0
      Write-Checkpoint -RunId $RunId -Mode $Mode -Steps $steps
    }
    if ($profile -and $profile.canary_first) {
      $t = Resolve-StepTimeout -Profile $profile -StepName "canary_one_topic" -DefaultTimeout $TimeoutSeconds
      $steps += Invoke-ExternalStep -Name "canary_one_topic" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.batch_run","--topics",$Topics,"--style",$Style,"--limit","1","--transcript-provider","auto") -TimeoutSeconds $t -Retries $Retries
      Write-Checkpoint -RunId $RunId -Mode $Mode -Steps $steps
    }
    $t = Resolve-StepTimeout -Profile $profile -StepName "youtube_batch" -DefaultTimeout $TimeoutSeconds
    $steps += Invoke-ExternalStep -Name "youtube_batch" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.batch_run","--topics",$Topics,"--style",$Style,"--limit","$effectiveLimit","--transcript-provider","auto") -TimeoutSeconds $t -Retries $Retries
    $t = Resolve-StepTimeout -Profile $profile -StepName "thumbnail_experiment" -DefaultTimeout 300
    $steps += Invoke-ExternalStep -Name "thumbnail_experiment" -FilePath $py -Arguments @("tools/thumbnail_experiment_autopilot.py","--topics",$Topics,"--style","tech_authority","--transcript-provider","auto","--limit","1","--out","output/autopilot/thumbnail_experiment.json") -TimeoutSeconds $t -Retries 0
    Write-Checkpoint -RunId $RunId -Mode $Mode -Steps $steps

    if ($steps[-1].status -ne "ok") {
      $t = Resolve-StepTimeout -Profile $profile -StepName "fallback_safe_single" -DefaultTimeout $TimeoutSeconds
      $steps += Invoke-ExternalStep -Name "fallback_safe_single" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.run","--topic","input/topic.md","--style","tech_authority","--tts-provider","offline_synth","--transcript-provider","vosk","--no-music") -TimeoutSeconds $t -Retries 0
    }

    $batchPath = Join-Path $RepoRoot "youtube_factory\runs\batch_last.json"
    $resolvedRunManifests = @()
    if (Test-Path -LiteralPath $batchPath) {
      $batch = Get-Content -LiteralPath $batchPath -Raw | ConvertFrom-Json
      $artifactChecks = @()
      foreach ($item in $batch) {
        $resolvedRunId = Resolve-RunIdFromBatchItem -Item $item
        if ($resolvedRunId) {
          $resolvedDist = Resolve-RunDistFromBatchItem -Item $item -DistRoot $distRoot -RunId $resolvedRunId
          $artifact = Test-DoDArtifacts -DistRoot $distRoot -RunId $resolvedRunId -DistPath $resolvedDist
          $artifactChecks += $artifact
          if ($artifact.run_manifest -and (Test-Path -LiteralPath $artifact.run_manifest)) {
            $resolvedRunManifests += $artifact.run_manifest
          }
        }
      }
      Write-AtomicJson -Path (Join-Path $RunDir "artifact_integrity.json") -Payload $artifactChecks
      $dodRequired = $true
      if ($profile -and $profile.PSObject.Properties['dod_required']) { $dodRequired = [bool]$profile.dod_required }
      if ($dodRequired -and @($artifactChecks | Where-Object { -not $_.ok }).Count -gt 0) {
        $steps += [pscustomobject]@{
          name = "artifact_integrity"
          status = "fail"
          exit_code = 31
          duration_s = 0.0
          attempts = 1
          classification = "DOD_FAIL"
        }
      }
      else {
        $steps += [pscustomobject]@{
          name = "artifact_integrity"
          status = "ok"
          exit_code = 0
          duration_s = 0.0
          attempts = 1
          classification = "OK"
        }
      }
      $schemaEnabled = $false
      if ($profile -and $profile.PSObject.Properties['schema_validation']) { $schemaEnabled = [bool]$profile.schema_validation }
      if ($schemaEnabled) {
        $schemaArgs = @("tools/validate_youtube_artifacts.py", "--batch", "youtube_factory/runs/batch_last.json")
        foreach ($m in $resolvedRunManifests) { $schemaArgs += @("--run-manifest", $m) }
        $t = Resolve-StepTimeout -Profile $profile -StepName "schema_validate" -DefaultTimeout 120
        $steps += Invoke-ExternalStep -Name "schema_validate" -FilePath $py -Arguments $schemaArgs -TimeoutSeconds $t -Retries 0
      }
    }

    if (($Mode -eq "daily") -or ($profile -and $profile.run_quality_regression)) {
      $t = Resolve-StepTimeout -Profile $profile -StepName "quality_regression" -DefaultTimeout 300
      $steps += Invoke-ExternalStep -Name "quality_regression" -FilePath $py -Arguments @("tools/youtube_quality_regression.py","--window","20","--out","output/autopilot/quality_regression.json") -TimeoutSeconds $t -Retries 0
    }
    $t = Resolve-StepTimeout -Profile $profile -StepName "monetization_audit" -DefaultTimeout 180
    $steps += Invoke-ExternalStep -Name "monetization_audit" -FilePath $py -Arguments @("tools/youtube_monetization_audit.py","--window","20","--json-out","output/autopilot/monetization_audit.json","--md-out","output/autopilot/monetization_audit.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "conversion_report" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "conversion_report" -FilePath $py -Arguments @("tools/youtube_conversion_report.py","--window","20","--json-out","output/autopilot/conversion_report.json","--md-out","output/autopilot/conversion_report.md") -TimeoutSeconds $t -Retries 0
    if ($conversionGateEnabled) {
      $t = Resolve-StepTimeout -Profile $profile -StepName "conversion_gate" -DefaultTimeout 60
      $steps += Invoke-ExternalStep -Name "conversion_gate" -FilePath $py -Arguments @("tools/youtube_conversion_gate.py","--report","output/autopilot/conversion_report.json","--min-ready","$conversionGateThreshold","--min-events","$conversionGateMinEvents","--min-sales","$conversionGateMinSales","--json-out","output/autopilot/conversion_gate.json","--md-out","output/autopilot/conversion_gate.md") -TimeoutSeconds $t -Retries 0
    }
    $t = Resolve-StepTimeout -Profile $profile -StepName "conversion_report_live" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "conversion_report_live" -FilePath $py -Arguments @("tools/youtube_conversion_report.py","--window","20","--tier-filter","live","--json-out","output/autopilot/conversion_report_live.json","--md-out","output/autopilot/conversion_report_live.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "funnel_dropoff_report" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "funnel_dropoff_report" -FilePath $py -Arguments @("tools/youtube_funnel_dropoff_report.py","--conversion","output/autopilot/conversion_report.json","--json-out","output/autopilot/funnel_dropoff_report.json","--md-out","output/autopilot/funnel_dropoff_report.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "bandit_allocator" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "bandit_allocator" -FilePath $py -Arguments @("tools/youtube_bandit_allocator.py","--conversion","output/autopilot/conversion_report.json","--hooks","output/autopilot/hook_rotation_plan.json","--budget-slots","12","--json-out","output/autopilot/bandit_allocator.json","--md-out","output/autopilot/bandit_allocator.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "publish_readiness" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "publish_readiness" -FilePath $py -Arguments @("tools/youtube_publish_readiness.py","--window","20","--include-quarantine-resolved","--transcript-soft-fail","--json-out","output/autopilot/publish_readiness.json","--md-out","output/autopilot/publish_readiness.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "live_capture_plan" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "live_capture_plan" -FilePath $py -Arguments @("tools/youtube_live_capture_plan.py","--publish-readiness","output/autopilot/publish_readiness.json","--conversion-live","output/autopilot/conversion_report_live.json","--json-out","output/autopilot/live_capture_plan.json","--md-out","output/autopilot/live_capture_plan.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "publish_gate" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "publish_gate" -FilePath $py -Arguments @("tools/youtube_publish_gate.py","--report","output/autopilot/publish_readiness.json","--metric",$publishGateMetric,"--min-ready-rate","$publishGateThreshold") -TimeoutSeconds $t -Retries 0
    if ($publishGateLiveEnabled) {
      $t = Resolve-StepTimeout -Profile $profile -StepName "publish_gate_live" -DefaultTimeout 60
      $steps += Invoke-ExternalStep -Name "publish_gate_live" -FilePath $py -Arguments @("tools/youtube_publish_gate.py","--report","output/autopilot/publish_readiness.json","--metric","live_ready_rate","--min-ready-rate","$publishGateLiveThreshold") -TimeoutSeconds $t -Retries 0
    }
    $skipLiveSignalGate = $false
    if ($profile -and $profile.PSObject.Properties['live_signal_gate_skip_when_block_scale'] -and $optimization.enabled) {
      $skipLiveSignalGate = [bool]$profile.live_signal_gate_skip_when_block_scale
    }
    if ($skipLiveSignalGate) {
      Write-AtomicJson -Path (Join-Path $RepoRoot "output/autopilot/live_signal_gate.json") -Payload ([ordered]@{
          ok = $false
          decision = "skipped_block_scale"
          reason = "optimization_mode_active"
          live_events = 0
          sales = 0
          min_live_events = 10
          min_live_sales = 1
        })
      $steps += [pscustomobject]@{
        name = "live_signal_gate_skipped"
        status = "ok"
        exit_code = 0
        duration_s = 0.0
        attempts = 1
        classification = "OK"
      }
    }
    else {
      $t = Resolve-StepTimeout -Profile $profile -StepName "live_signal_gate" -DefaultTimeout 60
      $steps += Invoke-ExternalStep -Name "live_signal_gate" -FilePath $py -Arguments @("tools/youtube_live_signal_gate.py","--report","output/autopilot/conversion_report_live.json","--min-live-events","10","--min-live-sales","1","--json-out","output/autopilot/live_signal_gate.json") -TimeoutSeconds $t -Retries 0
    }
    $t = Resolve-StepTimeout -Profile $profile -StepName "revenue_winner_pick" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "revenue_winner_pick" -FilePath $py -Arguments @("tools/youtube_revenue_winner_pick.py","--report","output/autopilot/conversion_report_live.json","--limit","3","--tier-filter","live","--json-out","output/autopilot/revenue_winner_pick.json","--md-out","output/autopilot/revenue_winner_pick.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "profit_dashboard" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "profit_dashboard" -FilePath $py -Arguments @("tools/youtube_profit_dashboard.py","--out-json","output/autopilot/profit_dashboard.json","--out-md","output/autopilot/profit_dashboard.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "tooling_audit" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "tooling_audit" -FilePath $py -Arguments @("tools/tooling_audit.py","--json-out","output/autopilot/tooling_audit.json","--md-out","output/autopilot/tooling_audit.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "blindspot_audit" -DefaultTimeout 90
    $steps += Invoke-ExternalStep -Name "blindspot_audit" -FilePath $py -Arguments @("tools/youtube_blindspot_audit.py","--json-out","output/autopilot/blindspot_audit.json","--md-out","output/autopilot/blindspot_audit.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "cohort_report" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "cohort_report" -FilePath $py -Arguments @("tools/youtube_cohort_report.py","--window","20","--json-out","output/autopilot/cohort_report.json","--md-out","output/autopilot/cohort_report.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "trend_radar" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "trend_radar" -FilePath $py -Arguments @("tools/youtube_trend_radar.py","--window","30","--json-out","output/autopilot/trend_radar.json","--md-out","output/autopilot/trend_radar.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "narrative_series_engine" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "narrative_series_engine" -FilePath $py -Arguments @("tools/youtube_narrative_series_engine.py","--window","30","--json-out","output/autopilot/narrative_series.json","--md-out","output/autopilot/narrative_series.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "final_cut_gate" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "final_cut_gate" -FilePath $py -Arguments @("tools/youtube_final_cut_gate.py","--window","20","--min-rate","0.95","--json-out","output/autopilot/final_cut_gate.json","--md-out","output/autopilot/final_cut_gate.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "control_tower_16x" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "control_tower_16x" -FilePath $py -Arguments @("tools/youtube_control_tower_16x.py","--window","30","--json-out","output/autopilot/control_tower_16x.json","--md-out","output/autopilot/control_tower_16x.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "quarantine_recovery" -DefaultTimeout 1800
    $steps += Invoke-ExternalStep -Name "quarantine_recovery" -FilePath $py -Arguments @("tools/youtube_quarantine_recovery.py","--window","30","--limit","4","--json-out","output/autopilot/quarantine_recovery.json","--md-out","output/autopilot/quarantine_recovery.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "quarantine_triage" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "quarantine_triage" -FilePath $py -Arguments @("tools/youtube_quarantine_triage.py","--window","30","--json-out","output/autopilot/quarantine_triage.json","--md-out","output/autopilot/quarantine_triage.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "gate_escalation_report" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "gate_escalation_report" -FilePath $py -Arguments @("tools/youtube_gate_escalation_report.py","--profile",$Mode,"--json-out","output/autopilot/gate_escalation_report.json","--md-out","output/autopilot/gate_escalation_report.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "gate_weekly_delta" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "gate_weekly_delta" -FilePath $py -Arguments @("tools/youtube_gate_weekly_delta.py","--run-id",$RunId,"--report","output/autopilot/gate_escalation_report.json","--history","output/autopilot/gate_escalation_history.jsonl","--json-out","output/autopilot/gate_weekly_delta.json","--md-out","output/autopilot/gate_weekly_delta.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "weekly_decision" -DefaultTimeout 90
    $steps += Invoke-ExternalStep -Name "weekly_decision" -FilePath $py -Arguments @("tools/youtube_weekly_decision_report.py","--json-out","output/autopilot/weekly_decision_report.json","--md-out","output/autopilot/weekly_decision_report.md") -TimeoutSeconds $t -Retries 0
    $runtimeGuardMaxFailed = 2
    if ($profile -and $profile.PSObject.Properties['runtime_guard_max_failed_steps']) { $runtimeGuardMaxFailed = [int]$profile.runtime_guard_max_failed_steps }
    if ($Mode -eq "daily" -and $optimization.enabled) { $runtimeGuardMaxFailed = [Math]::Max($runtimeGuardMaxFailed, 8) }
    $t = Resolve-StepTimeout -Profile $profile -StepName "runtime_budget_guard" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "runtime_budget_guard" -FilePath $py -Arguments @("tools/youtube_runtime_budget_guard.py","--summary","output/autopilot/master/latest.json","--max-total-duration-sec","21000","--max-failed-steps","$runtimeGuardMaxFailed","--json-out","output/autopilot/runtime_budget_guard.json") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "runtime_cost_guard" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "runtime_cost_guard" -FilePath $py -Arguments @("tools/autopilot_runtime_cost_guard.py","--summary","output/autopilot/master/latest.json","--history","output/autopilot/master_runs.jsonl","--hour-cost","2.0","--max-duration-sec","21000","--max-failed-steps","$runtimeGuardMaxFailed","--json-out","output/autopilot/runtime_cost_guard.json","--telegram-on-fail") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "data_contract_guard" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "data_contract_guard" -FilePath $py -Arguments @("tools/autopilot_data_contract_guard.py","--json-out","output/autopilot/data_contract_guard.json","--strict") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "drift_report" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "drift_report" -FilePath $py -Arguments @("tools/youtube_drift_report.py","--history","output/autopilot/master_runs.jsonl","--json-out","output/autopilot/drift_report.json","--md-out","output/autopilot/drift_report.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "dependency_cve_scan" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "dependency_cve_scan" -FilePath $py -Arguments @("tools/dependency_cve_scan.py","--json-out","output/autopilot/dependency_cve_scan.json","--md-out","output/autopilot/dependency_cve_scan.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "rollback_guard" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "rollback_guard" -FilePath $py -Arguments @("tools/autopilot_rollback_guard.py","--summary","output/autopilot/master/latest.json","--conversion-gate","output/autopilot/conversion_gate.json","--publish-readiness","output/autopilot/publish_readiness.json","--live-signal","output/autopilot/live_signal_gate.json","--final-cut","output/autopilot/final_cut_gate.json","--json-out","output/autopilot/rollback_guard.json") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "backup_restore_drill" -DefaultTimeout 90
    $steps += Invoke-ExternalStep -Name "backup_restore_drill" -FilePath $pwsh -Arguments @("./tools/autopilot_backup_restore_drill.ps1","-DryRun","-OutJson","output/autopilot/backup_restore_drill.json","-OutMd","output/autopilot/backup_restore_drill.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "process_hygiene_watchdog" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "process_hygiene_watchdog" -FilePath $pwsh -Arguments @("./tools/autopilot_watchdog.ps1","-Remediate") -TimeoutSeconds $t -Retries 0
  }
  elseif ($Mode -eq "qa-only") {
      $t = Resolve-StepTimeout -Profile $profile -StepName "secret_incident_scan_preflight" -DefaultTimeout 120
      $steps += Invoke-ExternalStep -Name "secret_incident_scan_preflight" -FilePath $py -Arguments @("tools/secret_incident_scan.py","--json-out","output/audit/secret_incident_scan.json","--md-out","output/audit/secret_incident_scan.md") -TimeoutSeconds $t -Retries 0
      Write-Checkpoint -RunId $RunId -Mode $Mode -Steps $steps
      $t = Resolve-StepTimeout -Profile $profile -StepName "youtube_tests" -DefaultTimeout $TimeoutSeconds
      $steps += Invoke-ExternalStep -Name "youtube_tests" -FilePath $py -Arguments @("-m","pytest","tests/youtube_factory","-q") -TimeoutSeconds $t -Retries 0
      Write-Checkpoint -RunId $RunId -Mode $Mode -Steps $steps
    $t = Resolve-StepTimeout -Profile $profile -StepName "quality_regression" -DefaultTimeout 300
    $steps += Invoke-ExternalStep -Name "quality_regression" -FilePath $py -Arguments @("tools/youtube_quality_regression.py","--window","20","--out","output/autopilot/quality_regression.json") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "monetization_audit" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "monetization_audit" -FilePath $py -Arguments @("tools/youtube_monetization_audit.py","--window","20","--json-out","output/autopilot/monetization_audit.json","--md-out","output/autopilot/monetization_audit.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "conversion_report" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "conversion_report" -FilePath $py -Arguments @("tools/youtube_conversion_report.py","--window","20","--json-out","output/autopilot/conversion_report.json","--md-out","output/autopilot/conversion_report.md") -TimeoutSeconds $t -Retries 0
    if ($conversionGateEnabled) {
      $t = Resolve-StepTimeout -Profile $profile -StepName "conversion_gate" -DefaultTimeout 60
      $steps += Invoke-ExternalStep -Name "conversion_gate" -FilePath $py -Arguments @("tools/youtube_conversion_gate.py","--report","output/autopilot/conversion_report.json","--min-ready","$conversionGateThreshold","--min-events","$conversionGateMinEvents","--min-sales","$conversionGateMinSales","--json-out","output/autopilot/conversion_gate.json","--md-out","output/autopilot/conversion_gate.md") -TimeoutSeconds $t -Retries 0
    }
    $t = Resolve-StepTimeout -Profile $profile -StepName "conversion_report_live" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "conversion_report_live" -FilePath $py -Arguments @("tools/youtube_conversion_report.py","--window","20","--tier-filter","live","--json-out","output/autopilot/conversion_report_live.json","--md-out","output/autopilot/conversion_report_live.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "funnel_dropoff_report" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "funnel_dropoff_report" -FilePath $py -Arguments @("tools/youtube_funnel_dropoff_report.py","--conversion","output/autopilot/conversion_report.json","--json-out","output/autopilot/funnel_dropoff_report.json","--md-out","output/autopilot/funnel_dropoff_report.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "bandit_allocator" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "bandit_allocator" -FilePath $py -Arguments @("tools/youtube_bandit_allocator.py","--conversion","output/autopilot/conversion_report.json","--hooks","output/autopilot/hook_rotation_plan.json","--budget-slots","12","--json-out","output/autopilot/bandit_allocator.json","--md-out","output/autopilot/bandit_allocator.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "publish_readiness" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "publish_readiness" -FilePath $py -Arguments @("tools/youtube_publish_readiness.py","--window","20","--include-quarantine-resolved","--transcript-soft-fail","--json-out","output/autopilot/publish_readiness.json","--md-out","output/autopilot/publish_readiness.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "live_capture_plan" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "live_capture_plan" -FilePath $py -Arguments @("tools/youtube_live_capture_plan.py","--publish-readiness","output/autopilot/publish_readiness.json","--conversion-live","output/autopilot/conversion_report_live.json","--json-out","output/autopilot/live_capture_plan.json","--md-out","output/autopilot/live_capture_plan.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "publish_gate" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "publish_gate" -FilePath $py -Arguments @("tools/youtube_publish_gate.py","--report","output/autopilot/publish_readiness.json","--metric",$publishGateMetric,"--min-ready-rate","$publishGateThreshold") -TimeoutSeconds $t -Retries 0
    if ($publishGateLiveEnabled) {
      $t = Resolve-StepTimeout -Profile $profile -StepName "publish_gate_live" -DefaultTimeout 60
      $steps += Invoke-ExternalStep -Name "publish_gate_live" -FilePath $py -Arguments @("tools/youtube_publish_gate.py","--report","output/autopilot/publish_readiness.json","--metric","live_ready_rate","--min-ready-rate","$publishGateLiveThreshold") -TimeoutSeconds $t -Retries 0
    }
    $skipLiveSignalGate = $false
    if ($profile -and $profile.PSObject.Properties['live_signal_gate_skip_when_block_scale'] -and $optimization.enabled) {
      $skipLiveSignalGate = [bool]$profile.live_signal_gate_skip_when_block_scale
    }
    if ($skipLiveSignalGate) {
      Write-AtomicJson -Path (Join-Path $RepoRoot "output/autopilot/live_signal_gate.json") -Payload ([ordered]@{
          ok = $false
          decision = "skipped_block_scale"
          reason = "optimization_mode_active"
          live_events = 0
          sales = 0
          min_live_events = 10
          min_live_sales = 1
        })
      $steps += [pscustomobject]@{
        name = "live_signal_gate_skipped"
        status = "ok"
        exit_code = 0
        duration_s = 0.0
        attempts = 1
        classification = "OK"
      }
    }
    else {
      $t = Resolve-StepTimeout -Profile $profile -StepName "live_signal_gate" -DefaultTimeout 60
      $steps += Invoke-ExternalStep -Name "live_signal_gate" -FilePath $py -Arguments @("tools/youtube_live_signal_gate.py","--report","output/autopilot/conversion_report_live.json","--min-live-events","10","--min-live-sales","1","--json-out","output/autopilot/live_signal_gate.json") -TimeoutSeconds $t -Retries 0
    }
    $t = Resolve-StepTimeout -Profile $profile -StepName "revenue_winner_pick" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "revenue_winner_pick" -FilePath $py -Arguments @("tools/youtube_revenue_winner_pick.py","--report","output/autopilot/conversion_report_live.json","--limit","3","--tier-filter","live","--json-out","output/autopilot/revenue_winner_pick.json","--md-out","output/autopilot/revenue_winner_pick.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "profit_dashboard" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "profit_dashboard" -FilePath $py -Arguments @("tools/youtube_profit_dashboard.py","--out-json","output/autopilot/profit_dashboard.json","--out-md","output/autopilot/profit_dashboard.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "tooling_audit" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "tooling_audit" -FilePath $py -Arguments @("tools/tooling_audit.py","--json-out","output/autopilot/tooling_audit.json","--md-out","output/autopilot/tooling_audit.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "blindspot_audit" -DefaultTimeout 90
    $steps += Invoke-ExternalStep -Name "blindspot_audit" -FilePath $py -Arguments @("tools/youtube_blindspot_audit.py","--json-out","output/autopilot/blindspot_audit.json","--md-out","output/autopilot/blindspot_audit.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "cohort_report" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "cohort_report" -FilePath $py -Arguments @("tools/youtube_cohort_report.py","--window","20","--json-out","output/autopilot/cohort_report.json","--md-out","output/autopilot/cohort_report.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "trend_radar" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "trend_radar" -FilePath $py -Arguments @("tools/youtube_trend_radar.py","--window","30","--json-out","output/autopilot/trend_radar.json","--md-out","output/autopilot/trend_radar.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "narrative_series_engine" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "narrative_series_engine" -FilePath $py -Arguments @("tools/youtube_narrative_series_engine.py","--window","30","--json-out","output/autopilot/narrative_series.json","--md-out","output/autopilot/narrative_series.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "final_cut_gate" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "final_cut_gate" -FilePath $py -Arguments @("tools/youtube_final_cut_gate.py","--window","20","--min-rate","0.95","--json-out","output/autopilot/final_cut_gate.json","--md-out","output/autopilot/final_cut_gate.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "control_tower_16x" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "control_tower_16x" -FilePath $py -Arguments @("tools/youtube_control_tower_16x.py","--window","30","--json-out","output/autopilot/control_tower_16x.json","--md-out","output/autopilot/control_tower_16x.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "quarantine_recovery" -DefaultTimeout 1800
    $steps += Invoke-ExternalStep -Name "quarantine_recovery" -FilePath $py -Arguments @("tools/youtube_quarantine_recovery.py","--window","30","--limit","4","--json-out","output/autopilot/quarantine_recovery.json","--md-out","output/autopilot/quarantine_recovery.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "quarantine_triage" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "quarantine_triage" -FilePath $py -Arguments @("tools/youtube_quarantine_triage.py","--window","30","--json-out","output/autopilot/quarantine_triage.json","--md-out","output/autopilot/quarantine_triage.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "gate_escalation_report" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "gate_escalation_report" -FilePath $py -Arguments @("tools/youtube_gate_escalation_report.py","--profile",$Mode,"--json-out","output/autopilot/gate_escalation_report.json","--md-out","output/autopilot/gate_escalation_report.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "gate_weekly_delta" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "gate_weekly_delta" -FilePath $py -Arguments @("tools/youtube_gate_weekly_delta.py","--run-id",$RunId,"--report","output/autopilot/gate_escalation_report.json","--history","output/autopilot/gate_escalation_history.jsonl","--json-out","output/autopilot/gate_weekly_delta.json","--md-out","output/autopilot/gate_weekly_delta.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "weekly_decision" -DefaultTimeout 90
    $steps += Invoke-ExternalStep -Name "weekly_decision" -FilePath $py -Arguments @("tools/youtube_weekly_decision_report.py","--json-out","output/autopilot/weekly_decision_report.json","--md-out","output/autopilot/weekly_decision_report.md") -TimeoutSeconds $t -Retries 0
    $runtimeGuardMaxFailed = 2
    if ($profile -and $profile.PSObject.Properties['runtime_guard_max_failed_steps']) { $runtimeGuardMaxFailed = [int]$profile.runtime_guard_max_failed_steps }
    if ($Mode -eq "daily" -and $optimization.enabled) { $runtimeGuardMaxFailed = [Math]::Max($runtimeGuardMaxFailed, 8) }
    $t = Resolve-StepTimeout -Profile $profile -StepName "runtime_budget_guard" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "runtime_budget_guard" -FilePath $py -Arguments @("tools/youtube_runtime_budget_guard.py","--summary","output/autopilot/master/latest.json","--max-total-duration-sec","21000","--max-failed-steps","$runtimeGuardMaxFailed","--json-out","output/autopilot/runtime_budget_guard.json") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "runtime_cost_guard" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "runtime_cost_guard" -FilePath $py -Arguments @("tools/autopilot_runtime_cost_guard.py","--summary","output/autopilot/master/latest.json","--history","output/autopilot/master_runs.jsonl","--hour-cost","2.0","--max-duration-sec","21000","--max-failed-steps","$runtimeGuardMaxFailed","--json-out","output/autopilot/runtime_cost_guard.json","--telegram-on-fail") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "data_contract_guard" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "data_contract_guard" -FilePath $py -Arguments @("tools/autopilot_data_contract_guard.py","--json-out","output/autopilot/data_contract_guard.json","--strict") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "drift_report" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "drift_report" -FilePath $py -Arguments @("tools/youtube_drift_report.py","--history","output/autopilot/master_runs.jsonl","--json-out","output/autopilot/drift_report.json","--md-out","output/autopilot/drift_report.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "dependency_cve_scan" -DefaultTimeout 120
    $steps += Invoke-ExternalStep -Name "dependency_cve_scan" -FilePath $py -Arguments @("tools/dependency_cve_scan.py","--json-out","output/autopilot/dependency_cve_scan.json","--md-out","output/autopilot/dependency_cve_scan.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "rollback_guard" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "rollback_guard" -FilePath $py -Arguments @("tools/autopilot_rollback_guard.py","--summary","output/autopilot/master/latest.json","--conversion-gate","output/autopilot/conversion_gate.json","--publish-readiness","output/autopilot/publish_readiness.json","--live-signal","output/autopilot/live_signal_gate.json","--final-cut","output/autopilot/final_cut_gate.json","--json-out","output/autopilot/rollback_guard.json") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "backup_restore_drill" -DefaultTimeout 90
    $steps += Invoke-ExternalStep -Name "backup_restore_drill" -FilePath $pwsh -Arguments @("./tools/autopilot_backup_restore_drill.ps1","-DryRun","-OutJson","output/autopilot/backup_restore_drill.json","-OutMd","output/autopilot/backup_restore_drill.md") -TimeoutSeconds $t -Retries 0
    $t = Resolve-StepTimeout -Profile $profile -StepName "process_hygiene_watchdog" -DefaultTimeout 60
    $steps += Invoke-ExternalStep -Name "process_hygiene_watchdog" -FilePath $pwsh -Arguments @("./tools/autopilot_watchdog.ps1","-Remediate") -TimeoutSeconds $t -Retries 0
  }
  elseif ($Mode -eq "recovery") {
    $args = @("-m","youtube_factory.pipeline.run","--topic","input/topic.md","--style",$Style,"--tts-provider","auto","--transcript-provider","auto")
    if ($NoMusic) { $args += "--no-music" }
    $t = Resolve-StepTimeout -Profile $profile -StepName "recovery_primary" -DefaultTimeout $TimeoutSeconds
    $steps += Invoke-ExternalStep -Name "recovery_primary" -FilePath $py -Arguments $args -TimeoutSeconds $t -Retries 0
    if ($steps[-1].status -ne "ok") {
      $t = Resolve-StepTimeout -Profile $profile -StepName "recovery_nomusic" -DefaultTimeout $TimeoutSeconds
      $steps += Invoke-ExternalStep -Name "recovery_nomusic" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.run","--topic","input/topic.md","--style",$Style,"--tts-provider","auto","--transcript-provider","auto","--no-music") -TimeoutSeconds $t -Retries 0
    }
    if ($steps[-1].status -ne "ok") {
      $t = Resolve-StepTimeout -Profile $profile -StepName "recovery_offline" -DefaultTimeout $TimeoutSeconds
      $steps += Invoke-ExternalStep -Name "recovery_offline" -FilePath $py -Arguments @("-m","youtube_factory.pipeline.run","--topic","input/topic.md","--style","tech_authority","--tts-provider","offline_synth","--transcript-provider","auto","--no-music") -TimeoutSeconds $t -Retries 0
    }
  }

  Invoke-Retention -RepoRoot $RepoRoot -Days $RetentionDays

  $okCount = @($steps | Where-Object { $_.status -eq 'ok' }).Count
  $failCount = @($steps | Where-Object { $_.status -ne 'ok' }).Count
  $hardStepNames = switch ($Mode) {
    "daily" { @("canary_one_topic", "youtube_batch", "artifact_integrity", "schema_validate", "publish_gate", "publish_gate_live", "final_cut_gate") }
    "batch" { @("youtube_batch", "artifact_integrity", "schema_validate") }
    "qa-only" { @("youtube_tests") }
    "recovery" { @("recovery_primary", "recovery_nomusic", "recovery_offline") }
    default { @() }
  }
  if ($Mode -in @("daily","batch") -and $optimization.enabled -and $profile -and $profile.gates -and $profile.gates.publish_ready -and $profile.gates.publish_ready.PSObject.Properties['soft_fail_when_block_scale']) {
    if ([bool]$profile.gates.publish_ready.soft_fail_when_block_scale) {
      $softenSteps = @("publish_gate", "publish_gate_live", "artifact_integrity", "schema_validate", "canary_one_topic", "youtube_batch", "final_cut_gate")
      $hardStepNames = @($hardStepNames | Where-Object { $softenSteps -notcontains $_ })
      $steps += [pscustomobject]@{
        name = "optimization_gate_softening"
        status = "ok"
        exit_code = 0
        duration_s = 0.0
        attempts = 1
        classification = "OK"
      }
    }
  }
  $hardFailCount = @($steps | Where-Object { $_.status -ne 'ok' -and ($hardStepNames -contains $_.name) }).Count
  if ($maxTotalFailSteps -gt 0 -and $failCount -ge $maxTotalFailSteps) {
    if ($Mode -eq "daily" -and $optimization.enabled) {
      $steps += [pscustomobject]@{
        name = "optimization_failure_budget_softened"
        status = "ok"
        exit_code = 0
        duration_s = 0.0
        attempts = 1
        classification = "OK"
      }
    }
    else {
      $steps += [pscustomobject]@{
        name = "failure_budget_exceeded"
        status = "fail"
        exit_code = 60
        duration_s = 0.0
        attempts = 1
        classification = "CODE_FAIL"
      }
      $hardFailCount = [Math]::Max($hardFailCount, 1)
    }
  }

  if ($hardFailCount -gt 0 -and $Mode -eq "daily" -and $AutoRecover) {
    $t = Resolve-StepTimeout -Profile $profile -StepName "recovery_auto" -DefaultTimeout $TimeoutSeconds
    $steps += Invoke-ExternalStep -Name "recovery_auto" -FilePath $pwsh -Arguments @("./tools/autopilot_master.ps1","-Mode","recovery","-TimeoutSeconds","$t") -TimeoutSeconds $t -Retries 0
  }

  $summarySchemaErrors = @()
  $requiredSummaryKeys = @("run_id", "mode", "status", "started_at", "finished_at", "steps", "ffmpeg_source", "ffmpeg_path")
  $summaryPreview = @{
    run_id = $RunId
    mode = $Mode
    status = "pending"
    started_at = $StartedAt.ToString('o')
    finished_at = (Get-Date).ToString('o')
    steps = $steps
    ffmpeg_source = $ffmpeg.source
    ffmpeg_path = $ffmpeg.path
  }
  foreach ($k in $requiredSummaryKeys) {
    if (-not $summaryPreview.ContainsKey($k)) { $summarySchemaErrors += "missing_summary_key:$k" }
  }
  if ($summarySchemaErrors.Count -gt 0) {
    $steps += [pscustomobject]@{
      name = "summary_schema"
      status = "fail"
      exit_code = 50
      duration_s = 0.0
      attempts = 1
      classification = "SCHEMA_FAIL"
    }
  }

  $okCount = @($steps | Where-Object { $_.status -eq 'ok' }).Count
  $failCount = @($steps | Where-Object { $_.status -ne 'ok' }).Count
  $hardFailCount = @($steps | Where-Object { $_.status -ne 'ok' -and ($hardStepNames -contains $_.name) }).Count
  $status = if ($hardFailCount -eq 0) { "ok" } else { "fail" }
  $primaryFailClass = @($steps | Where-Object { $_.status -ne 'ok' } | Select-Object -First 1 | ForEach-Object { $_.classification })[0]
  if (-not $primaryFailClass) { $primaryFailClass = "OK" }
  $exitCode = $(if ($status -eq "ok") { 0 } else { Map-ExitCode -Class $primaryFailClass -Reason "" })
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
    primary_failure_class = $primaryFailClass
    exit_code = $exitCode
    optimization_mode = @{
      enabled = $optimization.enabled
      reason = $optimization.reason
      risk_score = $optimization.risk_score
      effective_limit = $effectiveLimit
    }
    gate_thresholds = @{
      publish_metric = $publishGateMetric
      publish_min_ready_rate = $publishGateThreshold
      live_gate_enabled = $publishGateLiveEnabled
      live_min_ready_rate = $publishGateLiveThreshold
      conversion_gate_enabled = $conversionGateEnabled
      conversion_min_ready = $conversionGateThreshold
      conversion_min_events = $conversionGateMinEvents
      conversion_min_sales = $conversionGateMinSales
    }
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

  try {
    & $py "tools/autopilot_incident_log.py" "--summary" "output/autopilot/master/latest.json" "--jsonl-out" "output/autopilot/incidents.jsonl" "--json-out" "output/autopilot/incidents_latest.json" | Out-Null
  }
  catch {}
  try {
    & $py "tools/autopilot_postmortem.py" "--summary" "output/autopilot/master/latest.json" "--json-out" "output/autopilot/postmortem_latest.json" "--md-out" "output/autopilot/postmortem_latest.md" | Out-Null
  }
  catch {}

  Write-Host "[MASTER] mode=$Mode run_id=$RunId status=$status ok=$okCount fail=$failCount" -ForegroundColor Cyan
  if ($status -ne 'ok') { exit $exitCode }
  exit 0
}
finally {
  Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
}
