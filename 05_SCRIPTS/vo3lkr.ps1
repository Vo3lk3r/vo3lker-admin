param(
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$CliArgs
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$cwd = (Get-Location).Path
if (-not $cwd.StartsWith($root, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "Current directory outside sandbox root: $cwd"
}

if (-not $CliArgs -or $CliArgs.Count -eq 0) {
  $CliArgs = @("help")
}

$head = $CliArgs[0].Trim().ToLowerInvariant()
$pair = if ($CliArgs.Count -ge 2) {
  "$head $($CliArgs[1].Trim().ToLowerInvariant())"
} else {
  $head
}

$allowedSingle = @("up", "status", "report", "release", "help")
$allowedPair = @("pipeline run", "publish pack", "kpi pipeline", "factory run", "factory kpi", "factory last")
if (-not (($allowedSingle -contains $head) -or ($allowedPair -contains $pair))) {
  $CliArgs = @("help")
}

$cli = Join-Path $root "01_CORE\command_language\vo3lkr_cli.py"
if (-not (Test-Path $cli -PathType Leaf)) {
  throw "vo3lkr_cli.py not found: $cli"
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
python $cli @CliArgs
exit $LASTEXITCODE
