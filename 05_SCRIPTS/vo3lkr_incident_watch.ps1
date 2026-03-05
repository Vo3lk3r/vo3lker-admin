param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$engine = Join-Path $root "01_CORE\incident\incident_engine.py"
$logFile = Join-Path $root "01_CORE\monitoring\logs\incident.log"

if (-not (Test-Path $engine -PathType Leaf)) {
  throw "incident_engine.py not found: $engine"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"

while ($true) {
  python $engine --once
  $exitCode = $LASTEXITCODE

  $entry = @{
    time = (Get-Date).ToUniversalTime().ToString("o")
    event = "incident_watch_cycle"
    payload = @{ exit_code = $exitCode }
  } | ConvertTo-Json -Compress
  Add-Content -Path $logFile -Value $entry -Encoding utf8

  Start-Sleep -Seconds 60
}
