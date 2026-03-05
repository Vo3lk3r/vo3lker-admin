param(
  [Parameter(Mandatory = $true)]
  [string]$ScriptText
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

$styler = Join-Path $root "01_CORE\writing\caption_styler.py"
if (-not (Test-Path $styler -PathType Leaf)) {
  throw "caption_styler.py not found: $styler"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
python $styler --script-text $ScriptText
exit $LASTEXITCODE
