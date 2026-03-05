param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$api = Join-Path $root "01_CORE\civilization\civ_api.py"
$pidFile = Join-Path $PSScriptRoot "civ_api.pid"
$stdoutFile = Join-Path $PSScriptRoot "civ_api.stdout.log"
$stderrFile = Join-Path $PSScriptRoot "civ_api.stderr.log"

if (-not (Test-Path $api)) {
  throw "civ_api.py not found: $api"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
$proc = Start-Process -FilePath "python" -ArgumentList @($api) -PassThru -WindowStyle Hidden -WorkingDirectory $root -RedirectStandardOutput $stdoutFile -RedirectStandardError $stderrFile
Set-Content -Path $pidFile -Value $proc.Id -Encoding ascii

$logFile = Join-Path $PSScriptRoot "civilization_actions.log.jsonl"
$entry = @{
  ts = (Get-Date).ToUniversalTime().ToString("o")
  component = "scripts"
  event = "start_civ_engine"
  payload = @{
    pid = $proc.Id
    bind = "127.0.0.1"
    port = 8791
  }
} | ConvertTo-Json -Compress
Add-Content -Path $logFile -Value $entry -Encoding utf8

Write-Output "Civilization API started on 127.0.0.1:8791 (PID $($proc.Id))."
