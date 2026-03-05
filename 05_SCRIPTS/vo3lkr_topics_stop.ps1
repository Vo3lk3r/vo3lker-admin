param(
  [string]$RunId = ""
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$stopManager = Join-Path $root "01_CORE\orchestrator\stop_manager.py"
if (-not (Test-Path $stopManager -PathType Leaf)) {
  throw "stop_manager.py not found: $stopManager"
}

$env:PYTHONPATH = "$root\01_CORE\orchestrator;$root\01_CORE;$env:PYTHONPATH"
if ([string]::IsNullOrWhiteSpace($RunId)) {
  python $stopManager
} else {
  python $stopManager --run-id $RunId
}
exit $LASTEXITCODE
