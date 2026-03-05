[CmdletBinding()]
param([switch]$CiSafe)
$ErrorActionPreference='Stop'
$scriptPath = Join-Path $PSScriptRoot 'bootstrap_runner.ps1'
& $scriptPath -Workspace 'C:\Users\volke\Vo3lk3r' -CiSafe:$CiSafe
exit $LASTEXITCODE
