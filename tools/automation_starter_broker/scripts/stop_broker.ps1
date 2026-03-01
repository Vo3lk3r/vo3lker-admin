param()

$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$pidFile = Join-Path $repoRoot "tools\automation_starter_broker\runtime\broker.pid"

if (-not (Test-Path -LiteralPath $pidFile)) {
  Write-Host "Broker PID file not found."
  exit 0
}

$pidRaw = (Get-Content -LiteralPath $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
if (-not $pidRaw) {
  Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
  Write-Host "Broker PID file was empty and has been removed."
  exit 0
}

$brokerPid = [int]$pidRaw
$proc = Get-Process -Id $brokerPid -ErrorAction SilentlyContinue
if ($proc) {
  Stop-Process -Id $brokerPid -Force -ErrorAction Stop
  Write-Host "Broker stopped (PID=$brokerPid)."
}
else {
  Write-Host "Broker process PID=$brokerPid not running."
}

Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
