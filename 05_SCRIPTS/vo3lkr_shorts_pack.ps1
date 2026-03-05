param(
  [string]$InputRun = "",
  [string]$ScriptText = ""
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$builder = Join-Path $root "01_CORE\publishing\shorts_pack_builder.py"

if (-not (Test-Path $builder -PathType Leaf)) {
  throw "shorts_pack_builder.py not found: $builder"
}

$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"

$argsList = @()
if (-not [string]::IsNullOrWhiteSpace($InputRun)) {
  $argsList += @("--input-run", $InputRun)
}
if (-not [string]::IsNullOrWhiteSpace($ScriptText)) {
  $argsList += @("--script-text", $ScriptText)
}

python $builder @argsList
exit $LASTEXITCODE
