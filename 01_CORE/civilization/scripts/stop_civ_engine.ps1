param()

$ErrorActionPreference = "Stop"

$pidFile = Join-Path $PSScriptRoot "civ_api.pid"
$logFile = Join-Path $PSScriptRoot "civilization_actions.log.jsonl"

if (-not (Test-Path $pidFile)) {
  Write-Output "No running Civilization API found."
  exit 0
}

$pidRaw = (Get-Content -Path $pidFile -Raw).Trim()
if ($pidRaw -match "^[0-9]+$") {
  $pid = [int]$pidRaw
  $proc = Get-Process -Id $pid -ErrorAction SilentlyContinue
  if ($null -ne $proc) {
    Stop-Process -Id $pid -Force
    Write-Output "Stopped Civilization API (PID $pid)."
  } else {
    Write-Output "PID $pid not active."
  }

  $entry = @{
    ts = (Get-Date).ToUniversalTime().ToString("o")
    component = "scripts"
    event = "stop_civ_engine"
    payload = @{ pid = $pid }
  } | ConvertTo-Json -Compress
  Add-Content -Path $logFile -Value $entry -Encoding utf8
}

Remove-Item -Path $pidFile -Force -ErrorAction SilentlyContinue
