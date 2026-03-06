param()

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$MonitoringRoot = Split-Path -Parent $ScriptDir
$LogsDir = Join-Path $MonitoringRoot "logs"
$PidFile = Join-Path $LogsDir "server.pid"
$PortFile = Join-Path $LogsDir "port.txt"
$MaintenanceFile = Join-Path $LogsDir "dashboard.maintenance"
$ServerLog = Join-Path $LogsDir "server.log"
$ServerErrLog = Join-Path $LogsDir "server.err.log"
$RuntimeLog = Join-Path $LogsDir "control_center_runtime.log"

New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null
if (-not (Test-Path $ServerLog)) { New-Item -ItemType File -Path $ServerLog | Out-Null }

function Write-ServerLog {
  param([string]$Message)
  Add-Content -Path $ServerLog -Value "$(Get-Date -Format o) [stop_dashboard] $Message"
}

function Set-MaintenanceWindow {
  param([int]$Seconds = 120)

  $until = [datetimeoffset]::UtcNow.AddSeconds($Seconds).ToString("o")
  Set-Content -Path $MaintenanceFile -Value $until -Encoding UTF8
  Write-ServerLog "maintenance_window_set until=$until"
}

function Resolve-ListeningPid {
  param([int]$Port)

  try {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop | Select-Object -First 1
    if ($conn -and $conn.OwningProcess -gt 0) { return [int]$conn.OwningProcess }
  } catch {
  }

  try {
    foreach ($line in @(netstat -ano -p tcp)) {
      $text = [string]$line
      if ($text -notmatch "[:\.]$Port(\s|$)") { continue }
      if ($text -notmatch "LISTENING|ABH") { continue }
      $parts = $text -split "\s+" | Where-Object { $_ }
      if ($parts.Count -lt 5) { continue }
      $candidate = $parts[-1]
      if ($candidate -match "^\d+$") {
        $pid = [int]$candidate
        if ($pid -gt 0) { return $pid }
      }
    }
  } catch {
  }

  return $null
}

function Resolve-UvicornPidFromLog {
  if (-not (Test-Path $ServerErrLog)) {
    return $null
  }

  try {
    $line = Get-Content -LiteralPath $ServerErrLog -Tail 40 |
      Select-String -Pattern "Started server process \[(\d+)\]" |
      Select-Object -Last 1
    if ($line -and $line.Matches.Count -gt 0) {
      $pid = [int]$line.Matches[0].Groups[1].Value
      if ($pid -gt 0) { return $pid }
    }
  } catch {
  }

  return $null
}

function Resolve-AppStartupPidFromRuntimeLog {
  if (-not (Test-Path $RuntimeLog)) {
    return $null
  }

  try {
    $lines = Get-Content -LiteralPath $RuntimeLog -Tail 40 -ErrorAction Stop
    for ($i = @($lines).Count - 1; $i -ge 0; $i--) {
      $text = [string]@($lines)[$i]
      if ($text -notmatch '"event"\s*:\s*"app_startup"') { continue }
      try {
        $payload = $text | ConvertFrom-Json -ErrorAction Stop
        if ($payload.pid -as [int] -and [int]$payload.pid -gt 0) {
          return [int]$payload.pid
        }
      } catch {
      }
    }
  } catch {
  }

  return $null
}

function Wait-EndpointDown {
  param(
    [int]$Port,
    [int]$Attempts = 16,
    [int]$SleepMs = 500,
    [int]$ConsecutiveFailuresRequired = 3
  )

  if ($Port -le 0) { return $true }

  $failures = 0
  for ($i = 0; $i -lt $Attempts; $i++) {
    try {
      $resp = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/api/status" -TimeoutSec 2
      if ($resp.StatusCode -eq 200) {
        $failures = 0
      } else {
        $failures++
      }
    } catch {
      $failures++
    }

    if ($failures -ge $ConsecutiveFailuresRequired) {
      return $true
    }
    Start-Sleep -Milliseconds $SleepMs
  }

  return $false
}

$portRaw = if (Test-Path $PortFile) { (Get-Content $PortFile -ErrorAction SilentlyContinue).Trim() } else { "" }
$targetPort = if ($portRaw -match "^\d+$") { [int]$portRaw } else { 0 }
$runtimePid = Resolve-AppStartupPidFromRuntimeLog
$uvicornPid = Resolve-UvicornPidFromLog
$pidRaw = if (Test-Path $PidFile) { (Get-Content $PidFile -ErrorAction SilentlyContinue).Trim() } else { "" }
$targetPid = $null

Set-MaintenanceWindow

if ($runtimePid) {
  $runtimeProc = Get-Process -Id $runtimePid -ErrorAction SilentlyContinue
  Write-ServerLog "runtime_pid_candidate=$runtimePid alive=$([bool]$runtimeProc)"
  if ($runtimeProc) {
    $targetPid = $runtimePid
  }
}

if ($uvicornPid) {
  $uvicornProc = Get-Process -Id $uvicornPid -ErrorAction SilentlyContinue
  Write-ServerLog "uvicorn_pid_candidate=$uvicornPid alive=$([bool]$uvicornProc)"
  if (($null -eq $targetPid) -and $uvicornProc) {
    $targetPid = $uvicornPid
  }
}

if (($null -eq $targetPid) -and ($pidRaw -match "^\d+$")) {
  $targetPid = [int]$pidRaw
}

if ($null -eq $targetPid) {
  if ($targetPort -gt 0) {
    $listenerPid = Resolve-ListeningPid -Port $targetPort
    if ($listenerPid) {
      $targetPid = $listenerPid
      Write-ServerLog "pid_recovered_from_listener listener_pid=$listenerPid port=$targetPort"
    }
  }
}

if ($null -eq $targetPid) {
  Write-ServerLog "no_pid_file_no_listener port=$targetPort"
  "Keine PID-Datei gefunden."
  exit 0
}

$proc = Get-Process -Id $targetPid -ErrorAction SilentlyContinue
if ($proc) {
  Stop-Process -Id $targetPid -Force -ErrorAction Stop
  Write-ServerLog "process_stopped pid=$targetPid"
  "Dashboard-Prozess gestoppt: PID=$targetPid"
} else {
  $listenerPid = $null
  if ($targetPort -gt 0) {
    $listenerPid = Resolve-ListeningPid -Port $targetPort
    if (-not $listenerPid) {
      $listenerPid = Resolve-AppStartupPidFromRuntimeLog
    }
    if (-not $listenerPid) {
      $listenerPid = Resolve-UvicornPidFromLog
    }
  }

  if ($listenerPid -and ($listenerPid -ne $targetPid)) {
    Stop-Process -Id $listenerPid -Force -ErrorAction Stop
    Write-ServerLog "process_stopped_via_port stale_pid=$targetPid listener_pid=$listenerPid port=$targetPort"
    "Dashboard-Prozess gestoppt: PID=$listenerPid"
  } else {
    Write-ServerLog "process_missing pid=$targetPid"
    "Prozess mit PID $targetPid laeuft nicht mehr."
  }
}

if ($targetPort -gt 0) {
  $down = Wait-EndpointDown -Port $targetPort
  Write-ServerLog "endpoint_down_confirmed=$down port=$targetPort"
  if (-not $down) {
    Write-ServerLog "endpoint_still_up port=$targetPort action=keep_artifacts"
    exit 1
  }
}

Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
Remove-Item $PortFile -Force -ErrorAction SilentlyContinue
Write-ServerLog "pid_file_removed"
