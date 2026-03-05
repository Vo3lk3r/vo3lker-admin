param(
  [string]$ConfigPath = ""
)

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$scriptPath = Join-Path $root "01_CORE\reports\daily_summary.py"
$defaultConfig = Join-Path $root "01_CORE\reports\report_config.json"
$dailyLog = Join-Path $root "01_CORE\monitoring\logs\daily_report.log"

if (-not (Test-Path $scriptPath -PathType Leaf)) {
  throw "daily_summary.py not found: $scriptPath"
}

if ([string]::IsNullOrWhiteSpace($ConfigPath)) {
  $ConfigPath = $defaultConfig
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
python $scriptPath --config $ConfigPath
$rc = $LASTEXITCODE

$entry = @{
  time = (Get-Date).ToUniversalTime().ToString("o")
  event = "daily_report_script_run"
  payload = @{
    exit_code = $rc
    config = $ConfigPath
  }
} | ConvertTo-Json -Compress
Add-Content -Path $dailyLog -Value $entry -Encoding utf8

exit $rc
