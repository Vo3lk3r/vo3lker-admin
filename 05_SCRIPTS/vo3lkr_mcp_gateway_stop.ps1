param()

$ErrorActionPreference = "Stop"
$root = "C:\Users\volke\Vo3lk3r"
$pidFile = Join-Path $root "01_CORE\mcp_gateway\gateway_logs\gateway.pid"

if (-not (Test-Path $pidFile)) {
  Write-Host "Gateway PID file not found. Nothing to stop."
  exit 0
}

try {
  $gatewayPid = [int](Get-Content -Raw $pidFile).Trim()
  Stop-Process -Id $gatewayPid -Force -ErrorAction Stop
  Remove-Item $pidFile -Force
  Write-Host "MCP gateway stopped (pid=$gatewayPid)."
}
catch {
  Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
  Write-Host "Gateway process not running. PID file cleared."
}
