param()

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$MonitoringRoot = Split-Path -Parent $ScriptDir
$LogsDir = Join-Path $MonitoringRoot "logs"
$PortFile = Join-Path $LogsDir "port.txt"
$HealthLog = Join-Path $LogsDir "healthcheck.log"
New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null
if (-not (Test-Path $HealthLog)) { New-Item -ItemType File -Path $HealthLog | Out-Null }

$port = 8787
if (Test-Path $PortFile) {
  $raw = (Get-Content $PortFile -ErrorAction SilentlyContinue).Trim()
  if ($raw -match "^\d+$") { $port = [int]$raw }
}
Set-Content -Path $PortFile -Value $port -Encoding UTF8

$statusUrl = "http://127.0.0.1:$port/api/status"
$dashboardUrl = "http://127.0.0.1:$port/dashboard.html"
try {
  $statusResp = Invoke-WebRequest -Uri $statusUrl -Method Get -TimeoutSec 5
  if ($statusResp.StatusCode -ne 200) {
    throw "Unerwarteter HTTP-Status fuer /api/status: $($statusResp.StatusCode)"
  }
  $dashResp = Invoke-WebRequest -Uri $dashboardUrl -Method Get -TimeoutSec 5
  if ($dashResp.StatusCode -ne 200) {
    throw "Unerwarteter HTTP-Status fuer /dashboard.html: $($dashResp.StatusCode)"
  }

  $status = $statusResp.Content | ConvertFrom-Json -ErrorAction Stop
  $payload = @{
    ok = $true
    status_code = 200
    dashboard_status_code = $dashResp.StatusCode
    port = $port
    checked_at = (Get-Date -Format o)
    status = $status
  }
  Add-Content -Path $HealthLog -Value "$(Get-Date -Format o) OK status=200 dashboard=200 port=$port"
  $payload | ConvertTo-Json -Depth 8
  exit 0
} catch {
  $err = $_.Exception.Message
  $msg = "$(Get-Date -Format o) ERROR $err"
  Add-Content -Path $HealthLog -Value $msg
  @{
    ok = $false
    status_code = 0
    port = $port
    checked_at = (Get-Date -Format o)
    error = $err
  } | ConvertTo-Json -Depth 6
  exit 1
}
