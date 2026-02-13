<#
.SYNOPSIS
Autopilot watchdog for stale locks and orphaned test/run processes.
#>
[CmdletBinding()]
param(
  [int]$StaleLockMinutes = 20,
  [int]$OrphanAgeMinutes = 30,
  [switch]$Remediate,
  [string]$JsonOut = "output/autopilot/process_hygiene.json",
  [string]$MdOut = "output/autopilot/process_hygiene.md"
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$LockPath = Join-Path $RepoRoot "output\autopilot\master.lock"
$JsonPath = Join-Path $RepoRoot $JsonOut
$MdPath = Join-Path $RepoRoot $MdOut
New-Item -ItemType Directory -Path (Split-Path -Parent $JsonPath) -Force | Out-Null

function Write-AtomicJson {
  param([string]$Path, [object]$Payload)
  $tmp = "$Path.tmp"
  $json = $Payload | ConvertTo-Json -Depth 20 -Compress
  Set-Content -LiteralPath $tmp -Value $json -Encoding utf8
  Move-Item -LiteralPath $tmp -Destination $Path -Force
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

$now = Get-Date
$lockExists = Test-Path -LiteralPath $LockPath
$lockPid = 0
$lockRunId = ""
$lockAgeMin = 0.0
$lockHeartbeatAgeMin = 0.0
$lockPidAlive = $false
$staleLock = $false
$staleLockReason = ""

if ($lockExists) {
  $lockMtime = (Get-Item -LiteralPath $LockPath).LastWriteTime
  $lockAgeMin = [Math]::Round(($now - $lockMtime).TotalMinutes, 2)
  try {
    $lock = Get-Content -LiteralPath $LockPath -Raw | ConvertFrom-Json
    if ($lock.PSObject.Properties["pid"]) { $lockPid = [int]$lock.pid }
    if ($lock.PSObject.Properties["run_id"]) { $lockRunId = [string]$lock.run_id }
    if ($lock.PSObject.Properties["last_heartbeat_at"] -and $lock.last_heartbeat_at) {
      $hb = [datetime]::Parse([string]$lock.last_heartbeat_at)
      $lockHeartbeatAgeMin = [Math]::Round(($now - $hb).TotalMinutes, 2)
    }
    else {
      $lockHeartbeatAgeMin = $lockAgeMin
    }
  }
  catch {
    $lockHeartbeatAgeMin = $lockAgeMin
  }
  $lockPidAlive = Test-ProcessAlive -ProcessId $lockPid
  $freshHeartbeatGraceMin = 2.0
  $heartbeatExpired = $lockHeartbeatAgeMin -gt $StaleLockMinutes
  $pidMissingButFresh = (-not $lockPidAlive) -and ($lockHeartbeatAgeMin -le $freshHeartbeatGraceMin)
  if ($heartbeatExpired -or ((-not $lockPidAlive) -and (-not $pidMissingButFresh))) {
    $staleLock = $true
    if ($heartbeatExpired) {
      $staleLockReason = "heartbeat_timeout"
    }
    elseif (-not $lockPidAlive) {
      $staleLockReason = "pid_not_alive"
    }
  }
}

$orphanCutoff = $now.AddMinutes(-1 * $OrphanAgeMinutes)
$candidateProcs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
  $_.Name -eq "python.exe" -and (
    $_.CommandLine -match "\\.venv\\Scripts\\pytest\.exe" -or
    $_.CommandLine -match "-m pytest" -or
    $_.CommandLine -match "youtube_factory\.pipeline\.batch_run" -or
    $_.CommandLine -match "autopilot_master\.ps1"
  )
}

$orphans = @()
foreach ($p in $candidateProcs) {
  $start = $null
  try { $start = [Management.ManagementDateTimeConverter]::ToDateTime($p.CreationDate) } catch {}
  if (-not $start) { continue }
  if ($start -gt $orphanCutoff) { continue }
  if ($lockPid -gt 0 -and $p.ProcessId -eq $lockPid -and $lockPidAlive) { continue }
  $orphans += [pscustomobject]@{
    pid = [int]$p.ProcessId
    started_at = $start.ToString("o")
    age_minutes = [Math]::Round(($now - $start).TotalMinutes, 2)
    command = [string]$p.CommandLine
  }
}

$cleaned = 0
if ($Remediate) {
  if ($staleLock -and (Test-Path -LiteralPath $LockPath)) {
    Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
  }
  foreach ($o in $orphans) {
    try {
      Stop-Process -Id $o.pid -Force -ErrorAction Stop
      $cleaned++
    }
    catch {}
  }
}

$actions = New-Object System.Collections.Generic.List[string]
if ($staleLock) { [void]$actions.Add("stale_lock_detected:$staleLockReason") }
if ($orphans.Count -gt 0) { [void]$actions.Add("orphan_processes_detected") }
if ($Remediate -and $cleaned -gt 0) { [void]$actions.Add("killed_orphan_processes:$cleaned") }
if ($Remediate -and $staleLock) { [void]$actions.Add("removed_stale_lock") }
if ($actions.Count -eq 0) { [void]$actions.Add("no_action_needed") }

$status = if (($staleLock -eq $false) -and ($orphans.Count -eq 0)) { "ok" } else { "warn" }
if ($Remediate -and $staleLock -eq $false -and $orphans.Count -eq 0) { $status = "ok" }

$report = [ordered]@{
  generated_at = $now.ToString("o")
  status = $status
  remediated = [bool]$Remediate
  stale_lock = [bool]$staleLock
  stale_lock_reason = $staleLockReason
  lock = [ordered]@{
    exists = [bool]$lockExists
    run_id = $lockRunId
    pid = $lockPid
    pid_alive = [bool]$lockPidAlive
    age_minutes = $lockAgeMin
    heartbeat_age_minutes = $lockHeartbeatAgeMin
  }
  orphan_processes = $orphans.Count
  cleaned_processes = $cleaned
  actions = @($actions)
}

Write-AtomicJson -Path $JsonPath -Payload $report

$orphanLines = @($orphans | Select-Object -First 8 | ForEach-Object { "- pid=$($_.pid) age_min=$($_.age_minutes)" })
if ($orphanLines.Count -eq 0) { $orphanLines = @("- none") }
$md = @"
# Process Hygiene
- generated_at: $($report.generated_at)
- status: $($report.status)
- remediated: $($report.remediated)
- stale_lock: $($report.stale_lock)
- stale_lock_reason: $($report.stale_lock_reason)
- lock_run_id: $($report.lock.run_id)
- lock_pid_alive: $($report.lock.pid_alive)
- lock_heartbeat_age_minutes: $($report.lock.heartbeat_age_minutes)
- orphan_processes: $($report.orphan_processes)
- cleaned_processes: $($report.cleaned_processes)
- actions: $($report.actions -join '; ')

## Orphans (Top 8)
$($orphanLines -join "`n")
"@
Set-Content -LiteralPath $MdPath -Value $md -Encoding utf8
Write-Host ("process_hygiene_json=" + $JsonPath)
Write-Host ("process_hygiene_md=" + $MdPath)
