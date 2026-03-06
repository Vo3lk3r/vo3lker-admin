param()

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$MonitoringRoot = Split-Path -Parent $ScriptDir
$LogsDir = Join-Path $MonitoringRoot "logs"
$PidFile = Join-Path $LogsDir "server.pid"
$PortFile = Join-Path $LogsDir "port.txt"
$SelfHealLog = Join-Path $LogsDir "self_heal.log"
$MaintenanceFile = Join-Path $LogsDir "dashboard.maintenance"
$StartScript = Join-Path $MonitoringRoot "scripts\start_dashboard.ps1"

New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null
if (-not (Test-Path $SelfHealLog)) { New-Item -ItemType File -Path $SelfHealLog | Out-Null }

function Write-SelfHealLog {
  param([string]$Message)
  Add-Content -Path $SelfHealLog -Value "$(Get-Date -Format o) $Message"
}

function Test-MaintenanceSuppressed {
  if (-not (Test-Path $MaintenanceFile)) {
    return $false
  }

  try {
    $untilRaw = (Get-Content $MaintenanceFile -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
    $until = [datetimeoffset]::Parse($untilRaw)
    if ($until -gt [datetimeoffset]::UtcNow) {
      Write-SelfHealLog "maintenance_active until=$($until.ToString('o')) action=skip"
      return $true
    }
  } catch {
    Write-SelfHealLog "maintenance_marker_invalid action=remove"
  }

  Remove-Item $MaintenanceFile -Force -ErrorAction SilentlyContinue
  return $false
}

function Get-DashboardPort {
  $port = 8787
  if (Test-Path $PortFile) {
    $portRaw = (Get-Content $PortFile -ErrorAction SilentlyContinue).Trim()
    if ($portRaw -match '^\d+$') { $port = [int]$portRaw }
  }
  return $port
}

function Test-EndpointHealthy {
  param([int]$Port)
  try {
    $res = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/api/status" -TimeoutSec 4
    return ($res.StatusCode -eq 200)
  } catch {
    return $false
  }
}

function Resolve-ListeningPid {
  param([int]$Port)

  try {
    $conn = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $Port -State Listen -ErrorAction Stop | Select-Object -First 1
    if ($conn -and $conn.OwningProcess -gt 0) { return [int]$conn.OwningProcess }
  } catch {
  }

  try {
    $line = netstat -ano -p tcp | Select-String -Pattern "127\.0\.0\.1:$Port\s+LISTENING\s+(\d+)" | Select-Object -First 1
    if ($line -and ($line.Matches.Count -gt 0)) {
      $pid = [int]$line.Matches[0].Groups[1].Value
      if ($pid -gt 0) { return $pid }
    }
  } catch {
  }

  return $null
}

function Test-DashboardHealthy {
  $port = Get-DashboardPort
  if (-not (Test-EndpointHealthy -Port $port)) { return $false }

  $pidRaw = if (Test-Path $PidFile) { (Get-Content $PidFile -ErrorAction SilentlyContinue).Trim() } else { "" }
  if ($pidRaw -match '^\d+$') {
    $proc = Get-Process -Id ([int]$pidRaw) -ErrorAction SilentlyContinue
    if ($proc) { return $true }
  }

  $listenerPid = Resolve-ListeningPid -Port $port
  if ($listenerPid) {
    Set-Content -Path $PidFile -Value $listenerPid -Encoding UTF8
    return $true
  }

  return $true
}

function Start-DashboardWithRetry {
  param([int]$MaxAttempts = 3)

  for ($attempt = 1; $attempt -le $MaxAttempts; $attempt++) {
    Write-SelfHealLog "dashboard_start_attempt=$attempt"
    $starter = Start-Process -FilePath "pwsh.exe" `
      -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $StartScript, "-MaxAttempts", "1") `
      -PassThru

    $finished = $starter.WaitForExit(30000)
    if (-not $finished) {
      try { Stop-Process -Id $starter.Id -Force -ErrorAction SilentlyContinue } catch {}
      Write-SelfHealLog "dashboard_start_attempt=$attempt result=timeout"
      continue
    }

    if ($starter.ExitCode -ne 0) {
      Write-SelfHealLog "dashboard_start_attempt=$attempt result=error exit=$($starter.ExitCode)"
      continue
    }

    $port = Get-DashboardPort
    $ok = $false
    for ($i = 0; $i -lt 6; $i++) {
      if (Test-EndpointHealthy -Port $port) { $ok = $true; break }
      Start-Sleep -Milliseconds 700
    }
    if ($ok) {
      $listenerPid = Resolve-ListeningPid -Port $port
      if ($listenerPid) { Set-Content -Path $PidFile -Value $listenerPid -Encoding UTF8 }
      Write-SelfHealLog "dashboard_start_attempt=$attempt result=ok port=$port"
      return $true
    }

    Write-SelfHealLog "dashboard_start_attempt=$attempt result=unhealthy_after_start port=$port"
  }

  return $false
}

$lockName = "Global\Vo3lk3rEnsureDashboardLock"
$mutex = [System.Threading.Mutex]::new($false, $lockName)
$hasLock = $false
try {
  $hasLock = $mutex.WaitOne(0)
  if (-not $hasLock) {
    Write-SelfHealLog "ensure_lock_busy lock=$lockName action=skip"
    exit 0
  }

  if (Test-MaintenanceSuppressed) {
    exit 0
  }

  if (Test-DashboardHealthy) {
    Write-SelfHealLog "dashboard_healthy=true action=none"
    exit 0
  }

  Write-SelfHealLog "dashboard_healthy=false action=start"
  if (Start-DashboardWithRetry -MaxAttempts 3) {
    Write-SelfHealLog "dashboard_start_result=ok"
    exit 0
  }

  Write-SelfHealLog "dashboard_start_result=error exit=1"
  exit 1
} catch {
  Write-SelfHealLog "dashboard_start_result=exception message=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
} finally {
  if ($hasLock) { $mutex.ReleaseMutex() | Out-Null }
  $mutex.Dispose()
}
