param()

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$script = Join-Path $root "01_CORE\prompt_registry\sync_prompts.py"
if (-not (Test-Path $script -PathType Leaf)) {
  throw "sync_prompts.py not found: $script"
}

$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
python $script
exit $LASTEXITCODE
