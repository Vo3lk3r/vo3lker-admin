param()

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$MonitoringRoot = Split-Path -Parent $ScriptDir
$LogsDir = Join-Path $MonitoringRoot "logs"
$PidFile = Join-Path $LogsDir "server.pid"
$ServerLog = Join-Path $LogsDir "server.log"

New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null
if (-not (Test-Path $ServerLog)) { New-Item -ItemType File -Path $ServerLog | Out-Null }

function Write-ServerLog {
  param([string]$Message)
  Add-Content -Path $ServerLog -Value "$(Get-Date -Format o) [stop_dashboard] $Message"
}

if (-not (Test-Path $PidFile)) {
  Write-ServerLog "no_pid_file"
  "Keine PID-Datei gefunden."
  exit 0
}

$pidRaw = (Get-Content $PidFile -ErrorAction SilentlyContinue).Trim()
if (-not ($pidRaw -match "^\d+$")) {
  Write-ServerLog "invalid_pid_file value=$pidRaw action=remove"
  "PID-Datei ist ungueltig."
  Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
  exit 0
}

$targetPid = [int]$pidRaw
$proc = Get-Process -Id $targetPid -ErrorAction SilentlyContinue
if ($proc) {
  Stop-Process -Id $targetPid -Force -ErrorAction Stop
  Write-ServerLog "process_stopped pid=$targetPid"
  "Dashboard-Prozess gestoppt: PID=$targetPid"
} else {
  Write-ServerLog "process_missing pid=$targetPid"
  "Prozess mit PID $targetPid laeuft nicht mehr."
}

Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
Write-ServerLog "pid_file_removed"
