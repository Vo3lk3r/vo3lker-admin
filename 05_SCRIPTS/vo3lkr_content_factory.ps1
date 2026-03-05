param(
  [Parameter(Mandatory = $true)]
  [string]$Topic,
  [int]$Episodes = 3,
  [ValidateSet("full","publish_only","shorts_only","ab_only")]
  [string]$Mode = "full"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$runner = Join-Path $root "01_CORE\content_factory\factory_runner.py"
if (-not (Test-Path $runner -PathType Leaf)) {
  throw "factory_runner.py not found: $runner"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
$json = python $runner --topic $Topic --episodes $Episodes --mode $Mode
$json

try {
  $obj = $json | ConvertFrom-Json -ErrorAction Stop
  $runDir = $obj.run.run_dir
  if (-not [string]::IsNullOrWhiteSpace($runDir)) {
    Write-Output "OUTPUT_FOLDER: $runDir"
  }
} catch {
  # keep raw json output if parsing fails
}

exit $LASTEXITCODE
