param(
  [int]$Lines = 200
)

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$watcher = Join-Path $root "01_CORE\agent_factory\deploy\auto_kill_on_error.py"
$logFile = Join-Path $root "01_CORE\monitoring\logs\agent_autokill.log"

if (-not (Test-Path $watcher -PathType Leaf)) {
  throw "auto_kill_on_error.py not found: $watcher"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"

while ($true) {
  python $watcher --once --lines $Lines
  $rc = $LASTEXITCODE

  $entry = @{
    time = (Get-Date).ToUniversalTime().ToString("o")
    event = "agent_autokill_watch_cycle"
    payload = @{ exit_code = $rc; lines = $Lines }
  } | ConvertTo-Json -Compress
  Add-Content -Path $logFile -Value $entry -Encoding utf8

  Start-Sleep -Seconds 20
}
