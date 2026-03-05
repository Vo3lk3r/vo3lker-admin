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

$generator = Join-Path $root "01_CORE\writing\hook_generator.py"
if (-not (Test-Path $generator -PathType Leaf)) {
  throw "hook_generator.py not found: $generator"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
python $generator --topic $Topic
exit $LASTEXITCODE
