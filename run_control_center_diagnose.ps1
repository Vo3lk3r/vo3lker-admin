[CmdletBinding()]
param(
  [string]$Workspace = "",
  [switch]$Json
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Resolve-WorkspaceRoot {
  param([string]$RequestedRoot)

  $candidates = New-Object System.Collections.Generic.List[string]
  if (-not [string]::IsNullOrWhiteSpace($RequestedRoot)) {
    $candidates.Add($RequestedRoot) | Out-Null
  }
  if (-not [string]::IsNullOrWhiteSpace($env:VO3LKR_ROOT)) {
    $candidates.Add($env:VO3LKR_ROOT) | Out-Null
  }
  $candidates.Add($PSScriptRoot) | Out-Null

  foreach ($candidate in $candidates) {
    if ([string]::IsNullOrWhiteSpace($candidate)) { continue }
    try {
      $resolved = (Resolve-Path -LiteralPath $candidate -ErrorAction Stop).Path
      if (Test-Path -LiteralPath (Join-Path $resolved "01_CORE") -PathType Container) {
        return $resolved
      }
    } catch {
      continue
    }
  }

  throw "Workspace root could not be resolved."
}

function Invoke-Step {
  param(
    [string]$Label,
    [string]$ScriptPath,
    [string[]]$Args = @()
  )

  $output = & pwsh -NoProfile -ExecutionPolicy Bypass -File $ScriptPath @Args 2>&1
  $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
  [pscustomobject]@{
    label = $Label
    script = $ScriptPath
    exit_code = $exitCode
    ok = ($exitCode -eq 0)
    output = @($output | ForEach-Object { $_.ToString() })
  }
}

function Get-ProcessSnapshot {
  param(
    [string]$PidPath,
    [int]$Port
  )

  $pidRaw = ""
  $storedPid = $null
  $listenerPid = $null
  $listenerActive = $false
  $processAlive = $false

  if (Test-Path -LiteralPath $PidPath -PathType Leaf) {
    $pidRaw = (Get-Content -LiteralPath $PidPath -Raw).Trim()
    if ($pidRaw -match '^\d+$') {
      $storedPid = [int]$pidRaw
      $proc = Get-Process -Id $storedPid -ErrorAction SilentlyContinue
      $processAlive = ($null -ne $proc)
    }
  }

  try {
    $conn = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $Port -State Listen -ErrorAction Stop | Select-Object -First 1
    if ($conn -and $conn.OwningProcess -gt 0) {
      $listenerPid = [int]$conn.OwningProcess
      $listenerActive = $true
    }
  } catch {
  }

  if (-not $listenerActive) {
    try {
      $resp = Invoke-WebRequest -Uri ("http://127.0.0.1:{0}/api/status" -f $Port) -TimeoutSec 3 -ErrorAction Stop
      if ($resp.StatusCode -eq 200) {
        $listenerActive = $true
      }
    } catch {
    }
  }

  [pscustomobject]@{
    pid_file_value = $storedPid
    process_alive = $processAlive
    listener_active = $listenerActive
    listener_pid = $listenerPid
    pid_matches_listener = ($storedPid -ne $null -and $listenerPid -ne $null -and $storedPid -eq $listenerPid)
  }
}

function Get-LogTail {
  param(
    [string]$Path,
    [int]$Lines = 20
  )

  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
    return @()
  }
  try {
    return @(Get-Content -LiteralPath $Path -Tail $Lines -ErrorAction Stop)
  } catch {
    return @()
  }
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$logsDir = Join-Path $Workspace "01_CORE\monitoring\logs"
$portFile = Join-Path $logsDir "port.txt"
$pidFile = Join-Path $logsDir "server.pid"
$serverErrLog = Join-Path $logsDir "server.err.log"
$serverLog = Join-Path $logsDir "server.log"
$runtimeLog = Join-Path $logsDir "control_center_runtime.log"
$dataDir = Join-Path $Workspace "01_CORE\dev_agent\data"
$latestPath = Join-Path $dataDir "control_center_diagnose_latest.json"

$steps = @(
  [pscustomobject]@{ Label = "ensure_dashboard"; Script = (Join-Path $Workspace "01_CORE\monitoring\scripts\ensure_dashboard.ps1"); Args = @() },
  [pscustomobject]@{ Label = "control_center_refresh"; Script = (Join-Path $Workspace "run_control_center_refresh.ps1"); Args = @("-Workspace", $Workspace, "-Json") },
  [pscustomobject]@{ Label = "control_center_probe"; Script = (Join-Path $Workspace "run_control_center_http_probe.ps1"); Args = @() }
)

$results = foreach ($step in $steps) {
  Invoke-Step -Label $step.Label -ScriptPath $step.Script -Args $step.Args
}

$port = 8787
if (Test-Path -LiteralPath $portFile -PathType Leaf) {
  $portRaw = (Get-Content -LiteralPath $portFile -Raw).Trim()
  if ($portRaw -match '^\d+$') {
    $port = [int]$portRaw
  }
}

$processSnapshot = Get-ProcessSnapshot -PidPath $pidFile -Port $port
$overallStatus = if (@($results | Where-Object { -not $_.ok }).Count -gt 0) { "warn" } elseif ($processSnapshot.listener_active) { "ok" } else { "warn" }
$payload = [pscustomobject]@{
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  port = $port
  overall_status = $overallStatus
  runtime = $processSnapshot
  logs = [pscustomobject]@{
    server_log_tail = Get-LogTail -Path $serverLog
    server_err_tail = Get-LogTail -Path $serverErrLog
    runtime_log_tail = Get-LogTail -Path $runtimeLog
  }
  steps = $results
}

New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
$payload | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $latestPath -Encoding UTF8

if ($Json) {
  $payload | ConvertTo-Json -Depth 20
} else {
  foreach ($result in $results) {
    $state = if ($result.ok) { "ok" } else { "warn" }
    Write-Host ("[{0}] {1}" -f $state.ToUpperInvariant(), $result.label)
  }
  Write-Host ("listener_active={0} listener_pid={1} pid_matches_listener={2}" -f $processSnapshot.listener_active, $processSnapshot.listener_pid, $processSnapshot.pid_matches_listener)
  Write-Host ("overall_status={0}" -f $overallStatus)
  Write-Host ("Report: {0}" -f $latestPath)
}

if ($overallStatus -eq "warn") { exit 1 }
exit 0
