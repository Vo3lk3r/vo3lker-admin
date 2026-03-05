param(
  [string]$RunId = "",
  [string]$InputRun = "",
  [string]$ScriptText = ""
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$runner = Join-Path $root "01_CORE\assets\hooks\hooks_runner.py"
if (-not (Test-Path $runner -PathType Leaf)) {
  throw "hooks_runner.py not found: $runner"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
$argsList = @()
if (-not [string]::IsNullOrWhiteSpace($RunId)) { $argsList += @("--run-id", $RunId) }
if (-not [string]::IsNullOrWhiteSpace($InputRun)) { $argsList += @("--input-run", $InputRun) }
if (-not [string]::IsNullOrWhiteSpace($ScriptText)) { $argsList += @("--script-text", $ScriptText) }

python $runner @argsList
exit $LASTEXITCODE
