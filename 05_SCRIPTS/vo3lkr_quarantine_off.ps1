param(
  [string]$Reason = "manual_resume"
)

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$script = Join-Path $root "01_CORE\guardian\quarantine_mode.py"

if (-not (Test-Path $script -PathType Leaf)) {
  throw "quarantine_mode.py missing: $script"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
python $script --disable --reason $Reason
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Output "GUARDIAN QUARANTINE: OFF"
