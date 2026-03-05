param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$watcher = Join-Path $root "01_CORE\agent_factory\deploy\auto_stop_on_violation.py"
$logFile = Join-Path $root "01_CORE\monitoring\logs\agent_autostop.log"

if (-not (Test-Path $watcher -PathType Leaf)) {
  throw "auto_stop_on_violation.py not found: $watcher"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"

while ($true) {
  python $watcher --once
  $rc = $LASTEXITCODE

  $entry = @{
    time = (Get-Date).ToUniversalTime().ToString("o")
    event = "agent_watch_ps_cycle"
    payload = @{ exit_code = $rc }
  } | ConvertTo-Json -Compress
  Add-Content -Path $logFile -Value $entry -Encoding utf8

  Start-Sleep -Seconds 30
}
