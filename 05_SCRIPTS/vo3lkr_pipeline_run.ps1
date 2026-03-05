param(
  [string]$ConfigPath = ""
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$engine = Join-Path $root "01_CORE\pipelines\revenue_v1\pipeline_engine.py"
$defaultConfig = Join-Path $root "01_CORE\pipelines\revenue_v1\pipeline_config.json"

if (-not (Test-Path $engine -PathType Leaf)) {
  throw "pipeline_engine.py not found: $engine"
}

if ([string]::IsNullOrWhiteSpace($ConfigPath)) {
  $ConfigPath = $defaultConfig
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
python $engine --config $ConfigPath
exit $LASTEXITCODE
