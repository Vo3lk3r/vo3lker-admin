[CmdletBinding()]
param(
  [string]$Workspace = $PSScriptRoot
)

$ErrorActionPreference = "Stop"

$scriptPath = Join-Path $Workspace "01_CORE\state_engine\sync_state.ps1"
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
  throw "Missing script: $scriptPath"
}

& $scriptPath -Workspace $Workspace
exit $LASTEXITCODE
