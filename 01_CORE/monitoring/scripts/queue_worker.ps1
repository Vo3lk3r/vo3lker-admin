param(
  [switch]$Loop,
  [int]$IntervalSeconds = 5
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$ScriptsRoot = Join-Path $MonitoringRoot "scripts"
$DataDir = Join-Path $MonitoringRoot "data"
$LogsDir = Join-Path $MonitoringRoot "logs"
$QueueFile = Join-Path $DataDir "queue.json"
$ApprovalsFile = Join-Path $DataDir "approvals.json"
$QueueLog = Join-Path $LogsDir "queue.log"

function Write-QueueLog {
  param([string]$Event, [string]$Message)
  Add-Content -Path $QueueLog -Value "$(Get-Date -Format o) event=$Event message=$Message"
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

function Save-Json {
  param([string]$Path, [object]$Value)
  $json = $Value | ConvertTo-Json -Depth 20
  Set-Content -Path $Path -Value $json -Encoding UTF8
}

function Is-Approved {
  param([object]$Task, [array]$Approvals)
  if (-not $Task.requires_approval) { return $true }
  if ($Task.approval_token -eq "APPROVE_DESTRUCTIVE_STEP") { return $true }

  foreach ($a in $Approvals) {
    if ($a.task_id -eq $Task.id -and $a.status -eq "approved") {
      return $true
    }
  }
  return $false
}

function Run-Worker {
  param([object]$Task)

  $worker = if ($Task.type -eq "codex") { "codex_worker.ps1" } else { "automation_worker.ps1" }
  $workerPath = Join-Path $ScriptsRoot $worker

  $taskPayload = $Task | ConvertTo-Json -Depth 20 -Compress
  $out = & pwsh -NoProfile -File $workerPath -TaskJson $taskPayload 2>&1
  $exitCode = $LASTEXITCODE

  return [pscustomobject]@{
    ExitCode = $exitCode
    Output = ($out | Out-String)
  }
}

function Process-OneTick {
  $queue = Load-JsonArray -Path $QueueFile
  $approvals = Load-JsonArray -Path $ApprovalsFile

  $task = $queue | Where-Object { $_.status -eq "queued" } | Select-Object -First 1
  if (-not $task) {
    Write-QueueLog -Event "idle" -Message "no queued task"
    return
  }

  if (-not (Is-Approved -Task $task -Approvals $approvals)) {
    foreach ($q in $queue) {
      if ($q.id -eq $task.id) {
        $q.status = "blocked"
        $q.started_at = $null
        $q.ended_at = $null
      }
    }
    Save-Json -Path $QueueFile -Value $queue
    Write-QueueLog -Event "blocked" -Message "id=$($task.id) requires approval"
    return
  }

  foreach ($q in $queue) {
    if ($q.id -eq $task.id) {
      $q.status = "running"
      $q.started_at = (Get-Date -Format o)
    }
  }
  Save-Json -Path $QueueFile -Value $queue
  Write-QueueLog -Event "start" -Message "id=$($task.id) type=$($task.type)"

  $res = Run-Worker -Task $task

  $queue = Load-JsonArray -Path $QueueFile
  foreach ($q in $queue) {
    if ($q.id -eq $task.id) {
      $q.status = if ($res.ExitCode -eq 0) { "done" } else { "failed" }
      $q.ended_at = (Get-Date -Format o)
      $q.log_ref = "logs/queue.log"
    }
  }
  Save-Json -Path $QueueFile -Value $queue

  Write-QueueLog -Event "end" -Message "id=$($task.id) exit=$($res.ExitCode)"
}

if ($Loop) {
  while ($true) {
    Process-OneTick
    Start-Sleep -Seconds $IntervalSeconds
  }
} else {
  Process-OneTick
}
