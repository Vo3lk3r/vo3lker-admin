param(
  [Parameter(Mandatory = $true)]
  [string]$InputPath,
  [string]$OutputPath = ""
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$scorer = Join-Path $root "01_CORE\scoring\title_scorer.py"
if (-not (Test-Path $scorer -PathType Leaf)) {
  throw "title_scorer.py not found: $scorer"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"

if ([string]::IsNullOrWhiteSpace($OutputPath)) {
  python $scorer --input $InputPath
} else {
  python $scorer --input $InputPath --output $OutputPath
}

exit $LASTEXITCODE
