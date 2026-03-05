param(
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$engine = Join-Path $root "01_CORE\governor\governor_engine.py"
$logFile = Join-Path $root "01_CORE\monitoring\logs\governor.log"

if (-not (Test-Path $engine -PathType Leaf)) {
  throw "governor_engine.py not found: $engine"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
$args = @($engine)
if ($Once) {
  $args += "--once"
}

python @args
$rc = $LASTEXITCODE

$entry = @{
  time = (Get-Date).ToUniversalTime().ToString("o")
  event = "governor_script_run"
  payload = @{
    once = [bool]$Once
    exit_code = $rc
  }
} | ConvertTo-Json -Compress
Add-Content -Path $logFile -Value $entry -Encoding utf8

exit $rc
