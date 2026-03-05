param(
  [switch]$Variants
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$runner = if ($Variants) {
  Join-Path $root "01_CORE\orchestrator\variant_runner.py"
} else {
  Join-Path $root "01_CORE\orchestrator\topic_orchestrator.py"
}

if (-not (Test-Path $runner -PathType Leaf)) {
  throw "Runner not found: $runner"
}

$env:PYTHONPATH = "$root\01_CORE\orchestrator;$root\01_CORE;$env:PYTHONPATH"
$json = python $runner
$json

try {
  $obj = $json | ConvertFrom-Json -ErrorAction Stop
  if ($obj.index_path) {
    Write-Output "INDEX_PATH: $($obj.index_path)"
  }
} catch {
  # keep raw output only
}

exit $LASTEXITCODE
