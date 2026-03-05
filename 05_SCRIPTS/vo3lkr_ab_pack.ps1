param(
  [string]$InputPath = ""
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$builder = Join-Path $root "01_CORE\publishing\ab_pack_builder.py"
if (-not (Test-Path $builder -PathType Leaf)) {
  throw "ab_pack_builder.py not found: $builder"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"

if ([string]::IsNullOrWhiteSpace($InputPath)) {
  python $builder
} else {
  python $builder --input $InputPath
}

exit $LASTEXITCODE
