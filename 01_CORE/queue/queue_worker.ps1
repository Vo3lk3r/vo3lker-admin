param(
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [int]$MaxTasks = 1,
  [string]$QueueFile = "",
  [string]$TrustFile = "",
  [string]$RunnersFile = ""
)

$ErrorActionPreference = "Stop"

$AutopilotScript = Join-Path $Root "05_SCRIPTS\vo3lkr_autopilot_once.ps1"
$LogFile = Join-Path $Root "01_CORE\monitoring\logs\runner.log"
$ResolvedQueueFile = if ($QueueFile) { $QueueFile } else { Join-Path $Root "01_CORE\queue\queue.json" }
$ResolvedTrustFile = if ($TrustFile) { $TrustFile } else { Join-Path $Root "01_CORE\trust\trust.json" }
$ResolvedRunnersFile = if ($RunnersFile) { $RunnersFile } else { Join-Path $Root "01_CORE\runners\runners.json" }

function Get-Now {
  return (Get-Date -Format o)
}

function Load-JsonArray {
  param([string]$Path)
  if (-not (Test-Path $Path)) { return @() }
  try {
    $raw = Get-Content -Path $Path -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) { return @() }
    $obj = $raw | ConvertFrom-Json -Depth 20
    if ($obj -is [System.Array]) { return @($obj) }
    return @()
  } catch {
    return @()
  }
}

function Get-QueuedCount {
  param([string]$Path)
  $rows = Load-JsonArray -Path $Path
  return @($rows | Where-Object { $_.status -eq "queued" }).Count
}

function Invoke-AutopilotOnce {
  $output = & pwsh -NoProfile -ExecutionPolicy Bypass -File $AutopilotScript `
    -QueueFile $ResolvedQueueFile `
    -TrustFile $ResolvedTrustFile `
    -RunnersFile $ResolvedRunnersFile
  $exitCode = $LASTEXITCODE
  $jsonText = ($output | Out-String).Trim()
  $parsed = $null
  if ($jsonText) {
    try {
      $parsed = $jsonText | ConvertFrom-Json -Depth 30
    } catch {
      $parsed = $null
    }
  }
  return [pscustomobject]@{
    ExitCode = $exitCode
    Output = $jsonText
    Parsed = $parsed
  }
}

if (-not (Test-Path $AutopilotScript)) {
  throw "Autopilot once script missing: $AutopilotScript"
}

if ($MaxTasks -lt 1) {
  throw "MaxTasks must be >= 1"
}

$processed = 0
$failed = 0
$blocked = 0
$idleReached = $false

for ($i = 0; $i -lt $MaxTasks; $i++) {
  $queuedBefore = Get-QueuedCount -Path $ResolvedQueueFile
  if ($queuedBefore -le 0) {
    $idleReached = $true
    break
  }

  $result = Invoke-AutopilotOnce
  if (-not $result.Parsed) {
    $failed++
    Add-Content -Path $LogFile -Value "$(Get-Now) queue_worker autopilot_once_parse_failed exit=$($result.ExitCode)"
    continue
  }

  $status = [string]$result.Parsed.status
  if ($status -eq "idle") {
    $idleReached = $true
    break
  }

  if ($status -in @("done", "failed", "blocked", "approval_required")) {
    $processed++
  }
  if ($status -eq "failed") {
    $failed++
  }
  if ($status -in @("blocked", "approval_required")) {
    $blocked++
  }

  $taskId = ""
  if ($result.Parsed.task -and $result.Parsed.task.task_id) {
    $taskId = [string]$result.Parsed.task.task_id
  }
  Add-Content -Path $LogFile -Value "$(Get-Now) queue_worker autopilot_once status=$status task=$taskId exit=$($result.ExitCode)"
}

$queuedAfter = Get-QueuedCount -Path $ResolvedQueueFile
Add-Content -Path $LogFile -Value "$(Get-Now) queue_worker processed=$processed failed=$failed blocked=$blocked queued_after=$queuedAfter idle_reached=$idleReached"

[pscustomobject]@{
  ok = ($failed -eq 0)
  processed = $processed
  failed = $failed
  blocked = $blocked
  queued_after = $queuedAfter
  idle_reached = $idleReached
  queue_file = $ResolvedQueueFile
} | ConvertTo-Json -Depth 6

if ($failed -gt 0) {
  exit 1
}
exit 0
