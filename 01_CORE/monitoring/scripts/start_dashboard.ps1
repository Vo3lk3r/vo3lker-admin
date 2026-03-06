param(
  [int]$MaxAttempts = 3
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$MonitoringRoot = Split-Path -Parent $ScriptDir
$RepoRoot = Split-Path -Parent (Split-Path -Parent $MonitoringRoot)
$AppDir = Join-Path $MonitoringRoot "app"
$TelemetryServer = Join-Path $MonitoringRoot "telemetry_server.py"
$TelemetryEntryPoint = Join-Path $MonitoringRoot "run_telemetry_server.py"
$ControlCenterEntryPoint = Join-Path $AppDir "run_control_center.py"
$RuntimeHelper = Join-Path $ScriptDir "control_center_runtime.ps1"
$LogsDir = Join-Path $MonitoringRoot "logs"
$PidFile = Join-Path $LogsDir "server.pid"
$PortFile = Join-Path $LogsDir "port.txt"
$MaintenanceFile = Join-Path $LogsDir "dashboard.maintenance"
$ServerLog = Join-Path $LogsDir "server.log"
$ServerErrLog = Join-Path $LogsDir "server.err.log"
$RuntimeLog = Join-Path $LogsDir "control_center_runtime.log"

. $RuntimeHelper

New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null
if (-not (Test-Path $ServerLog)) { New-Item -ItemType File -Path $ServerLog | Out-Null }
if (-not (Test-Path $ServerErrLog)) { New-Item -ItemType File -Path $ServerErrLog | Out-Null }

function Write-ServerLog {
  param([string]$Message)
  Add-Content -Path $ServerLog -Value "$(Get-Date -Format o) [start_dashboard] $Message"
}

function Clear-MaintenanceWindow {
  if (Test-Path $MaintenanceFile) {
    Remove-Item $MaintenanceFile -Force -ErrorAction SilentlyContinue
    Write-ServerLog "maintenance_window_cleared"
  }
}

function Resolve-PythonLauncher {
  param([string]$RepoRoot)

  $runtimeConfig = Get-ControlCenterRuntimeConfig

  $pythonCore = "C:\\Users\\volke\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe"
  if (Test-Path $pythonCore) {
    return [pscustomobject]@{
      Exe = $pythonCore
      Prefix = @()
      Environment = (Get-ControlCenterPythonEnvironment -RepoRoot $RepoRoot -MonitoringRoot $MonitoringRoot -PackagesRoot $runtimeConfig.PackagesRoot)
    }
  }

  $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
  if ($pythonCmd) {
    return [pscustomobject]@{
      Exe = $pythonCmd.Source
      Prefix = @()
      Environment = (Get-ControlCenterPythonEnvironment -RepoRoot $RepoRoot -MonitoringRoot $MonitoringRoot -PackagesRoot $runtimeConfig.PackagesRoot)
    }
  }

  $pyCmd = Get-Command py -ErrorAction SilentlyContinue
  if ($pyCmd) {
    return [pscustomobject]@{
      Exe = $pyCmd.Source
      Prefix = @("-3")
      Environment = (Get-ControlCenterPythonEnvironment -RepoRoot $RepoRoot -MonitoringRoot $MonitoringRoot -PackagesRoot $runtimeConfig.PackagesRoot)
    }
  }

  throw "Python nicht gefunden. Erwartet: py -3, python im PATH oder pythoncore-3.14-64."
}

function Resolve-DashboardBackend {
  param(
    [string]$RepoRoot,
    [object]$TelemetryLauncherSpec
  )

  $runtime = Resolve-ControlCenterRuntime
  $probe = Test-ControlCenterDependencyStack -Launcher $runtime.Launcher
  if ($runtime.IsProvisioned -and $probe.Healthy) {
    return [pscustomobject]@{
      Name = "fastapi_uvicorn"
      Launcher = $runtime.Launcher
      WorkingDirectory = $AppDir
      Arguments = @() + $runtime.Launcher.Prefix + @($ControlCenterEntryPoint, "--detach", "--host", "127.0.0.1", "--port")
      Probe = $probe
    }
  }

  return [pscustomobject]@{
    Name = "telemetry_server_fallback"
    Launcher = $TelemetryLauncherSpec
    WorkingDirectory = $RepoRoot
    Arguments = @() + $TelemetryLauncherSpec.Prefix + @($TelemetryEntryPoint, "--host", "127.0.0.1", "--port")
    Probe = $probe
  }
}

function Start-ProcessWithEnvironment {
  param(
    [Parameter(Mandatory = $true)]
    [string]$FilePath,
    [Parameter(Mandatory = $true)]
    [string[]]$Arguments,
    [Parameter(Mandatory = $true)]
    [string]$WorkingDirectory,
    [Parameter(Mandatory = $true)]
    [string]$StdOutPath,
    [Parameter(Mandatory = $true)]
    [string]$StdErrPath,
    [hashtable]$Environment = @{}
  )

  return Start-Process -FilePath $FilePath `
    -ArgumentList $Arguments `
    -WorkingDirectory $WorkingDirectory `
    -RedirectStandardOutput $StdOutPath `
    -RedirectStandardError $StdErrPath `
    -Environment $Environment `
    -PassThru
}

function Test-PortFree {
  param([int]$Port)

  $listener = $null
  try {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $Port)
    $listener.Start()
    return $true
  } catch {
    return $false
  } finally {
    if ($listener -ne $null) { $listener.Stop() }
  }
}

function Wait-Endpoint200 {
  param(
    [string]$Url,
    [int]$Attempts = 20,
    [int]$SleepMs = 500
  )

  for ($i = 0; $i -lt $Attempts; $i++) {
    try {
      $resp = Invoke-WebRequest -Uri $Url -TimeoutSec 3
      if ($resp.StatusCode -eq 200) { return $true }
    } catch {
    }
    Start-Sleep -Milliseconds $SleepMs
  }
  return $false
}

function Resolve-ListeningPid {
  param(
    [int]$Port,
    [int]$Attempts = 30,
    [int]$SleepMs = 300
  )

  for ($i = 0; $i -lt $Attempts; $i++) {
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
    Start-Sleep -Milliseconds $SleepMs
  }

  return $null
}

function Resolve-UvicornPidFromLog {
  try {
    $line = Get-Content -LiteralPath $ServerErrLog -Tail 40 -ErrorAction Stop |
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

function Test-AcceptableFallbackProcess {
  param(
    [Parameter(Mandatory = $true)]
    [System.Diagnostics.Process]$Process
  )

  $acceptableNames = @("python", "python3", "py")
  if ($acceptableNames -contains $Process.ProcessName.ToLowerInvariant()) {
    return $true
  }

  $path = ""
  try {
    $path = [string]$Process.Path
  } catch {
  }

  if ($path -and (($path -match "\\python(?:3(?:\.\d+)?)?\.exe$") -or ($path -match "\\py\.exe$"))) {
    return $true
  }

  return $false
}

function Stop-PreviousPid {
  if (-not (Test-Path $PidFile)) { return $false }
  $oldPidRaw = (Get-Content $PidFile -ErrorAction SilentlyContinue).Trim()
  if (-not ($oldPidRaw -match '^\d+$')) { return $false }
  $oldPid = [int]$oldPidRaw
  $oldProc = Get-Process -Id $oldPid -ErrorAction SilentlyContinue
  if (-not $oldProc) { return $false }

  $oldPort = 8787
  if (Test-Path $PortFile) {
    $portRaw = (Get-Content $PortFile -ErrorAction SilentlyContinue).Trim()
    if ($portRaw -match '^\d+$') { $oldPort = [int]$portRaw }
  }

  if (Wait-Endpoint200 -Url "http://127.0.0.1:$oldPort/api/status" -Attempts 2 -SleepMs 250) {
    Write-ServerLog "existing_instance_healthy pid=$oldPid port=$oldPort action=keep"
    Set-Content -Path $PidFile -Value $oldPid -Encoding UTF8
    Set-Content -Path $PortFile -Value $oldPort -Encoding UTF8
    return $true
  }

  Write-ServerLog "stale_pid_detected pid=$oldPid action=stop_before_restart"
  try { Stop-Process -Id $oldPid -Force -ErrorAction Stop } catch {}
  return $false
}

function Start-Once {
  param(
    [int]$Port,
    [object]$TelemetryLauncher,
    [object]$Backend
  )

  $allArgs = @()
  if ($Backend.Name -eq "fastapi_uvicorn") {
    $allArgs = @() + $Backend.Arguments + @("$Port")
  } elseif ($Backend.Name -eq "telemetry_server_fallback") {
    $allArgs = @() + $Backend.Arguments + @("$Port")
  } else {
    throw "Unknown dashboard backend: $($Backend.Name)"
  }

  $proc = Start-ProcessWithEnvironment `
    -FilePath $Backend.Launcher.Exe `
    -Arguments $allArgs `
    -WorkingDirectory $Backend.WorkingDirectory `
    -StdOutPath $ServerLog `
    -StdErrPath $ServerErrLog `
    -Environment $Backend.Launcher.Environment

  Write-ServerLog "spawned_process pid=$($proc.Id) port=$Port backend=$($Backend.Name) probe_reason=$($Backend.Probe.Reason)"
  if ($Backend.Probe.Output) {
    Write-ServerLog ("backend_probe_output=" + ($Backend.Probe.Output -replace "[\r\n]+", " | "))
  }
  Set-Content -Path $PortFile -Value $Port -Encoding UTF8

  $statusOk = Wait-Endpoint200 -Url "http://127.0.0.1:$Port/api/status"
  $dashOk = Wait-Endpoint200 -Url "http://127.0.0.1:$Port/dashboard.html"
  if (-not ($statusOk -and $dashOk)) {
    try { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue } catch {}
    Write-ServerLog "startup_failed pid=$($proc.Id) port=$Port status_ok=$statusOk dashboard_ok=$dashOk"
    return $false
  }

  # Stabilization: endpoint must stay reachable beyond the initial warm-up.
  for ($i = 0; $i -lt 12; $i++) {
    Start-Sleep -Seconds 1
    if (-not (Wait-Endpoint200 -Url "http://127.0.0.1:$Port/api/status" -Attempts 2 -SleepMs 300)) {
      try { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue } catch {}
      Write-ServerLog "startup_unstable pid=$($proc.Id) port=$Port step=$i"
      return $false
    }
  }

  $resolvedPid = Resolve-ListeningPid -Port $Port
  if ($resolvedPid) {
    Set-Content -Path $PortFile -Value $Port -Encoding UTF8
    Set-Content -Path $PidFile -Value $resolvedPid -Encoding UTF8
    Write-ServerLog "startup_ok pid=$resolvedPid launcher_pid=$($proc.Id) port=$Port"
    "Dashboard gestartet. PID=$resolvedPid, Port=$Port"
    return $true
  }

  $runtimePid = Resolve-AppStartupPidFromRuntimeLog
  if ($runtimePid) {
    $runtimeProc = Get-Process -Id $runtimePid -ErrorAction SilentlyContinue
    if ($runtimeProc) {
      Set-Content -Path $PortFile -Value $Port -Encoding UTF8
      Set-Content -Path $PidFile -Value $runtimePid -Encoding UTF8
      Write-ServerLog "startup_ok pid=$runtimePid launcher_pid=$($proc.Id) port=$Port pid_resolution=runtime_log"
      "Dashboard gestartet. PID=$runtimePid, Port=$Port"
      return $true
    }
  }

  $uvicornPid = Resolve-UvicornPidFromLog
  if ($uvicornPid) {
    $uvicornProc = Get-Process -Id $uvicornPid -ErrorAction SilentlyContinue
    if ($uvicornProc) {
      Set-Content -Path $PortFile -Value $Port -Encoding UTF8
      Set-Content -Path $PidFile -Value $uvicornPid -Encoding UTF8
      Write-ServerLog "startup_ok pid=$uvicornPid launcher_pid=$($proc.Id) port=$Port pid_resolution=uvicorn_log"
      "Dashboard gestartet. PID=$uvicornPid, Port=$Port"
      return $true
    }
  }

  $finalStatusOk = Wait-Endpoint200 -Url "http://127.0.0.1:$Port/api/status" -Attempts 2 -SleepMs 300
  $fallbackProc = Get-Process -Id $proc.Id -ErrorAction SilentlyContinue
  if ($finalStatusOk -and $fallbackProc -and (Test-AcceptableFallbackProcess -Process $fallbackProc)) {
    Set-Content -Path $PortFile -Value $Port -Encoding UTF8
    Set-Content -Path $PidFile -Value $proc.Id -Encoding UTF8
    Write-ServerLog "startup_ok pid=$($proc.Id) port=$Port pid_resolution=fallback process_name=$($fallbackProc.ProcessName)"
    "Dashboard gestartet. PID=$($proc.Id), Port=$Port"
    return $true
  }

  if ($finalStatusOk -and $fallbackProc) {
    Write-ServerLog "startup_failed pid=$($proc.Id) port=$Port reason=untrusted_fallback_process process_name=$($fallbackProc.ProcessName)"
  } else {
    Write-ServerLog "startup_failed pid=$($proc.Id) port=$Port reason=no_listener_pid"
  }
  return $false
}

$lockName = "Global\Vo3lk3rStartDashboardLock"
$mutex = [System.Threading.Mutex]::new($false, $lockName)
$hasLock = $false
try {
  $hasLock = $mutex.WaitOne(0)
  if (-not $hasLock) {
    Write-ServerLog "start_lock_busy lock=$lockName action=skip"
    "Dashboard-Start laeuft bereits in einem anderen Prozess."
    exit 0
  }

  $telemetryLauncher = Resolve-PythonLauncher -RepoRoot $RepoRoot
  $backend = Resolve-DashboardBackend -RepoRoot $RepoRoot -TelemetryLauncherSpec $telemetryLauncher
  Write-ServerLog "selected_backend=$($backend.Name) reason=$($backend.Probe.Reason)"
  Clear-MaintenanceWindow
  if (Stop-PreviousPid) {
    "Dashboard bereits aktiv. Kein Neustart notwendig."
    exit 0
  }

  $startPort = 8787
  if (Test-Path $PortFile) {
    $portRaw = (Get-Content $PortFile -ErrorAction SilentlyContinue).Trim()
    if ($portRaw -match '^\d+$') { $startPort = [int]$portRaw }
  }

  for ($attempt = 1; $attempt -le $MaxAttempts; $attempt++) {
    $port = $startPort + ($attempt - 1)
    while (-not (Test-PortFree -Port $port)) {
      Write-ServerLog "port_in_use port=$port action=increment attempt=$attempt"
      $port++
    }

    Write-ServerLog "selected_port=$port attempt=$attempt"
    if (Start-Once -Port $port -TelemetryLauncher $TelemetryLauncher -Backend $backend) {
      exit 0
    }
  }

  throw "Dashboard Start fehlgeschlagen nach $MaxAttempts Versuchen."
} finally {
  if ($hasLock) { $mutex.ReleaseMutex() | Out-Null }
  $mutex.Dispose()
}
