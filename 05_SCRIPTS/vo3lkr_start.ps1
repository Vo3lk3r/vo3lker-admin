param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$logFile = Join-Path $root "01_CORE\monitoring\logs\system.log"
$pidDir = Join-Path $root "01_CORE\monitoring\logs"
$monitorPidFile = Join-Path $pidDir "monitoring.pid"
$civPidFile = Join-Path $pidDir "civilization.pid"

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"

$monitorProc = Start-Process -FilePath "python" -ArgumentList @("01_CORE\monitoring\telemetry_server.py") -WorkingDirectory $root -PassThru -WindowStyle Hidden
Set-Content -Path $monitorPidFile -Value $monitorProc.Id -Encoding ascii

$civProc = Start-Process -FilePath "python" -ArgumentList @("01_CORE\civilization\civ_api.py") -WorkingDirectory $root -PassThru -WindowStyle Hidden
Set-Content -Path $civPidFile -Value $civProc.Id -Encoding ascii

$entry = @{
  time = (Get-Date).ToUniversalTime().ToString("o")
  event = "superboot_start"
  payload = @{
    monitoring_pid = $monitorProc.Id
    civilization_pid = $civProc.Id
    control_matrix = "http://127.0.0.1:8788/dashboard.html"
  }
} | ConvertTo-Json -Compress
Add-Content -Path $logFile -Value $entry -Encoding utf8

Write-Output "VO3LK3R start: monitoring + civilization + control matrix initialized."
