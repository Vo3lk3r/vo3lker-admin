param(
  [string]$InputRun = ""
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$builder = Join-Path $root "01_CORE\publishing\pack_builder.py"

if (-not (Test-Path $builder -PathType Leaf)) {
  throw "pack_builder.py not found: $builder"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"

if ([string]::IsNullOrWhiteSpace($InputRun)) {
  python $builder
} else {
  python $builder --input-run $InputRun
}

exit $LASTEXITCODE
