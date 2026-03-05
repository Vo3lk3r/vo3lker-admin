param(
  [Parameter(Mandatory = $true)]
  [string]$Topic
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$builder = Join-Path $root "01_CORE\planning\series_builder.py"
if (-not (Test-Path $builder -PathType Leaf)) {
  throw "series_builder.py not found: $builder"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
python $builder --topic $Topic
exit $LASTEXITCODE
